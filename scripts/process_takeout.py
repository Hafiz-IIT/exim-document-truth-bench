"""Bulk private ingestion of authorized Gmail Takeout .mbox or .zip files.

Streams only MBOX members from a ZIP to an owner-only staging directory (never
extracts paths from the ZIP). Extracts PDF attachments, not mail body text;
deduplicates by byte hash and checkpoints each message/document. No network.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
import zipfile

try:
    from .private_pdf_corpus import private_root, connect, ingest_mbox, audit_pending, status
except ImportError:
    from private_pdf_corpus import private_root, connect, ingest_mbox, audit_pending, status

# A bound for accidental huge/hostile archive members; can be raised explicitly.
DEFAULT_MAX_MEMBER = 16 * 1024**3


@contextmanager
def staged_mbox(archive, member, stage, max_bytes):
    if member.file_size > max_bytes:
        raise ValueError("MBOX member exceeds configured uncompressed size limit")
    if shutil.disk_usage(stage).free < member.file_size * 2:
        raise OSError("insufficient staging space; use a larger private disk")
    # Exclusive temporary file, ignoring the untrusted member's pathname.
    fd, filename = tempfile.mkstemp(prefix="mbox-", suffix=".mbox", dir=stage)
    path = Path(filename)
    try:
        total=0
        with os.fdopen(fd,"wb") as dest, archive.open(member) as src:
            while chunk := src.read(1024*1024):
                total += len(chunk)
                if total > max_bytes or total > member.file_size:
                    raise ValueError("MBOX member size exceeded")
                dest.write(chunk)
        if total != member.file_size:
            raise ValueError("MBOX member incomplete")
        yield path
    finally:
        path.unlink(missing_ok=True)


def emit(event, **fields):
    print(json.dumps({"event":event,**fields},sort_keys=True),flush=True)


def ingest_source(db, root, path, start, end, max_member_bytes):
    path=path.resolve()
    if not path.is_file():
        raise ValueError("archive input is not a regular file")
    if path.suffix.lower()==".mbox":
        if path.stat().st_size > max_member_bytes:
            raise ValueError("MBOX input exceeds size limit")
        count=ingest_mbox(db,root,path,start,end,2**63-1)
        emit("mbox_ingested",messages_scanned=count,**status(db))
        return count
    if path.suffix.lower()!=".zip":
        raise ValueError("expected .mbox or .zip")
    stage=root/"staging"
    if stage.is_symlink(): raise ValueError("unsafe staging symlink")
    stage.mkdir(mode=0o700,exist_ok=True)
    if os.name=="posix" and stat.S_IMODE(stage.stat().st_mode)&0o077:
        raise PermissionError("staging must be owner-only")
    total=0
    with zipfile.ZipFile(path) as archive:
        members=[m for m in archive.infolist() if not m.is_dir() and m.filename.lower().endswith(".mbox")]
        if not members:
            raise ValueError("ZIP contains no MBOX member; supply the Mail export or extracted MBOX")
        for ordinal, member in enumerate(members,1):
            if stat.S_ISLNK(member.external_attr>>16):
                raise ValueError("refusing MBOX symlink member")
            with staged_mbox(archive,member,stage,max_member_bytes) as mbox:
                count=ingest_mbox(db,root,mbox,start,end,2**63-1)
                total+=count
                emit("mbox_member_ingested",member_ordinal=ordinal,messages_scanned=count,**status(db))
    return total


def run(root, inputs, start_year, end_year, workers, dpi, batch, retain_text, max_member_bytes, ingest_only=False):
    root=private_root(root)
    db=connect(root)
    try:
        for ordinal,path in enumerate(inputs,1):
            emit("source_start",source_ordinal=ordinal)
            ingest_source(db,root,path,start_year,end_year,max_member_bytes)
        emit("intake_complete",**status(db))
        if not ingest_only:
            while count:=audit_pending(db,root,batch,workers,dpi,retain_text=retain_text):
                emit("audit_checkpoint",documents_attempted=count,**status(db))
        final=status(db)
        emit("complete",**final)
        return final
    finally:
        db.close()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root",required=True,type=Path)
    p.add_argument("archives",nargs="*",type=Path,help="MBOX or ZIP inputs; omit to resume pending OCR")
    p.add_argument("--start-year",type=int,default=2021)
    p.add_argument("--end-year",type=int,default=2026)
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--dpi",type=int,default=180)
    p.add_argument("--batch",type=int,default=100)
    p.add_argument("--retain-pdf-text",action="store_true",help="Keep full extracted PDF page text in private SQLite; never upload")
    p.add_argument("--ingest-only",action="store_true")
    p.add_argument("--max-member-gib",type=int,default=16)
    a=p.parse_args()
    if not 1900<=a.start_year<=a.end_year<=2100 or not 1<=a.workers<=4 or not 100<=a.dpi<=400 or a.batch<1 or not 1<=a.max_member_gib<=128:
        p.error("invalid processing bounds")
    os.umask(0o077)
    result=run(a.private_root,a.archives,a.start_year,a.end_year,a.workers,a.dpi,a.batch,a.retain_pdf_text,a.max_member_gib*1024**3,a.ingest_only)
    # Do not silently report an error-free audit if partial/failed docs remain.
    if not a.ingest_only and any(result["audit_status"].get(x,0) for x in ("pending","partial","failed")):
        raise SystemExit(2)

if __name__=="__main__":
    main()
