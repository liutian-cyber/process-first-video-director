"""Synthetic unit tests. No claims of real footage or actual review."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest
import tempfile
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("validator",ROOT/"scripts"/"validate_record.py")
validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)
def fixture(name="synthetic-sourcing-plan.json"):
    return json.loads((ROOT/"examples"/name).read_text(encoding="utf-8"))
class TestValidation(unittest.TestCase):
    def assert_error(self,x,part,release=False):
        errors,_=validator.validate(x,release)
        self.assertTrue(any(part in e for e in errors),errors)
    def test_actual_example_records_plan_only(self):
        for name in ("record-template.json","synthetic-sourcing-plan.json","synthetic-restaurant-plan.json"):
            errors,warnings=validator.validate(fixture(name))
            self.assertFalse(errors,errors)
            self.assertTrue(any("not confirmed" in w for w in warnings))
    def test_plan_not_release(self):
        self.assert_error(fixture(),"release review not passed",True)
    def test_model_limit(self):
        x=fixture();x["format"]["max_clip_seconds"]=8
        self.assert_error(x,"exceeds selected")
    def test_timeline_overlap(self):
        x=fixture();x["clips"][0]["shots"][1]["start_s"]=2
        self.assert_error(x,"overlapping")
    def test_timeline_gap(self):
        x=fixture();x["clips"][0]["shots"][1]["start_s"]=6
        self.assert_error(x,"noncontiguous")
    def test_missing_disclosure(self):
        x=fixture();x["clips"][0]["shots"][0]["disclosure"]=""
        self.assert_error(x,"in-video disclosure")
    def test_unverified_factual_claim(self):
        x=fixture();x["claims"][0]["kind"]="fact";x["claims"][0]["evidence_ids"]=["teaching-props"]
        self.assert_error(x,"factual claim lacks")
    def test_ref_integrity(self):
        x=fixture();x["clips"][0]["shots"][0]["evidence_ids"]=["not-found"]
        self.assert_error(x,"unknown reference")
    def test_missing_translation(self):
        x=fixture();x["clips"][0]["shots"][0]["voice_zh"]=""
        self.assert_error(x,"missing Chinese")
    def test_no_mislabel_actual(self):
        x=fixture();x["clips"][0]["shots"][0]["mode"]="actual"
        self.assert_error(x,"actual media lacks checked evidence")
    def test_observed_demand_needs_checked_source(self):
        x=fixture();x["problem"]["demand"]="observed"
        self.assert_error(x,"observed demand lacks")
    def test_missing_caption(self):
        x=fixture();x["clips"][0]["shots"][0]["caption_zh"]=""
        self.assert_error(x,"missing planned bilingual captions")
    def test_pending_generated_reference_rights(self):
        self.assert_error(fixture(),"referenced material rights pending",True)
    def test_unknown_metric_is_not_zero(self):
        x=fixture();x["metrics"][0]["value"]=0
        self.assert_error(x,"must be measured")
    def test_declared_published_automatically_applies_release_gates(self):
        x=fixture()
        x["stage"]="published"
        x["publication"]={"status":"published","verified":True,"public_url":"https://example.invalid/test","authorized_destination":"SYNTHETIC TEST"}
        self.assert_error(x,"release review not passed",False)
        self.assertTrue(validator.release_required(x))
        status_only=copy.deepcopy(x);status_only["stage"]="plan"
        self.assert_error(status_only,"release review not passed",False)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"fixture.json";f.write_text(json.dumps(x))
            result=subprocess.run([sys.executable,str(ROOT/"scripts"/"validate_record.py"),str(f)],capture_output=True,text=True)
        self.assertEqual(result.returncode,1)
        self.assertEqual(json.loads(result.stdout)["mode"],"release-declaration-preflight")
    def test_each_fact_shot_requires_shared_evidence(self):
        base=fixture()
        base["evidence"]=[{"id":"related-proof","kind":"source","checked":True,"source_ref":"SYNTHETIC TEST","observation":"synthetic","rights":"cleared","rights_note":"test only"},{"id":"other-proof","kind":"source","checked":True,"source_ref":"SYNTHETIC TEST","observation":"unrelated synthetic","rights":"cleared","rights_note":"test only"}]
        base["claims"][0].update(kind="fact",evidence_ids=["related-proof"])
        for clip in base["clips"]:
            for sh in clip["shots"]: sh["evidence_ids"]=["related-proof"]
        for mode in ("actual","screen_recording","diagram","generated","reenactment"):
            x=copy.deepcopy(base);sh=x["clips"][0]["shots"][0];sh.update(mode=mode,evidence_ids=["other-proof"])
            self.assert_error(x,"lacks same checked reference")
        errors,_=validator.validate(base);self.assertFalse(errors,errors)
    def test_draft_not_verified_public(self):
        x=fixture();x["publication"]["verified"]=True
        self.assert_error(x,"draft cannot claim")
    def test_release_synthetic_structure_only(self):
        # Deliberately synthetic mock of reported review declarations, NOT actual video verification.
        x=fixture();x["stage"]="reviewed";x["format"]["limit_basis"]="confirmed_ui"
        x["asset"]["actual_transcript"]="SYNTHETIC TEST transcript declaration, not an actual recording."
        x["evidence"][0].update(rights="cleared",rights_note="SYNTHETIC TEST rights declaration, not real clearance")
        for g in x["review"].values():
            g.update(status="pass",note="SYNTHETIC TEST declaration, not actual review")
        errors,warnings=validator.validate(x,True)
        self.assertFalse(errors,errors)
        self.assertFalse(warnings,warnings)
    def test_release_pending_media_rights(self):
        x=fixture();e=x["evidence"][0];e.update(kind="observed",checked=True,rights="pending",observation="SYNTHETIC TEST only")
        x["clips"][0]["shots"][0]["mode"]="actual"
        self.assert_error(x,"media rights not cleared",True)
    def test_malformed_top_level(self):
        self.assert_error([],"record must be")
    def test_speech_budget_warning(self):
        x=fixture();x["clips"][0]["shots"][0]["voice_en"]="word "*100
        _,warnings=validator.validate(x)
        self.assertTrue(any("words/minute" in w for w in warnings))
if __name__=="__main__":unittest.main()
