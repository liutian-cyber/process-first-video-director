"""Synthetic behavior tests only; none implies actual video, rights or release."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_director as v
import validate_record as legacy


def synthetic_record():
    """A copyable director extension attached to an old fictional teaching plan."""
    r = json.loads((ROOT / "examples" / "synthetic-sourcing-plan.json").read_text(encoding="utf-8"))
    r["metrics"] = [
        {"name":"completion_rate","value":None,"unit":"rate","window":"","source":"","denominator":"","observed":False}
    ]
    states = [
        ("generic sample not inspected", "variant shown"),
        ("variant shown", "cost categories checked"),
        ("cost categories checked", "sample inspected"),
        ("sample inspected", "packing method shown"),
    ]
    checks = []
    for i, shot in enumerate(s for c in r["clips"] for s in c["shots"]):
        checks.append({
            "shot_id":shot["id"], "anchor_ids":["sample"], "verb":("point","write","inspect","pack")[i],
            "visible_change":states[i][1], "transition":"start" if i == 0 else "match", "cut_reason":"",
            "state_in":{"sample":states[i][0]}, "state_out":{"sample":states[i][1]},
            "speech":{"lang":"en","start_s":shot["start_s"],"end_s":shot["end_s"]} if shot["voice_en"] else None
        })
    r["director"] = {
        "version":1, "purpose":"validation", "metric_name":"completion_rate",
        "story":{
            "mode":"process",
            "hook":{"shot_id":"shot-1","kind":"problem","at_s":0,"visible_detail":"generic sample and variant card", "evidence_ids":["teaching-props"]},
            "steps":[
                {"shot_id":"shot-1","at_s":2,"friction":"uncertain variant","action":"point to variant","meaning":"verify which sample is offered"},
                {"shot_id":"shot-2","at_s":6,"friction":"listing price omits categories","action":"fill generic cost categories","meaning":"check total before approving"},
                {"shot_id":"shot-3","at_s":13,"friction":"item quality unknown","action":"inspect sample edges","meaning":"do not assume quality"}
            ],
            "turn_shot_id":None,
            "payoff":{"shot_id":"shot-4","at_s":18,"hold_s":2,"visible_detail":"sample protected by padding","next_action":"ask for the packing and cost checklist"}
        },
        "anchors":[{"id":"sample","kind":"product","fixed_traits":"fictional unbranded ceramic sample used in each teaching insert"}],
        "shot_checks":checks,
        "mobile":{"app":"hypothetical free mobile renderer","observed_at":None,"ui_ref":None,"free_attempts":None},
        "audio":{"music":"none","music_evidence_ids":[]},
        "media_review":None, "feedback":None
    }
    return r


def synthetic_release():
    """Fixture deliberately declares fictional review states, never real evidence."""
    r = synthetic_record()
    r["stage"] = "reviewed"
    r["format"]["limit_basis"] = "confirmed_ui"
    r["director"]["mobile"].update(observed_at="2026-01-01T10:00:00+08:00", ui_ref="SYNTHETIC UI reference only", free_attempts=2)
    r["asset"]["actual_transcript"] = "SYNTHETIC TEST declaration — no recording."
    r["evidence"][0].update(rights="cleared", rights_note="SYNTHETIC declaration — no media.")
    for gate in r["review"].values():
        gate.update(status="pass", note="SYNTHETIC declaration only.")
    r["director"]["media_review"] = {
        "media_ref": "SYNTHETIC MEDIA reference, nonexistent",
        "actual_duration_s":20,
        "checks":[{"gate":gate,"status":"pass","at_s":at,"note":"SYNTHETIC inspection declaration, not an actual review."}
                  for gate, at in zip(v.REVIEW_GATES, (0,2,7,18,13,17,7,0))]
    }
    return r


class DirectorTests(unittest.TestCase):
    def assert_fail(self, record, expected, release=False):
        errors, _ = v.validate(record, release)
        self.assertTrue(any(expected in e for e in errors), errors)

    def test_legacy_unchanged(self):
        r = synthetic_record()
        del r["director"]
        self.assertFalse(legacy.validate(r)[0])
        self.assert_fail(r, "record.director")

    def test_independent_process_plan_accepted_unknown_free_is_warning(self):
        r = synthetic_record()
        errors, warnings = v.validate(r)
        self.assertFalse(errors, errors)
        self.assertTrue(any("free attempt budget unknown" in w for w in warnings))
        self.assertIsNone(r["director"]["story"]["turn_shot_id"])

    def test_purpose_metric_pair_mismatch(self):
        r = synthetic_record()
        r["director"]["purpose"] = "conversion"
        self.assert_fail(r,"metric matching")
    
    def test_duplicate_metric_name_rejected(self):
        r = synthetic_record()
        r["metrics"].append(copy.deepcopy(r["metrics"][0]))
        self.assert_fail(r,"exactly one record.metrics")

    def test_wrong_metric_unit(self):
        r = synthetic_record()
        r["metrics"][0]["unit"] = "count"
        self.assert_fail(r,"metric unit")

    def test_metric_without_source_cannot_claim_observed(self):
        r = synthetic_record()
        r["metrics"][0].update(value=.9,observed=True)
        self.assert_fail(r,"source: required text")

    def test_result_preview_requires_real_evidence(self):
        r = synthetic_record()
        r["director"]["story"]["hook"]["kind"] = "result_preview"
        self.assert_fail(r,"checked non-illustrative")

    def test_checked_evidence_on_generated_preview_does_not_prove_event(self):
        r = synthetic_record()
        r["evidence"][0].update(kind="source",checked=True,rights="cleared",rights_note="SYNTHETIC evidence declaration")
        r["director"]["story"]["hook"]["kind"] = "result_preview"
        self.assert_fail(r,"generated or staged")

    def test_proof_first_actual_fixture_accepted(self):
        r = synthetic_record()
        r["evidence"][0].update(kind="source",checked=True,rights="cleared",rights_note="SYNTHETIC evidence declaration")
        r["clips"][0]["shots"][0].update(mode="actual")
        r["director"]["story"]["hook"]["kind"] = "result_preview"
        self.assertFalse(v.validate(r)[0])

    def test_late_hook_and_global_time(self):
        r = synthetic_record()
        r["director"]["story"]["hook"].update(shot_id="shot-2",at_s=4)
        self.assert_fail(r,"by 3s")
        r = synthetic_record();r["director"]["story"]["steps"][2]["at_s"]=3
        self.assert_fail(r,"global interval")

    def test_no_steps_or_no_payoff(self):
        r = synthetic_record();r["director"]["story"]["steps"]=[]
        self.assert_fail(r,"at least one concrete process")
        r = synthetic_record();r["director"]["story"]["payoff"]["next_action"]=""
        self.assert_fail(r,"next_action: concrete text")

    def test_payoff_hold_warn_or_fail(self):
        r = synthetic_record();r["director"]["story"]["payoff"]["hold_s"]=1
        errors,warnings=v.validate(r)
        self.assertFalse(errors,errors)
        self.assertTrue(any("hold under 2s" in w for w in warnings))
        r["director"]["story"]["payoff"]["hold_s"]=3
        self.assert_fail(r,"hold extends outside")

    def test_drama_needs_turn_but_process_does_not(self):
        r = synthetic_record();r["director"]["story"]["mode"]="drama"
        self.assert_fail(r,"intermediate turning step")
        r["director"]["story"]["turn_shot_id"]="shot-2"
        self.assertFalse(v.validate(r)[0])

    def test_abstract_action_and_missing_anchors(self):
        r = synthetic_record();r["director"]["shot_checks"][0]["verb"]="cinematic pan"
        self.assert_fail(r,"concrete subject action")
        r = synthetic_record();r["director"]["shot_checks"][0]["anchor_ids"]=[]
        self.assert_fail(r,"visible anchor")

    def test_continuity_drift_rejected_and_deliberate_scene_allows_cut(self):
        r = synthetic_record();r["director"]["shot_checks"][1]["state_in"]["sample"]="different state"
        self.assert_fail(r,"state drift")
        r["director"]["shot_checks"][1]["transition"]="new_scene"
        self.assert_fail(r,"cut_reason")
        r["director"]["shot_checks"][1]["cut_reason"]="declared time/location cut with explicit product anchor"
        self.assertFalse(v.validate(r)[0])

    def test_mobile_aspect_resolution(self):
        r = synthetic_record();r["format"]["aspect"]="16:9"
        self.assert_fail(r,"aspect must be")
        r = synthetic_record();r["format"]["resolution"]="1280x720"
        self.assert_fail(r,"resolution does not match")

    def test_confirmed_ui_requires_evidence(self):
        r = synthetic_record();r["format"]["limit_basis"]="confirmed_ui"
        self.assert_fail(r,"confirmed UI cap requires")

    def test_free_clip_budget(self):
        r = synthetic_record();r["director"]["mobile"]["free_attempts"]=1
        self.assert_fail(r,"exceed declared free attempt")
        r["director"]["mobile"]["free_attempts"]=True
        self.assert_fail(r,"nonnegative integer")

    def test_actual_or_diagram_edit_has_no_ai_attempt_requirement(self):
        for mode in ("actual", "screen_recording", "diagram", "reenactment"):
            r = synthetic_release()
            # A simulated declaration, not a real recording or authorization.
            r["evidence"][0].update(kind="source",checked=True,rights="cleared",rights_note="SYNTHETIC only")
            for clip in r["clips"]:
                for shot in clip["shots"]:
                    shot["mode"] = mode
            for budget in (0, None):
                r["director"]["mobile"]["free_attempts"] = budget
                errors,warnings=v.validate(r,True)
                self.assertFalse(errors,(mode,budget,errors))
                self.assertFalse(any("free attempt budget unknown" in w for w in warnings))

    def test_mixed_edit_counts_only_clips_with_generated_shots(self):
        r=synthetic_record()
        r["evidence"][0].update(kind="source",checked=True,rights="cleared",rights_note="SYNTHETIC only")
        for shot in r["clips"][1]["shots"]:
            shot["mode"]="actual"
        r["director"]["mobile"]["free_attempts"]=1
        self.assertFalse(v.validate(r)[0])
        r["director"]["mobile"]["free_attempts"]=0
        self.assert_fail(r,"planned generated clips exceed")

    def test_per_shot_english_window_not_hidden_by_silent_shot(self):
        r = synthetic_record()
        r["clips"][0]["shots"][0]["voice_en"]="word "*20
        r["director"]["shot_checks"][0]["speech"].update(end_s=1)
        self.assert_fail(r,"severe English window overload")

    def test_per_shot_chinese_window(self):
        r = synthetic_record()
        r["clips"][0]["shots"][0]["voice_zh"]="字"*50
        r["director"]["shot_checks"][0]["speech"].update(lang="zh",end_s=1)
        self.assert_fail(r,"severe Chinese window overload")

    def test_speech_window_must_fall_within_shot(self):
        r = synthetic_record();r["director"]["shot_checks"][0]["speech"]["end_s"]=5
        self.assert_fail(r,"outside referenced clip-local shot")

    def test_music_needs_specific_checked_rights_source(self):
        r=synthetic_record();r["director"]["audio"]["music"]="cleared"
        self.assert_fail(r,"specific signed/cleared source")
        r=synthetic_release()
        r["director"]["audio"].update(music="cleared",music_evidence_ids=["teaching-props"])
        self.assert_fail(r,"not verified/cleared",True)

    def test_actual_review_declarations_require_media_and_time(self):
        r=synthetic_release();r["director"]["media_review"]=None
        self.assert_fail(r,"release requires actual media",True)
        r=synthetic_release();r["director"]["media_review"]["checks"][0]["at_s"]=99
        self.assert_fail(r,"outside media",True)
        r=synthetic_release();r["director"]["media_review"]["checks"][6]["status"]="na"
        self.assert_fail(r,"translation: actual review not passed",True)

    def test_placeholder_disclosure_cannot_pass_director_release(self):
        # The legacy preflight only checks nonempty disclosure.
        r=synthetic_release();r["clips"][0]["shots"][0]["disclosure"]="TBD"
        # A future validator should not exempt this: only declared meaningful
        # disclosure text, no automated proof that it was actually rendered.
        self.assert_fail(r,"disclosure: concrete",True)

    def test_release_structure_only_fixture(self):
        r = synthetic_release()
        errors,warnings=v.validate(r,True)
        self.assertFalse(errors,errors)
        self.assertTrue(any("declarations only" in w for w in warnings))

    def test_feedback_unknown_is_hypothesis_and_one_variable(self):
        r=synthetic_record()
        b={"value":None,"observed":False,"source":"","window":"","denominator":""}
        r["director"]["feedback"]={"mode":"hypothesis","changed_variable":"hook","baseline":b}
        self.assertFalse(v.validate(r)[0])
        r["director"]["feedback"]["mode"]="comparison"
        self.assert_fail(r,"requires observed baseline")
        r["director"]["feedback"]["changed_variable"]=["hook","caption"]
        self.assert_fail(r,"exactly one test variable")

    def test_feedback_measured_comparison_requires_denominator(self):
        r=synthetic_record()
        r["metrics"][0].update(value=.6,observed=True,source="SYNTHETIC measurement",window="test window B",denominator="100 starts")
        b={"value":.4,"observed":True,"source":"SYNTHETIC baseline","window":"test window A","denominator":""}
        r["director"]["feedback"]={"mode":"comparison","changed_variable":"hook","baseline":b}
        self.assert_fail(r,"baseline.denominator")
        b["denominator"]="100 starts"
        errors,warnings=v.validate(r)
        self.assertFalse(errors,errors)
        self.assertTrue(any("confounders" in w for w in warnings))

    def test_cli_fails_without_director_or_late_hook(self):
        r=synthetic_record();r["director"]["story"]["hook"].update(shot_id="shot-2",at_s=5)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"fixture.json";path.write_text(json.dumps(r),encoding="utf-8")
            out=subprocess.run([sys.executable,str(ROOT/"scripts"/"validate_director.py"),str(path)],capture_output=True,text=True)
            self.assertEqual(out.returncode,1)
            self.assertEqual(json.loads(out.stdout)["status"],"fail")
    

if __name__=="__main__":
    unittest.main()
