"""Build private cross-email reference candidates for human review.

No publication, LLM, or automatic gold labels. Exact references and PDF hashes
are stored only within the owner-controlled corpus. A shared reference is a
candidate, never proof of a transaction.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import itertools
import json
import os
from pathlib import Path

try:
    from .private_pdf_corpus import private_root, connect
    from .audit_operational_pdf_packets import references, values, COMPARE_FIELDS
except ImportError:
    from private_pdf_corpus import private_root, connect
    from audit_operational_pdf_packets import references, values, COMPARE_FIELDS

SCHEMA = """
CREATE TABLE IF NOT EXISTS reference_review_queue(
 id TEXT PRIMARY KEY, left_sha TEXT NOT NULL, right_sha TEXT NOT NULL,
 active INTEGER NOT NULL DEFAULT 1, details_json TEXT NOT NULL,
 decision TEXT, reviewer TEXT, review_note TEXT, reviewed_at TEXT
);
"""

def build_queue(db, max_reference_frequency=20):
    if not 2<=max_reference_frequency<=100:
        raise ValueError("reference frequency cap must be 2–100")
    db.executescript(SCHEMA)
    docs={sha:json.loads(raw) for sha,raw in db.execute("SELECT sha,audit_json FROM documents WHERE audit_status='complete' AND audit_json IS NOT NULL")}
    packet_support=defaultdict(set)
    for packet,sha in db.execute("SELECT packet,sha FROM occurrences"):
        if sha in docs:packet_support[sha].add(packet)
    index=defaultdict(set)
    for sha,doc in docs.items():
        for ref in references(doc):
            index[ref].add(sha)
    pair_refs=defaultdict(set); skipped=0
    for ref,shas in index.items():
        if len(shas)>max_reference_frequency:
            skipped+=1;continue
        for pair in itertools.combinations(sorted(shas),2):
            pair_refs[pair].add(ref)
    with db:
        db.execute("UPDATE reference_review_queue SET active=0")
        for (a,b),refs in sorted(pair_refs.items()):
            fields={}
            for k in COMPARE_FIELDS:
                left,right=values(docs[a],k),values(docs[b],k)
                if not left or not right: continue
                state="ambiguous" if len(left)>1 or len(right)>1 else "agreement_candidate" if left==right else "difference_candidate"
                fields[k]={"left":sorted(left),"right":sorted(right),"state":state}
            details={"shared_labelled_reference_candidates":[list(x) for x in sorted(refs)],
                     "same_provisional_packet":bool(packet_support[a]&packet_support[b]),
                     "field_comparison_candidates":fields,
                     "left_page_types":[p.get("type") for p in docs[a]["pages"]],
                     "right_page_types":[p.get("type") for p in docs[b]["pages"]]}
            key=hashlib.sha256(("private-reference-v1:"+a+":"+b).encode()).hexdigest()
            payload=json.dumps(details,sort_keys=True,separators=(",",":"))
            old=db.execute("SELECT details_json FROM reference_review_queue WHERE id=?",(key,)).fetchone()
            # Invalidate a prior determination if underlying extraction evidence changed.
            if old and old[0]!=payload:
                db.execute("UPDATE reference_review_queue SET decision=NULL,reviewer=NULL,review_note=NULL,reviewed_at=NULL WHERE id=?",(key,))
            db.execute("INSERT INTO reference_review_queue(id,left_sha,right_sha,active,details_json) VALUES (?,?,?,1,?) ON CONFLICT(id) DO UPDATE SET active=1,details_json=excluded.details_json",(key,a,b,payload))
    return {"active_candidate_pairs":len(pair_refs),"cross_packet_only_pairs":sum(not bool(packet_support[a]&packet_support[b]) for a,b in pair_refs),
            "overfrequency_reference_groups_suppressed":skipped,
            "review_status":dict(db.execute("SELECT COALESCE(decision,'unreviewed'),COUNT(*) FROM reference_review_queue WHERE active=1 GROUP BY COALESCE(decision,'unreviewed')")),
            "interpretation":"Automated candidate links only; reviews still need original document and transaction evidence."}

def export_pending(db,root,limit):
    if not 1<=limit<=10000: raise ValueError("invalid limit")
    db.executescript(SCHEMA)
    path=root/"pending_private_reference_reviews.jsonl"
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    count=0
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        for key,a,b,details in db.execute("SELECT id,left_sha,right_sha,details_json FROM reference_review_queue WHERE active=1 AND decision IS NULL ORDER BY id LIMIT ?",(limit,)):
            entry={"private_review_id":key,"left_pdf":str(root/"blobs"/(a+".pdf")),
                   "right_pdf":str(root/"blobs"/(b+".pdf")),**json.loads(details)}
            f.write(json.dumps(entry,sort_keys=True)+"\n");count+=1
    return count

def record(db,key,decision,reviewer,note):
    if decision not in ("same_transaction","different_transaction","uncertain"):
        raise ValueError("invalid decision")
    if not reviewer.strip() or not note.strip():
        raise ValueError("human reviewer identity and evidence note are required")
    db.executescript(SCHEMA)
    with db:
        changed=db.execute("UPDATE reference_review_queue SET decision=?,reviewer=?,review_note=?,reviewed_at=CURRENT_TIMESTAMP WHERE id=? AND active=1 AND decision IS NULL",(decision,reviewer,note,key))
        if changed.rowcount!=1:raise ValueError("unknown, inactive or already reviewed candidate")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root",type=Path,required=True)
    sub=p.add_subparsers(dest="command",required=True)
    b=sub.add_parser("build");b.add_argument("--max-reference-frequency",type=int,default=20)
    e=sub.add_parser("export-pending");e.add_argument("--limit",type=int,default=100)
    r=sub.add_parser("record-human-review");r.add_argument("--review-id",required=True);r.add_argument("--decision",choices=("same_transaction","different_transaction","uncertain"),required=True);r.add_argument("--reviewer",required=True);r.add_argument("--evidence-note",required=True)
    a=p.parse_args();os.umask(0o077);root=private_root(a.private_root);db=connect(root)
    try:
        if a.command=="build":print(json.dumps(build_queue(db,a.max_reference_frequency),indent=2))
        elif a.command=="export-pending":print(json.dumps({"private_review_items_exported":export_pending(db,root,a.limit)}))
        else:
            record(db,a.review_id,a.decision,a.reviewer,a.evidence_note);print(json.dumps({"human_review_recorded":True,"independence_verified":False}))
    finally:db.close()
if __name__=="__main__": main()
