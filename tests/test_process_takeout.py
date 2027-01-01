import contextlib, io, json, mailbox, tempfile, unittest, zipfile
from pathlib import Path
from email.message import EmailMessage
from scripts.private_pdf_corpus import private_root,connect,status,structural_release
from scripts.process_takeout import run,ingest_source

class TakeoutTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.dir=Path(self.temp.name); self.root=self.dir/"private"
    def tearDown(self):
        self.temp.cleanup()
    def sample(self):
        import fitz
        doc=fitz.open(); p=doc.new_page()
        p.insert_text((40,50),"COMMERCIAL INVOICE\nInvoice No: RESEARCH-123456\nHS Code: 12345678\nGross Weight: 120.00 KG\nQuantity: 100 PCS\nThis is a synthetic PDF for an offline test of local extraction only.")
        data=doc.tobytes(); doc.close()
        mbox=self.dir/"test.mbox"; box=mailbox.mbox(str(mbox))
        for i in range(2):
            msg=EmailMessage();msg["Date"]="Mon, 01 Jan 2024 12:00:00 +0000";msg.set_content("Mail body must not be saved")
            msg.add_attachment(data,maintype="application",subtype="pdf",filename="test.pdf")
            box.add(msg)
        box.flush();box.close()
        archive=self.dir/"takeout.zip"
        with zipfile.ZipFile(archive,"w") as z:
            z.write(mbox,"../../unsafe-path/test.mbox")
            z.writestr("unrelated.txt","unrelated data must not be staged")
        return mbox,archive
    def test_zip_import_resume_and_contents(self):
        _,archive=self.sample()
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            first=run(self.root,[archive],2021,2026,1,180,1,True,1000000)
            second=run(self.root,[archive],2021,2026,1,180,1,True,1000000)
        self.assertEqual(first,second)
        self.assertEqual(first["attachment_occurrences"],2)
        self.assertEqual(first["unique_pdf_bytes"],1)
        self.assertEqual(first["audit_status"],{"complete":1})
        db=connect(self.root); raw,flag=db.execute("SELECT audit_json,text_retained FROM documents").fetchone()
        self.assertEqual(flag,1); self.assertIn("RESEARCH-123456",raw);self.assertIn("private_page_text",raw)
        self.assertNotIn("Mail body must not be saved",raw)
        self.assertNotIn("RESEARCH-123456",json.dumps(structural_release(db)))
        db.close()
        self.assertFalse(list((self.root/"staging").iterdir()))
        self.assertNotIn("RESEARCH-123456",out.getvalue())
    def test_retain_text_can_upgrade_completed_pdf(self):
        path,_=self.sample()
        with contextlib.redirect_stdout(io.StringIO()):
            run(self.root,[path],2021,2026,1,180,1,False,1000000)
            run(self.root,[],2021,2026,1,180,1,True,1000000)
        db=connect(self.root);raw,flag=db.execute("SELECT audit_json,text_retained FROM documents").fetchone();db.close()
        self.assertEqual(flag,1);self.assertIn("RESEARCH-123456",raw)
    def test_zip_without_mbox_fails(self):
        path=self.dir/"empty.zip"
        with zipfile.ZipFile(path,"w") as z:z.writestr("README.txt","sample")
        root=private_root(self.root);db=connect(root)
        with self.assertRaisesRegex(ValueError,"no MBOX"):ingest_source(db,root,path,2021,2026,100000)
        db.close()

if __name__=="__main__":unittest.main()
