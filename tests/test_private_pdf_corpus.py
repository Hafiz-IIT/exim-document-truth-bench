import json, mailbox, tempfile, unittest
from email.message import EmailMessage
from pathlib import Path
from scripts.private_pdf_corpus import (
    private_root,connect,add_pdf,ingest_mbox,ingest_dirs,status,structural_release
)
class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=private_root(Path(self.tmp.name)/"private")
        self.db=connect(self.root)
    def tearDown(self):
        self.db.close();self.tmp.cleanup()
    def add(self,packet,part,payload):
        with self.db:add_pdf(self.db,self.root,packet,part,payload)
    def test_byte_dedup_and_idempotent_occurrence(self):
        b=b"%PDF-1.4\nartificial"
        self.add("p1","private-name.pdf",b);self.add("p2","another.pdf",b);self.add("p1","private-name.pdf",b)
        s=status(self.db);self.assertEqual(s["attachment_occurrences"],2);self.assertEqual(s["unique_pdf_bytes"],1)
    def test_rejects_non_pdf_and_changed_occurrence(self):
        self.add("p","bad","not pdf".encode());self.assertEqual(status(self.db)["rejected"],{"not_pdf_magic":1})
        self.add("p","a",b"%PDF-1.4\na")
        with self.assertRaisesRegex(ValueError,"changed"):
            self.add("p","a",b"%PDF-1.4\nb")
    def test_mbox_resume_and_pdf_dedup(self):
        path=Path(self.tmp.name)/"export.mbox"
        box=mailbox.mbox(str(path))
        for i in range(3):
            msg=EmailMessage();msg["Date"]="Mon, 01 Jan 2024 12:00:00 +0000";msg["Subject"]="private"
            msg.set_content("private body")
            msg.add_attachment(b"%PDF-1.4\nartificial",maintype="application",subtype="pdf",filename="hidden.pdf")
            box.add(msg)
        box.flush();box.close()
        self.assertEqual(ingest_mbox(self.db,self.root,path,2021,2026,2),2)
        self.assertEqual(ingest_mbox(self.db,self.root,path,2021,2026,2),1)
        self.assertEqual(ingest_mbox(self.db,self.root,path,2021,2026,2),0)
        self.assertEqual(status(self.db)["attachment_occurrences"],3)
        self.assertEqual(status(self.db)["unique_pdf_bytes"],1)
        with self.assertRaisesRegex(ValueError,"policy changed"):ingest_mbox(self.db,self.root,path,2023,2026,2)
    def test_release_suppresses_rare_and_strips_values(self):
        for i in range(6):
            self.add("packet"+str(i),"secret-name.pdf",b"%PDF-1.4\n"+str(i).encode())
        shas=[row[0] for row in self.db.execute("SELECT sha FROM documents")]
        for i,sha in enumerate(shas):
            doc={"sha256":sha,"pages":[{"mode":"native","type":"commercial_invoice" if i<5 else "truck_receipt",
                   "fields":{"invoice_number":{"value":"PRIVATE-ACCOUNT-12345","evidence":"secret source"},"hs_code":{"value":"12345678"}}}]}
            self.db.execute("UPDATE documents SET audit_status='complete',audit_json=? WHERE sha=?",(json.dumps(doc),sha))
        out=structural_release(self.db,5);text=json.dumps(out)
        self.assertEqual(out["distinct_pdfs_profiled"],6);self.assertEqual(out["document_profiles_withheld_count"],1)
        self.assertEqual(len(out["document_profiles"]),1);self.assertEqual(out["document_profiles"][0]["distinct_pdf_count"],5)
        for secret in ("PRIVATE-ACCOUNT","secret source","secret-name","12345678",*shas):self.assertNotIn(secret,text)
        with self.assertRaises(ValueError):structural_release(self.db,1)
    def test_group_requires_multiple_packets(self):
        for i in range(6):
            self.add("same_packet",str(i),b"%PDF-1.4\n"+str(i).encode())
        for sha, in self.db.execute("SELECT sha FROM documents").fetchall():
            doc={"sha256":sha,"pages":[{"mode":"native","type":"commercial_invoice","fields":{"invoice_number":{"value":"PRIVATE-12345"}}}]}
            self.db.execute("UPDATE documents SET audit_status='complete',audit_json=? WHERE sha=?",(json.dumps(doc),sha))
        out=structural_release(self.db,5)
        self.assertEqual(out["document_profiles"],[])
        self.assertEqual(out["pair_profiles"],[])
        self.assertEqual(out["distinct_pairs_profiled"],15)
    def test_pair_release_has_no_source_reference(self):
        for i in range(5):
            for j in range(2):
                self.add(f"packet-{i}",str(j),f"%PDF-1.4\n{i}-{j}".encode())
        for packet,sha in self.db.execute("SELECT packet,sha FROM occurrences").fetchall():
            doc={"sha256":sha,"pages":[{"mode":"native","type":"commercial_invoice","fields":{"invoice_number":{"value":"PRIVATE-12345"}}}]}
            self.db.execute("UPDATE documents SET audit_status='complete',audit_json=? WHERE sha=?",(json.dumps(doc),sha))
        out=structural_release(self.db,5)
        self.assertEqual(out["pair_profiles"][0]["linkage_candidate"],"strict_reference_candidate")
        self.assertEqual(out["pair_profiles"][0]["distinct_pdf_pair_count"],5)
        self.assertNotIn("PRIVATE-12345",json.dumps(out))
    def test_git_worktree_rejected(self):
        base=Path(self.tmp.name)/"repo";base.mkdir();(base/".git").mkdir()
        with self.assertRaisesRegex(ValueError,"Git working trees"):private_root(base/"private")

if __name__=="__main__":unittest.main()
