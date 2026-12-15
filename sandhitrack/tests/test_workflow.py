import http.client
import json
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import app
import ledger
from demo import SEED_FIELDS, SEED_NOTE
from grounding import lookup, retrieve
from worker import Handler as WorkerHandler, MODEL_ID, spans


class Quiet(app.Handler):
    def log_message(self, *args):
        pass


class Workflow(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patcher=patch.object(ledger,"DB",Path(folder.name)/"fixture.db")
        patcher.start()
        self.addCleanup(patcher.stop)
        ledger.initialize()
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Quiet)
        self.server.block_on_close = True
        threading.Thread(target=self.server.serve_forever,kwargs={"poll_interval":0.02},daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.cookie=""
        self.account={"name":"Test Practitioner","username":"test.vaidya","password":"fixture-only-password"}
        self.assertEqual(self.send("/api/register",self.account)[0],200)

    def send(self,path,data=None,headers=None):
        conn=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=15)
        try:
            conn.request("GET" if data is None else "POST",path,None if data is None else json.dumps(data),
                         {"Content-Type":"application/json","Cookie":self.cookie,**(headers or {})})
            resp=conn.getresponse()
            if resp.getheader("Set-Cookie"):
                self.cookie=resp.getheader("Set-Cookie").split(";",1)[0]
            raw=resp.read()
            return resp.status,json.loads(raw) if "application/json" in resp.getheader("Content-Type") else raw
        finally:
            conn.close()

    def decision(self, **kwargs):
        return dict(dict(SEED_FIELDS,note=SEED_NOTE,confirmed=True,reviewer="Demo A",day="2026-12-10",revises=1),**kwargs)

    def draft(self):
        fields=dict(zip(ledger.FIELDS,spans(SEED_NOTE)))
        with patch.object(app,"local_worker",return_value={"model":MODEL_ID,"fields":fields}):
            code,p=self.send("/api/cases/ST-001/extract",{"note":SEED_NOTE})
            self.assertEqual(code,201,p)
            return p["id"]

    def test_browser_assets_and_register(self):
        for route in ("/","/app.js","/styles.css","/mark.svg","/sources","/report","/api/sources"):
            self.assertEqual(self.send(route)[0],200,route)

    def test_case_creation_requires_synthetic(self):
        obj={"name":"Test case","joint":"Right knee","age":"55–64"}
        self.assertEqual(self.send("/api/cases",obj)[0],400)
        code,r=self.send("/api/cases",dict(obj,synthetic=True))
        self.assertEqual(code,201)
        self.assertEqual(self.send("/api/cases/"+r["id"]+"/timeline"),(200,[]))

    def test_complaints_and_legacy_case_labels(self):
        obj = dict(synthetic=True, name="Test patient", age="25–34")
        for complaint in ["Dry cough", "Voice change after rehearsal", "थकान", "Both knees"]:
            code, item = self.send("/api/cases", dict(obj, complaint=complaint))
            self.assertEqual(code, 201)
            cases = self.send("/api/cases")[1]
            self.assertEqual(cases[0]["complaint"], "Right knee")
            self.assertEqual(cases[-1]["id"], item["id"])
            self.assertEqual(cases[-1]["complaint"], complaint)
        for invalid in ["", "   ", "custom", "a"*101, "a\nb", None]:
            self.assertEqual(self.send("/api/cases", dict(obj, complaint=invalid))[0], 400)

    def test_signout_revokes_cookie_and_login_restores_session(self):
        previous=self.cookie
        self.assertEqual(self.send("/api/session")[1]["username"],"test.vaidya")
        self.assertEqual(self.send("/api/signout",{})[0],200)
        self.assertEqual(self.send("/")[0],303)
        self.assertEqual(self.send("/api/cases",headers={"Cookie":previous})[0],401)
        self.assertEqual(self.send("/api/drafting/start",{})[0],401)
        self.assertEqual(self.send("/api/signin",dict(self.account,password="wrong"))[0],401)
        self.assertEqual(self.send("/api/signin",self.account)[0],200)
        self.assertNotEqual(self.cookie,previous)
        self.assertEqual(self.send("/api/session")[1]["name"],"Test Practitioner")
        self.assertEqual(self.send("/api/register",self.account)[0],400)

    def test_authenticated_reviewer_signs_despite_client_name(self):
        code,record=self.send("/api/cases/ST-001/decisions",self.decision(reviewer="Other name"))
        self.assertEqual(code,201)
        event=next(e for e in self.send("/api/cases/ST-001/timeline")[1] if e["id"]==record["id"])
        self.assertEqual(event["author"],"Test Practitioner (@test.vaidya)")

    def test_profile_rename_preserves_previous_signature(self):
        path="/api/cases/ST-001"
        code,record=self.send(path+"/decisions",self.decision())
        self.assertEqual(code,201)
        self.assertEqual(self.send("/api/profile",{"name":"  "})[0],400)
        expected={"name":"New Name","username":"test.vaidya"}
        self.assertEqual(self.send("/api/profile",{"name":"New Name","username":"someone.else"}),(200,expected))
        self.assertEqual(self.send("/api/session"),(200,expected))
        old=next(e for e in self.send(path+"/timeline")[1] if e["id"]==record["id"])
        self.assertEqual(old["author"],"Test Practitioner (@test.vaidya)")
        self.send("/api/signout",{})
        self.assertEqual(self.send("/api/profile",{"name":"Other Name"})[0],401)

    def test_drafting_start_reuses_one_loading_worker(self):
        with patch.object(app,"local_worker",side_effect=RuntimeError("offline")), \
             patch.object(app,"started_worker",None), patch.object(Path,"is_file",return_value=True), \
             patch.object(app.subprocess,"Popen") as launch:
            launch.return_value.poll.return_value=None
            for _ in range(2):
                self.assertEqual(self.send("/api/drafting/start",{}),(200,{"ready":False,"starting":True}))
            launch.assert_called_once()

    def test_unsigned_and_rejected_extractions(self):
        before=self.send("/api/cases/ST-001/timeline")
        id_=self.draft()
        self.assertEqual(self.send("/api/cases/ST-001/timeline"),before)
        self.assertEqual(self.send("/api/cases/ST-001/reject",{"proposal_id":id_})[0],201)
        self.assertEqual(self.send("/api/cases/ST-001/decisions",self.decision(proposal_id=id_))[0],400)

    def test_review_correction_and_history(self):
        id_=self.draft()
        code,rec=self.send("/api/cases/ST-001/decisions",self.decision(proposal_id=id_,finding="Corrected finding"))
        self.assertEqual(code,201,rec)
        history=self.send("/api/cases/ST-001/timeline")[1]
        new=next(e["payload"] for e in history if e["id"]==rec["id"])
        self.assertEqual(new["original_extraction"]["fields"]["finding"]["text"],SEED_FIELDS["finding"])
        self.assertEqual(new["finding"],"Corrected finding")
        self.assertEqual(new["revises"],1)
        self.assertEqual(history[-1]["payload"]["note"],SEED_NOTE)
        self.assertEqual(self.send("/api/cases/ST-001/decisions",self.decision())[0],400)

    def test_reject_wrong_case_and_changed_note(self):
        id_=self.draft()
        self.assertEqual(self.send("/api/cases/ST-002/decisions",self.decision(revises=None,proposal_id=id_))[0],400)
        self.assertEqual(self.send("/api/cases/ST-001/decisions",self.decision(note="Different.",proposal_id=id_))[0],400)

    def test_policy_cannot_sign_unconfirmed_or_forged_reference(self):
        route="/api/cases/ST-001/decisions"
        self.assertEqual(self.send(route,self.decision(confirmed=False))[0],400)
        self.assertEqual(self.send(route,self.decision(reference_id="imaginary",support_confirmed=True))[0],400)
        ref=retrieve("pain when bending")[0]
        obj=self.decision(finding="pain when bending",reference_id=ref["id"])
        self.assertEqual(self.send(route,obj)[0],400)
        code,r=self.send(route,dict(obj,support_confirmed=True,span="forged"))
        self.assertEqual(code,201)
        signed=self.send("/api/cases/ST-001/timeline")[1][0]["payload"]["references"][0]
        self.assertEqual(signed["span"],ref["span"])

    def test_followup_atomic_retry_and_missingness(self):
        obj=dict(request_id="demo-visit",reviewer="Reviewer",day="2026-12-11",actual="Diary kept.",adherence="Partial",
                 pain=None,function="",interval="Past week",decision_id=1,ae=True,onset="2026-12-10",
                 seriousness="Unassessed",association="New symptom recorded.",action="Recorded for review.")
        path="/api/cases/ST-001/followup"
        before=self.send("/api/cases/ST-001/timeline")[1]
        self.assertEqual(self.send(path,obj)[0],400)
        obj["missing"]="No score returned."
        self.assertEqual(self.send(path,dict(obj,action=""))[0],400)
        self.assertEqual(self.send("/api/cases/ST-001/timeline")[1],before)
        code,r=self.send(path,obj)
        self.assertEqual(code,201)
        self.assertEqual(len(r["ids"]),3)
        self.assertEqual(self.send(path,obj),(code,r))
        self.assertEqual(self.send(path,dict(obj,actual="Altered"))[0],400)
        self.assertEqual(len(self.send("/api/cases/ST-001/timeline")[1]),len(before)+3)

    def test_invalid_model_data_and_offline(self):
        route="/api/cases/ST-001/extract"
        with patch.object(app,"local_worker",side_effect=RuntimeError("Offline")):
            self.assertFalse(self.send("/api/model")[1]["ready"])
            self.assertEqual(self.send(route,{"note":SEED_NOTE})[0],503)
        for raw in [{},{"fields":dict.fromkeys(ledger.FIELDS)},{"fields":dict.fromkeys(ledger.FIELDS,{"text":"absent","start":0,"end":6})}]:
            with patch.object(app,"local_worker",return_value=raw):
                self.assertEqual(self.send(route,{"note":SEED_NOTE})[0],400)

    def test_hindi_offsets_and_prompt_limit(self):
        note="  घुटना मोड़ने में दर्द।\nReview next week."
        for r in spans(note):
            self.assertEqual(r["text"],note[r["start"]:r["end"]])
        with self.assertRaises(ValueError):
            spans("An observation. "*10)

    def test_web_to_worker_http_contract(self):
        # Exercise the real worker transport with a test double only at model inference.
        class FixtureExtractor:
            def extract(self, note):
                return dict(zip(ledger.FIELDS, spans(note)))

        worker=ThreadingHTTPServer(("127.0.0.1",0),WorkerHandler)
        worker.extractor,worker.device=FixtureExtractor(),"test"
        threading.Thread(target=worker.serve_forever,kwargs={"poll_interval":0.02},daemon=True).start()
        self.addCleanup(worker.server_close)
        self.addCleanup(worker.shutdown)
        with patch.object(app,"WORKER",f"http://127.0.0.1:{worker.server_port}"):
            status = self.send("/api/model")[1]
            self.assertTrue(status["ready"])
            self.assertEqual(status["drafting"], "structured")
            code,raw=self.send("/api/cases/ST-002/extract",{"note":SEED_NOTE})
            self.assertEqual(code,201)
            self.assertEqual(raw["model"],MODEL_ID)
            self.assertEqual(raw["fields"]["plan"]["text"],SEED_FIELDS["plan"])

    def test_source_boundary_and_empty_lookup(self):
        for q in ["What dose for knee pain?","इलाज बताएं","Is this safe during pregnancy?"]:
            self.assertEqual(lookup(q)["status"],"boundary")
        self.assertEqual(lookup("Bluetooth")["passages"],[])
        self.assertEqual(self.send("/api/lookup",{"query":"flexion"})[1]["passages"][0]["id"],"CS-CI-28-37")

    def test_local_origin_and_append_only(self):
        self.assertEqual(self.send("/api/cases",{},{"Origin":"https://example.org"})[0],403)
        self.assertEqual(self.send("/api/cases",headers={"Host":"example.org"})[0],403)
        with closing(ledger.connection()) as db, db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE events SET author='X' WHERE id=1")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM events WHERE id=1")

    def test_private_casebooks(self):
        path="/api/cases"
        code,r=self.send(path,dict(name="Fictional demo",age="55–64",complaint="Voice change",synthetic=True))
        self.assertEqual(code,201)
        other=dict(self.account,username="other.demo")
        self.assertEqual(self.send("/api/register",other)[0],200)
        self.assertNotIn(r["id"],[c["id"] for c in self.send(path)[1]])
        self.assertEqual(self.send(path+"/"+r["id"]+"/timeline")[0],400)

    def test_revoke_export_and_single_use_checkin(self):
        path="/api/cases/ST-001/"
        self.assertEqual(self.send(path+"export",{})[0],400)
        token=self.send(path+"invite",{})[1]["token"]
        obj=dict(token=token,adherence="Partial",function="Fictional activity",pain=2)
        self.assertEqual(self.send("/api/patient-checkin",obj,{"Cookie":""})[0],201)
        self.assertEqual(self.send("/api/patient-checkin",obj)[0],400)
        obj["token"]=self.send(path+"invite",{})[1]["token"]
        permissions=dict(care=True,followup=False,rwe=True,revision=0)
        self.assertEqual(self.send(path+"consent",permissions)[0],201)
        self.assertEqual(self.send(path+"invite",{})[0],400)
        status,res=self.send(path+"export",{})
        self.assertEqual(status,201)
        self.assertEqual(res["outcomes"],[{"pain":7},{"pain":6},{"pain":4}])
        self.assertEqual(self.send(path+"consent",dict(permissions,revision=1,followup=True))[0],201)
        self.assertEqual(self.send("/api/patient-checkin",obj)[0],400)
        self.assertEqual(self.send(path+"consent",dict(permissions,revision=2,care=False))[0],201)
        self.assertEqual(self.send(path+"timeline")[1],[])
        for action in ["export","decisions","extract","followup","invite"]:
            self.assertEqual(self.send(path+action,self.decision())[0],400)

    def test_clinical_review_and_storage(self):
        path="/api/cases/ST-001/"
        obj=self.decision(dosha="Vata",agni="Documented",medicines="Warfarin",dravya="Shallaki")
        code,result=self.send(path+"decisions",dict(obj,safety_reviewed=True))
        self.assertEqual(code,422)
        self.assertIn("interaction",[f["code"] for f in result["safety"]["flags"]])
        obj.pop("dravya")
        self.assertEqual(self.send(path+"decisions",obj)[0],400)
        self.assertEqual(self.send(path+"decisions",dict(obj,safety_reviewed=True))[0],201)
        self.assertEqual(self.send(path+"timeline")[1][0]["payload"]["dosha"],"Vata")
        from clinical import outcomes
        self.assertEqual(outcomes({"shoola":"0","koos":100,"womac":96}),{"shoola":0,"koos":100,"womac":96})
        for k,v in [("shotha",4),("koos",-1),("womac",97)]:
            with self.assertRaises(ValueError):
                outcomes({k:v})

    def test_scrubbed_context_and_source_validation(self):
        note="Name: Demo Person; Phone: 9876543210\nPain when bending.\nDosha: Vata"
        def fixture(path,clean,context):
            self.assertNotIn("Demo Person",clean)
            self.assertNotIn("9876543210",clean)
            self.assertTrue(0<len(context)<=3)
            return {"fields":dict(finding=spans(clean)[1],plan=None,rationale=None)}
        with patch.object(app,"local_worker",side_effect=fixture):
            code,result=self.send("/api/cases/ST-001/extract",dict(note=note,assisted=True))
        self.assertEqual(code,201)
        self.assertEqual(result["clinical"]["dosha"],"Vata")
        with self.assertRaises(ValueError):
            app.checked_draft(note,{"fields":dict.fromkeys(ledger.FIELDS,spans(note)[0])})

    def test_review_probes_and_audit(self):
        import clinical, privacy, evaluate
        for obj,age,expected in evaluate.read("review_probes.json"):
            self.assertIn(expected,[f["code"] for f in clinical.check(obj,age)["flags"]])
        with closing(privacy.workspace("test.vaidya")) as db, db:
            privacy.audit(db,"ST-001","test.vaidya","demo")
            for sql in ["UPDATE audit_logs SET actor='x'","DELETE FROM audit_logs"]:
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(sql)

    def test_monograph_safety_and_prose_extraction(self):
        import clinical
        from grounding import corpus, verify_citations
        from worker import extract_spans
        # Safe Yogaraja Guggulu within 3 g/day + Ushna Jala -> review (signable once safety_reviewed=True)
        path="/api/cases/ST-001/"
        safe_obj=self.decision(
            dosha="Vata-Kapha", agni="Mandagni", yoga="Yogaraja Guggulu",
            matra="500 mg BD", anupana="Ushna Jala", medicines="Ibuprofen 400 mg PRN",
            reference_id="AFI-YG-GUGGULU", support_confirmed=True, safety_reviewed=True,
        )
        code, rec = self.send(path+"decisions", safe_obj)
        self.assertEqual(code, 201, rec)
        # Safe Yogaraja Guggulu within 3 g/day + Ushna Jala + external Mahanarayana Taila -> review (NOT hold!)
        combo_prose = (
            "58F with Vata-Kapha Janu Sandhigata Vata, Mandagni, taking Ibuprofen 400 mg PRN. "
            "Advise Yogaraja Guggulu 500 mg BD with warm water and external Mahanarayana Taila Abhyanga."
        )
        combo_ext = clinical.extract_ayurvedic_fields(combo_prose)
        self.assertEqual(combo_ext["matra"], "500 mg BD")
        combo_chk = clinical.check({"note": combo_prose}, "55–64")
        self.assertEqual(combo_chk["status"], "review")
        self.assertNotIn("route_violation", [f["code"] for f in combo_chk["flags"]])
        # Hard blocks: oral Mahanarayana Taila, >3g/day Yogaraja Guggulu, Schedule E1 Vatsanabha
        for bad in [
            dict(plan="Mahanarayana Taila oral 10 ml BD"),
            dict(plan="Mahanarayana Taila 10 ml orally with warm water"),
            dict(plan="Yogaraja Guggulu 3 g BD with Ushna Jala"),
            dict(plan="Vatsanabha 30 mg BD"),
        ]:
            c, res = self.send(path+"decisions", self.decision(**bad, revises=rec["id"], safety_reviewed=True))
            self.assertEqual(c, 422, bad)
            self.assertEqual(res["safety"]["status"], "hold")
        # Natural-prose extraction
        prose = "58F with Vata-Kapha Sandhigata Vata, Mandagni, taking Ibuprofen 400 mg. Plan: Yogaraja Guggulu 500 mg BD with Ushna Jala."
        ext = clinical.extract_ayurvedic_fields(prose)
        self.assertEqual(ext["dosha"], "Vata-Kapha")
        self.assertEqual(ext["agni"], "Mandagni")
        self.assertIn("Yogaraja Guggulu", ext["yoga"])
        self.assertEqual(ext["anupana"], "Ushna Jala")
        # >9 sentence extract_spans & citation fabrication rejection
        long_note = " ".join(f"Sentence {i}." for i in range(1, 13))
        self.assertEqual(len(extract_spans(long_note)), 9)
        ver = verify_citations("Joint flexion pain", [corpus()[0], {"id": "FAKE-999", "span": "fake"}])
        self.assertFalse(ver[0]["fabricated"])
        self.assertTrue(ver[1]["fabricated"])

    def test_v1_aliases_csv_export_and_remote_proxy_headers(self):
        import os
        # Test /api/v1/ aliases and CSV export
        self.assertEqual(self.send("/api/v1/corpus/verses/CS-CI-28-37")[0], 200)
        self.assertEqual(self.send("/api/v1/corpus/verses/MISSING-999")[0], 404)
        code, c = self.send("/api/v1/cases", dict(synthetic=True, name="V1 Case", age="55–64", complaint="Right knee",
                                                     permissions=dict(care=True, followup=True, rwe=True, revision=0)))
        self.assertEqual(code, 201)
        cid = c["id"]
        dcode, drec = self.send(f"/api/v1/cases/{cid}/decisions", self.decision(revises=None))
        self.assertEqual(dcode, 201)
        ocode, _ = self.send(f"/api/v1/cases/{cid}/outcomes", dict(day="2026-12-11", pain=5, womac=42, shoola=2, function="Walks 10 min", interval="Week 2", missing=""))
        self.assertEqual(ocode, 201)
        acode, _ = self.send(f"/api/v1/cases/{cid}/adverse-events", dict(day="2026-12-11", onset="2026-12-10", seriousness="Non-serious", association="Mild gastritis", action="Reduced dose"))
        self.assertEqual(acode, 201)
        tcode, tl = self.send(f"/api/v1/cases/{cid}/timeline")
        self.assertEqual(tcode, 200)
        self.assertEqual(len(tl), 3)
        ecode, csv_bytes = self.send(f"/api/cases/{cid}/export", {"format": "csv"})
        self.assertEqual(ecode, 200)
        self.assertIn(b"womac", csv_bytes)
        # Test ALLOWED_HOSTS + TRUST_PROXY_PROTO=1 for direct tunnel POST
        with patch.dict(os.environ, {"ALLOWED_HOSTS": "tunnel.sandhitrack.test", "TRUST_PROXY_PROTO": "1"}):
            st, _ = self.send("/api/cases", {"synthetic": True, "name": "Tunnel Case", "age": "55–64", "complaint": "Left knee"},
                               headers={"Host": "tunnel.sandhitrack.test", "Origin": "https://tunnel.sandhitrack.test", "X-Forwarded-Proto": "https"})
            self.assertEqual(st, 201)
