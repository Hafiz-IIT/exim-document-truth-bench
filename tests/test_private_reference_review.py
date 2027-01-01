import json,tempfile,unittest
from pathlib import Path
from scripts.private_pdf_corpus import private_root,connect,add_pdf
from scripts.private_reference_review import build_queue,export_pending,record

class ReferenceReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=private_root(Path(self.tmp.name)/"private");self.db=connect(self.root)
    def tearDown(self):
        self.db.close();self.tmp.cleanup()
    def add(self,packet,part,ref,kind="invoice_number",weight="100"):
        with self.db:
            add_pdf(self.db,self.root,packet,part,f"%PDF-1.4\n{packet}:{part}".encode())
            sha=self.db.execute("SELECT sha FROM occurrences WHERE packet=? AND part=?",(packet,part)).fetchone()[0]
            self.db.execute("UPDATE documents SET audit_status='complete',audit_json=? WHERE sha=?",(json.dumps({"pages":[{"type":"commercial_invoice","fields":{kind:{"value":ref},"gross_weight_kg":{"value":weight}}}]}),sha))
        return sha
    def test_cross_packet_match_and_private_review(self):
        self.add("p1","a","PRIVATE-12345",weight="100")
        self.add("p2","b","PRIVATE-12345",weight="200")
        self.add("p3","c","PRIVATE-12345",kind="proforma_invoice_number")
        s=build_queue(self.db);self.assertEqual(s["active_candidate_pairs"],1);self.assertEqual(s["cross_packet_only_pairs"],1)
        self.assertNotIn("PRIVATE-12345",json.dumps(s))
        self.assertEqual(export_pending(self.db,self.root,10),1)
        item=json.loads((self.root/"pending_private_reference_reviews.jsonl").read_text())
        self.assertEqual(item["field_comparison_candidates"]["gross_weight_kg"]["state"],"difference_candidate")
        record(self.db,item["private_review_id"],"uncertain","reviewer","requires original evidence")
        self.assertEqual(build_queue(self.db)["review_status"],{"uncertain":1})
        with self.assertRaises(ValueError):record(self.db,item["private_review_id"],"same_transaction","another","another note")
    def test_overfrequency_suppression(self):
        for i in range(3):self.add(str(i),"x","COMMON-12345")
        s=build_queue(self.db,2);self.assertEqual(s["active_candidate_pairs"],0);self.assertEqual(s["overfrequency_reference_groups_suppressed"],1)
    def test_changed_evidence_invalidates_review(self):
        self.add("p1","a","PRIVATE-12345");sha=self.add("p2","b","PRIVATE-12345")
        build_queue(self.db);key=self.db.execute("SELECT id FROM reference_review_queue").fetchone()[0]
        record(self.db,key,"uncertain","reviewer","note")
        raw=self.db.execute("SELECT audit_json FROM documents WHERE sha=?",(sha,)).fetchone()[0]
        data=json.loads(raw);data["pages"][0]["fields"]["gross_weight_kg"]["value"]="200"
        with self.db:self.db.execute("UPDATE documents SET audit_json=? WHERE sha=?",(json.dumps(data),sha))
        self.assertEqual(build_queue(self.db)["review_status"],{"unreviewed":1})
if __name__=="__main__":unittest.main()
