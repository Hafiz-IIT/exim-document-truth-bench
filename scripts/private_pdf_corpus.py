"""Resumable, offline PDF corpus intake and data-minimized structural export.

Raw files and audit JSON live outside the repository. No Gmail API, hosted OCR
or model calls. Feed an authorized local MBOX export or packet directories.
Only coarse grouped profiles can be exported; they are not gold labels.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import timezone
from email.utils import parsedate_to_datetime
import hashlib
import itertools
import json
import mailbox
import os
from pathlib import Path
import sqlite3
import stat
import tempfile

try:
    from .audit_operational_pdf_packets import process_pdf, references, PROVISIONAL_LINK_FIELDS
except ImportError:
    from audit_operational_pdf_packets import process_pdf, references, PROVISIONAL_LINK_FIELDS

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
 sha TEXT PRIMARY KEY, size INTEGER NOT NULL, audit_status TEXT NOT NULL DEFAULT 'pending',
 audit_json TEXT, failure_type TEXT, text_retained INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS occurrences (
 packet TEXT NOT NULL, part TEXT NOT NULL, sha TEXT NOT NULL REFERENCES documents(sha),
 PRIMARY KEY(packet,part)
);
CREATE TABLE IF NOT EXISTS rejected (
 packet TEXT NOT NULL, part TEXT NOT NULL, reason TEXT NOT NULL,
 PRIMARY KEY(packet,part)
);
CREATE TABLE IF NOT EXISTS archives (
 sha TEXT PRIMARY KEY, next_index INTEGER NOT NULL DEFAULT 0, complete INTEGER NOT NULL DEFAULT 0,
 year_start INTEGER NOT NULL, year_end INTEGER NOT NULL, max_bytes INTEGER NOT NULL
);
"""
MAX_BYTES = 50 * 1024 * 1024
CATEGORIES = {
 "commercial_invoice":"invoice", "proforma_invoice":"invoice",
 "packing_list":"packing", "mixed_invoice_packing_list":"invoice_or_packing",
 "bill_of_lading":"transport", "truck_receipt":"transport",
 "export_declaration":"customs_or_certificate", "certificate_of_origin":"customs_or_certificate",
 "safta_certificate":"customs_or_certificate", "letter_of_credit":"finance",
}
FIELD_GROUPS = {
 "reference_present": {"invoice_number","proforma_invoice_number","export_reference","crf_exp_number","lc_number","truck_receipt_number"},
 "shipment_measure_present": {"net_weight_kg","gross_weight_kg","quantity_kg","quantity_pcs","package_count"},
 "classification_present": {"hs_code","commodity"},
 "date_present": {"invoice_date"},
}

def digest_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def private_root(path: Path) -> Path:
    path = path.expanduser().resolve()
    repo = Path(__file__).resolve().parents[1]
    if path == repo or repo in path.parents or any((p/".git").exists() for p in (path,*path.parents)):
        raise ValueError("private corpus must be outside all Git working trees")
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name == "posix" and stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise PermissionError("private corpus directory must be owner-only (chmod 700)")
    blobs = path/"blobs"
    if blobs.is_symlink():
        raise ValueError("private blob directory must not be a symlink")
    blobs.mkdir(mode=0o700, exist_ok=True)
    if os.name == "posix" and stat.S_IMODE(blobs.stat().st_mode) & 0o077:
        raise PermissionError("private blob directory must be owner-only")
    dbpath=path/"manifest.sqlite"
    if dbpath.is_symlink():
        raise ValueError("private manifest must not be a symlink")
    return path

def connect(root: Path):
    db = sqlite3.connect(root/"manifest.sqlite")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)
    if "text_retained" not in {row[1] for row in db.execute("PRAGMA table_info(documents)")}:
        with db: db.execute("ALTER TABLE documents ADD COLUMN text_retained INTEGER NOT NULL DEFAULT 0")
    if os.name == "posix":
        os.chmod(root/"manifest.sqlite",0o600)
    return db

def reject(db, packet, part, reason):
    db.execute("INSERT OR IGNORE INTO rejected VALUES (?,?,?)",(packet,part,reason))

def add_pdf(db, root, packet, part, payload, max_bytes=MAX_BYTES):
    """Byte-deduplicate exact PDFs, retain occurrence provenance privately."""
    if not isinstance(payload, bytes) or not payload or len(payload)>max_bytes:
        reject(db,packet,part,"empty_or_size_limit"); return
    if b"%PDF-" not in payload[:1024]:
        reject(db,packet,part,"not_pdf_magic"); return
    sha=hashlib.sha256(payload).hexdigest()
    old=db.execute("SELECT sha FROM occurrences WHERE packet=? AND part=?",(packet,part)).fetchone()
    if old and old[0]!=sha:
        raise ValueError("source occurrence changed; use a distinct source export")
    if old:
        return
    destination=root/"blobs"/(sha+".pdf")
    if destination.is_symlink():
        raise ValueError("refusing symlink in private blob store")
    if not destination.exists():
        with tempfile.NamedTemporaryFile(dir=root/"blobs",prefix=".intake-",delete=False) as f:
            temp=Path(f.name)
            try:
                f.write(payload); f.flush(); os.fsync(f.fileno())
                os.replace(temp,destination)
            finally:
                if temp.exists(): temp.unlink()
    elif digest_file(destination)!=sha:
        raise ValueError("stored PDF hash mismatch")
    db.execute("INSERT OR IGNORE INTO documents(sha,size) VALUES (?,?)",(sha,len(payload)))
    db.execute("INSERT OR IGNORE INTO occurrences VALUES (?,?,?)",(packet,part,sha))

def ingest_dirs(db,root,dirs,max_bytes=MAX_BYTES):
    for directory in dirs:
        directory=directory.resolve()
        if not directory.is_dir(): raise ValueError("packet directory missing")
        packet="dir:"+hashlib.sha256(str(directory).encode()).hexdigest()
        with db:
            for path in sorted(directory.iterdir()):
                if not path.is_file() or path.suffix.lower()!=".pdf" or path.is_symlink(): continue
                part=path.name
                if path.stat().st_size>max_bytes:
                    reject(db,packet,part,"size_limit"); continue
                add_pdf(db,root,packet,part,path.read_bytes(),max_bytes)

def ingest_mbox(db,root,path,start_year,end_year,max_messages,max_bytes=MAX_BYTES):
    path=path.resolve()
    archive=digest_file(path)
    row=db.execute("SELECT next_index,complete,year_start,year_end,max_bytes FROM archives WHERE sha=?",(archive,)).fetchone()
    if row and tuple(row[2:])!=(start_year,end_year,max_bytes):
        raise ValueError("archive resume policy changed; use a separate private corpus")
    if row and row[1]: return 0
    start=row[0] if row else 0
    with db:
        db.execute("INSERT OR IGNORE INTO archives(sha,year_start,year_end,max_bytes) VALUES (?,?,?,?)",(archive,start_year,end_year,max_bytes))
    box=mailbox.mbox(str(path),create=False)
    processed=0
    try:
        keys=list(box.iterkeys())
        for index in range(start,min(len(keys), start+max_messages)):
            packet=f"mbox:{archive}:{index}"
            with db:
                msg=box.get_message(keys[index])
                try:
                    date=parsedate_to_datetime(msg.get("Date",""))
                    if date.tzinfo is None: raise ValueError("unknown message timezone")
                    year=date.astimezone(timezone.utc).year
                except (ValueError,TypeError,OverflowError,AttributeError):
                    year=None
                if year is None:
                    reject(db,packet,"message","unparseable_date")
                elif start_year<=year<=end_year:
                    for ordinal,part in enumerate(msg.walk()):
                        if part.is_multipart(): continue
                        if part.get_content_type()!="application/pdf" and not (part.get_filename() or "").lower().endswith(".pdf"): continue
                        try:
                            payload=part.get_payload(decode=True)
                        except (ValueError,TypeError):
                            reject(db,packet,str(ordinal),"attachment_decode_error"); continue
                        add_pdf(db,root,packet,str(ordinal),payload,max_bytes)
                db.execute("UPDATE archives SET next_index=?,complete=? WHERE sha=?",(index+1,int(index+1==len(keys)),archive))
            processed+=1
        if not keys:
            with db: db.execute("UPDATE archives SET complete=1 WHERE sha=?",(archive,))
    finally:
        box.close()
    return processed

def audit_pending(db,root,limit,workers,dpi,retry_failed=False,retain_text=False):
    statuses=("pending","failed","partial") if retry_failed else ("pending",)
    placeholders=",".join("?" for _ in statuses)
    records=db.execute(f"SELECT sha FROM documents WHERE audit_status IN ({placeholders}) OR (? AND audit_status='complete' AND text_retained=0) ORDER BY sha LIMIT ?",(*statuses,int(retain_text),limit)).fetchall()
    def run(row):
        sha=row[0]; path=root/"blobs"/(sha+".pdf")
        try:
            if path.is_symlink() or digest_file(path)!=sha: raise ValueError("blob_integrity")
            result=process_pdf(path,"private","private",dpi,retain_text=retain_text)
            if result["sha256"]!=sha: raise ValueError("audit_integrity")
            status="partial" if not result["pages"] or any(p["mode"]=="failed" for p in result["pages"]) else "complete"
            return sha,status,json.dumps(result,separators=(",",":")),None
        except Exception as e:
            return sha,"failed",None,type(e).__name__
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for sha,status,payload,error in pool.map(run,records):
            with db:
                db.execute("UPDATE documents SET audit_status=?, audit_json=?,failure_type=?,text_retained=? WHERE sha=?",(status,payload,error,int(retain_text and status=="complete"),sha))
    return len(records)

def status(db):
    return {
        "attachment_occurrences":db.execute("SELECT COUNT(*) FROM occurrences").fetchone()[0],
        "unique_pdf_bytes":db.execute("SELECT COUNT(*) FROM documents").fetchone()[0],
        "unique_pdf_storage_bytes":db.execute("SELECT COALESCE(SUM(size),0) FROM documents").fetchone()[0],
        "audit_status":dict(db.execute("SELECT audit_status,COUNT(*) FROM documents GROUP BY audit_status")),
        "complete_pdfs_with_retained_text":db.execute("SELECT COUNT(*) FROM documents WHERE audit_status='complete' AND text_retained=1").fetchone()[0],
        "rejected":dict(db.execute("SELECT reason,COUNT(*) FROM rejected GROUP BY reason")),
        "archive_progress": {"archives":db.execute("SELECT COUNT(*) FROM archives").fetchone()[0],
                             "completed":db.execute("SELECT COUNT(*) FROM archives WHERE complete=1").fetchone()[0]},
    }

def coarse_profile(doc):
    cats={CATEGORIES.get(p.get("type"),"other_or_unknown") for p in doc.get("pages",[])}
    cat=next(iter(cats)) if len(cats)==1 else "mixed_or_unknown"
    keys={name for p in doc.get("pages",[]) for name in p.get("fields",{})}
    return (cat,*(bool(keys & names) for names in FIELD_GROUPS.values()))

def structural_release(db,minimum_group_size=5):
    """Return only grouped fixed-vocabulary profiles; source values never copied."""
    if isinstance(minimum_group_size,bool) or not isinstance(minimum_group_size,int) or minimum_group_size<5:
        raise ValueError("minimum release group size is 5")
    docs={sha:json.loads(raw) for sha,raw in db.execute("SELECT sha,audit_json FROM documents WHERE audit_status='complete' AND audit_json IS NOT NULL")}
    groups=Counter(coarse_profile(d) for d in docs.values())
    packets=defaultdict(set)
    for packet,sha in db.execute("SELECT packet,sha FROM occurrences"):
        if sha in docs: packets[packet].add(sha)
    document_support=defaultdict(set)
    pair_support=defaultdict(set)
    for packet,hashes in packets.items():
        for sha in hashes:
            document_support[coarse_profile(docs[sha])].add(packet)
        for pair in itertools.combinations(sorted(hashes),2):
            pair_support[pair].add(packet)
    public_docs=[]
    for key,n in sorted(groups.items()):
        if n>=minimum_group_size and len(document_support[key])>=minimum_group_size:
            public_docs.append({"document_category":key[0],**dict(zip(FIELD_GROUPS,key[1:])),"distinct_pdf_count":n})
    # Pair groups contain only coarse categories and candidate linkage state, no actual reference.
    pair_groups=Counter()
    group_packet_support=defaultdict(set)
    for (a,b),support in pair_support.items():
        left,right=docs[a],docs[b]
        cats=tuple(sorted((coarse_profile(left)[0],coarse_profile(right)[0])))
        linkage=("strict_reference_candidate" if references(left)&references(right) else
                 "proforma_only_candidate" if references(left,PROVISIONAL_LINK_FIELDS)&references(right,PROVISIONAL_LINK_FIELDS) else
                 "no_supported_reference_candidate")
        key=(cats,linkage)
        pair_groups[key]+=1
        group_packet_support[key].update(support)
    public_pairs=[{"document_categories":list(cats),"linkage_candidate":state,"distinct_pdf_pair_count":n}
                  for (cats,state),n in sorted(pair_groups.items())
                  if n>=minimum_group_size and len(group_packet_support[(cats,state)])>=minimum_group_size]
    return {
        "schema":"operational-structural-profiles-v1","minimum_group_size":minimum_group_size,
        "provenance":"source-derived automated candidate profiles; not gold labels",
        "document_profiles":public_docs, "pair_profiles":public_pairs,
        "distinct_pdfs_profiled":len(docs),"document_profiles_withheld_count":len(docs)-sum(x["distinct_pdf_count"] for x in public_docs),
        "distinct_pairs_profiled":len(pair_support),"pair_profiles_withheld_count":len(pair_support)-sum(x["distinct_pdf_pair_count"] for x in public_pairs),
        "limitations":["Byte-distinct files are not unique shipments.","Labels are automated candidates, not verified truth.",
                       "Groups require both minimum distinct PDF or PDF-pair counts and minimum distinct provisional packet support; this does not guarantee anonymity.",
                       "No source content, values, file names, date ranges, source hashes or source identifiers are exported."],
    }

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root",required=True,type=Path)
    sub=parser.add_subparsers(dest="command",required=True)
    d=sub.add_parser("ingest-dirs");d.add_argument("dirs",nargs="+",type=Path)
    m=sub.add_parser("ingest-mbox");m.add_argument("mbox",type=Path);m.add_argument("--start-year",type=int,default=2021);m.add_argument("--end-year",type=int,default=2026);m.add_argument("--max-messages",type=int,default=250)
    a=sub.add_parser("audit");a.add_argument("--max-documents",type=int,default=100);a.add_argument("--workers",type=int,default=3);a.add_argument("--dpi",type=int,default=180);a.add_argument("--retry-failed",action="store_true")
    sub.add_parser("status")
    x=sub.add_parser("export-profiles");x.add_argument("--minimum-group-size",type=int,default=5);x.add_argument("--confirm-authorized-deidentified-release",action="store_true");x.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    os.umask(0o077)
    root=private_root(args.private_root);db=connect(root)
    try:
        if args.command=="ingest-dirs":ingest_dirs(db,root,args.dirs)
        elif args.command=="ingest-mbox":
            if not 1900<=args.start_year<=args.end_year<=2100 or args.max_messages<1:parser.error("invalid year range or message limit")
            ingest_mbox(db,root,args.mbox,args.start_year,args.end_year,args.max_messages)
        elif args.command=="audit":
            if args.max_documents<1 or not 1<=args.workers<=4 or not 100<=args.dpi<=400:parser.error("invalid audit bounds")
            audit_pending(db,root,args.max_documents,args.workers,args.dpi,args.retry_failed)
        elif args.command=="export-profiles":
            if not args.confirm_authorized_deidentified_release:parser.error("requires permission for de-identified release")
            data=structural_release(db,args.minimum_group_size)
            with args.output.open("x",encoding="utf-8") as o:json.dump(data,o,indent=2);o.write("\n")
        print(json.dumps(status(db),indent=2))
    finally:db.close()

if __name__=="__main__":main()
