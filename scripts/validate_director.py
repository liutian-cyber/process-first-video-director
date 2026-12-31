#!/usr/bin/env python3
"""Additional, optional mobile director preflight for schema-1 planning records.

It verifies declarations and structure, not footage, authorship, rights,
commercial results, account allowance, language quality, or actual playback.
The original validate_record.py remains the schema-1-only entry point.
"""
import argparse
import datetime
import json
import math
import re
from pathlib import Path

import validate_record as base

PURPOSE_METRICS = {
    "reach": {"impressions": ("count",), "view_starts": ("count",)},
    "validation": {"completion_rate": ("rate", "percent"), "correct_answer_rate": ("rate", "percent")},
    "trust": {"saves": ("count",), "qualified_questions": ("count",)},
    "conversion": {"qualified_clicks": ("count",), "orders": ("count",)},
}
CHANGE_VARIABLES = ("hook", "evidence", "step_order", "line", "caption", "payoff")
REVIEW_GATES = ("opening", "evidence", "process", "payoff", "continuity", "audio", "translation", "disclosure")
PLACEHOLDERS = {"tbd", "todo", "n/a", "待定", "待填", "占位", "未填写"}
ABSTRACT_ACTIONS = {"cinematic", "cinematic pan", "beautiful", "emotional", "lifestyle scene", "氛围感", "高级感", "唯美", "特写", "镜头"}
EPSILON = .001


def present(v):
    return base.text(v) and v.strip().lower() not in PLACEHOLDERS


def stamp(v):
    if not present(v):
        return False
    try:
        return datetime.datetime.fromisoformat(v.replace("Z", "+00:00")).utcoffset() is not None
    except (ValueError, OverflowError):
        return False


def validate(record, release=False):
    """Return lists of errors and warnings, incorporating the legacy checks."""
    release = base.release_required(record, release)
    errors, warnings = base.validate(record, release)
    # The baseline schema must be valid before relying on its indexes and timeline.
    if errors:
        return errors, warnings

    def require(condition, message):
        if not condition:
            errors.append(message)
        return condition

    def obj(container, key, where="director"):
        value = container.get(key)
        require(isinstance(value, dict), f"{where}.{key}: expected object")
        return value if isinstance(value, dict) else {}

    def items(container, key, where="director"):
        value = container.get(key)
        require(base.objects(value), f"{where}.{key}: expected object list")
        return value if base.objects(value) else []

    def fields(container, keys, where):
        for key in keys:
            require(present(container.get(key)), f"{where}.{key}: concrete text required")

    def refs(container, key, pool, where):
        values = container.get(key)
        if not require(isinstance(values, list) and all(isinstance(v, str) for v in values),
                       f"{where}.{key}: expected ID list"):
            return []
        require(len(values) == len(set(values)), f"{where}.{key}: duplicate IDs")
        for value in values:
            require(value in pool, f"{where}.{key}: unknown ID {value}")
        return [value for value in values if value in pool]

    d = obj(record, "director", "record")
    require(type(d.get("version")) is int and d["version"] == 1, "director.version: expected 1")
    purpose = d.get("purpose")
    metric_name = d.get("metric_name")
    pvalid = isinstance(purpose, str) and purpose in PURPOSE_METRICS
    require(pvalid, "director.purpose: choose exactly one valid purpose")
    allowed = PURPOSE_METRICS[purpose] if pvalid else {}
    mvalid = isinstance(metric_name, str) and metric_name in allowed
    require(mvalid, "director.metric_name: choose one metric matching the declared purpose")
    metrics = [m for m in record["metrics"] if m["name"] == metric_name]
    require(len(metrics) == 1, "director.metric_name: must identify exactly one record.metrics entry")
    metric = metrics[0] if len(metrics) == 1 else None
    if metric is not None and mvalid:
        require(metric["unit"] in allowed[metric_name], "director.metric_name: metric unit does not match its definition")
    # Legacy validates null/observed and source/window/denominator rules.

    fmt = record["format"]
    require(fmt["aspect"] == "9:16", "director mobile format: aspect must be 9:16")
    m = re.fullmatch(r"\s*(\d+)\s*[x×]\s*(\d+)\s*", fmt["resolution"], re.I)
    if m:
        w, h = int(m.group(1)), int(m.group(2))
        require(w > 0 and h > 0 and abs(w / h - 9 / 16) <= .012,
                "director mobile format: resolution does not match portrait 9:16")
    else:
        warnings.append("director mobile format: pixel resolution unidentified; inspect actual UI/playback")
    mobile = obj(d, "mobile")
    fields(mobile, ("app",), "director.mobile")
    observed_at, ui_ref = mobile.get("observed_at"), mobile.get("ui_ref")
    if fmt["limit_basis"] == "confirmed_ui":
        require(stamp(observed_at) and present(ui_ref),
                "director.mobile: confirmed UI cap requires timezone-aware observed_at and ui_ref")
    else:
        if observed_at is not None or ui_ref is not None:
            require(stamp(observed_at) and present(ui_ref), "director.mobile: partial UI observation declaration")
    attempts = mobile.get("free_attempts")
    # An ordinary actual / screen-recorded / drawn edit needs no AI-generation
    # attempt. A model-rendered reenactment is marked "generated" and disclosed.
    generated_clips = sum(any(s["mode"] == "generated" for s in clip["shots"])
                          for clip in record["clips"])
    if attempts is None:
        if generated_clips:
            (errors if release else warnings).append("director.mobile: free attempt budget unknown; free readiness cannot be confirmed")
    else:
        require(type(attempts) is int and attempts >= 0, "director.mobile.free_attempts: nonnegative integer or null")
        if type(attempts) is int and attempts >= 0:
            require(generated_clips <= attempts, "director.mobile: planned generated clips exceed declared free attempt budget")
            if generated_clips and fmt["limit_basis"] != "confirmed_ui":
                warnings.append("director.mobile: free attempt budget is a planning assumption, not an account observation")
    if "observed_at" not in mobile or "ui_ref" not in mobile or "free_attempts" not in mobile:
        errors.append("director.mobile: explicitly record unknown values as null")

    # Absolute editorial timeline for the story, clip-local windows for speech.
    shot_map = {}
    sequence = []
    offset = 0.0
    for clip in record["clips"]:
        for shot in clip["shots"]:
            key = shot["id"]
            shot_map[key] = (shot, offset + shot["start_s"], offset + shot["end_s"])
            sequence.append(key)
        offset += clip["duration_s"]
    evidence = {e["id"]: e for e in record["evidence"]}
    story = obj(d, "story")
    require(story.get("mode") in ("process", "diagnosis", "drama"), "director.story.mode: invalid")
    hook = obj(story, "hook", "director.story")
    payoff = obj(story, "payoff", "director.story")
    steps = items(story, "steps", "director.story")
    require(bool(steps), "director.story.steps: at least one concrete process step")
    fields(hook, ("visible_detail",), "director.story.hook")
    fields(payoff, ("visible_detail", "next_action"), "director.story.payoff")
    require(hook.get("kind") in ("question", "problem", "result_preview"), "director.story.hook.kind: invalid")

    def event_point(evt, where):
        sid, t = evt.get("shot_id"), evt.get("at_s")
        info = shot_map.get(sid) if isinstance(sid, str) else None
        require(info is not None, f"{where}.shot_id: unknown shot")
        if not require(base.number(t) and t >= 0, f"{where}.at_s: nonnegative global seconds required"):
            return None, info
        if info:
            require(info[1] - EPSILON <= t < info[2], f"{where}.at_s: outside referenced shot's global interval")
        return t, info

    ht, hi = event_point(hook, "director.story.hook")
    pt, pi = event_point(payoff, "director.story.payoff")
    if ht is not None:
        require(ht <= 3 + EPSILON, "director.story.hook: visible hook must appear by 3s")
    hook_refs = refs(hook, "evidence_ids", evidence, "director.story.hook")
    if hi:
        require(all(e in hi[0]["evidence_ids"] for e in hook_refs),
                "director.story.hook.evidence_ids: hook references must also be referenced by that shot")
    if hook.get("kind") == "result_preview":
        usable = [e for e in hook_refs if evidence[e]["checked"] is True and
                  evidence[e]["kind"] in ("observed", "source")]
        require(bool(usable), "director.story.hook: result_preview requires checked non-illustrative evidence")
        if hi:
            require(hi[0]["mode"] in ("actual", "screen_recording", "diagram"),
                    "director.story.hook: generated or staged footage cannot stand in for a real result preview")

    prev = ht
    step_points = []
    for i, st in enumerate(steps):
        where = f"director.story.steps[{i}]"
        fields(st, ("friction", "action", "meaning"), where)
        st_t, _ = event_point(st, where)
        if st_t is not None:
            if prev is not None:
                require(st_t > prev, f"{where}: step must follow earlier hook/step")
            if pt is not None:
                require(st_t < pt, f"{where}: step must precede payoff")
            prev = st_t
            step_points.append((st.get("shot_id"), st_t))
    if ht is not None and pt is not None:
        require(pt > ht, "director.story.payoff: must follow hook")
    if pi:
        require(payoff.get("shot_id") == sequence[-1], "director.story.payoff: use the final shot for a visible close")
    hold = payoff.get("hold_s")
    if require(base.number(hold) and hold > 0, "director.story.payoff.hold_s: positive planned visible hold required"):
        if hold < 2:
            warnings.append("director.story.payoff: visible result hold under 2s; review actual edit")
        if pt is not None and pi is not None:
            require(pt + hold <= pi[2] + EPSILON, "director.story.payoff: hold extends outside payoff shot")
            if pi[2] - (pt + hold) > 2:
                warnings.append("director.story.payoff: ensure result/next action stays clear through the actual end")
    turn = story.get("turn_shot_id")
    if story.get("mode") == "drama":
        require(isinstance(turn, str) and any(sid == turn for sid, _ in step_points),
                "director.story.turn_shot_id: drama needs a concrete intermediate turning step")
    elif turn is not None:
        require(isinstance(turn, str) and any(sid == turn for sid, _ in step_points),
                "director.story.turn_shot_id: optional turn must reference a process step")

    anchor_rows = items(d, "anchors")
    anchors = {}
    for i, row in enumerate(anchor_rows):
        key = row.get("id")
        if require(base.slug(key), f"director.anchors[{i}].id: invalid ID"):
            require(key not in anchors, f"director.anchors: duplicate ID {key}")
            anchors[key] = row
        require(row.get("kind") in ("person", "product", "prop", "place"),
                f"director.anchors[{i}].kind: invalid")
        fields(row, ("fixed_traits",), f"director.anchors[{i}]")
    require(bool(anchors), "director.anchors: at least one stable visual reference")
    checks = {}
    for i, row in enumerate(items(d, "shot_checks")):
        key = row.get("shot_id")
        if require(isinstance(key, str) and key in shot_map, f"director.shot_checks[{i}].shot_id: unknown shot"):
            require(key not in checks, f"director.shot_checks: duplicate shot {key}")
            checks[key] = row
    require(set(checks) == set(sequence), "director.shot_checks: exactly one annotation for every shot")

    prior = None
    for i, sid in enumerate(sequence):
        row = checks.get(sid)
        if row is None:
            prior = None
            continue
        where = f"director.shot_checks/{sid}"
        used = refs(row, "anchor_ids", anchors, where)
        require(bool(used), f"{where}: shot needs at least one visible anchor")
        fields(row, ("verb", "visible_change"), where)
        verb = row.get("verb")
        if present(verb):
            require(verb.strip().lower() not in ABSTRACT_ACTIONS, f"{where}.verb: use a concrete subject action, not an abstract camera mood")
        ins, outs = obj(row, "state_in", where), obj(row, "state_out", where)
        for side_name, side in (("state_in", ins), ("state_out", outs)):
            require(set(side) == set(used) and all(present(v) for v in side.values()),
                    f"{where}.{side_name}: explicit state required for each visible anchor")
        transition = row.get("transition")
        if i == 0:
            require(transition == "start", f"{where}.transition: first shot must start")
        else:
            require(transition in ("match", "new_scene"), f"{where}.transition: use match or new_scene")
        if i > 0 and transition == "match" and prior is not None:
            shared = set(prior) & set(ins)
            require(bool(shared), f"{where}.transition: match requires shared visual anchor")
            for key in shared:
                require(prior[key] == ins[key], f"{where}.transition: shared anchor state drift for {key}")
        if transition == "new_scene":
            fields(row, ("cut_reason",), where)
        prior = outs

        shot = shot_map[sid][0]
        if shot["mode"] in ("generated", "reenactment"):
            require(present(shot.get("disclosure")), f"{where}.disclosure: concrete in-video label required")
        has_en, has_zh = base.text(shot["voice_en"]), base.text(shot["voice_zh"])
        speech = row.get("speech")
        if not (has_en or has_zh):
            require(speech is None, f"{where}.speech: silent shot must use null")
            continue
        if not require(isinstance(speech, dict), f"{where}.speech: spoken shot needs a planned utterance window"):
            continue
        lang = speech.get("lang")
        require(lang in ("en", "zh"), f"{where}.speech.lang: select one actually spoken language")
        words = shot["voice_en"] if lang == "en" else shot["voice_zh"] if lang == "zh" else ""
        require(base.text(words), f"{where}.speech: selected spoken script is empty")
        a, b = speech.get("start_s"), speech.get("end_s")
        if require(base.number(a) and base.number(b) and shot["start_s"] <= a < b <= shot["end_s"] + EPSILON,
                   f"{where}.speech: window outside referenced clip-local shot"):
            sec = b - a
            if lang == "en":
                speed = len(re.findall(r"[\w]+(?:['’-][\w]+)*", words, flags=re.UNICODE)) * 60 / sec
                if speed > 220:
                    errors.append(f"{where}.speech: severe English window overload ({speed:.0f} wpm)")
                elif speed > 165:
                    warnings.append(f"{where}.speech: English window {speed:.0f} wpm; read aloud and check actual recording")
            elif lang == "zh":
                # Conservative rough estimate: CJK letters plus Latin/numeric tokens.
                han = len(re.findall(r"[\u3400-\u9fff]", words))
                latin = len(re.findall(r"[A-Za-z0-9]+", words))
                speed = (han + latin) / sec
                if speed > 8:
                    errors.append(f"{where}.speech: severe Chinese window overload ({speed:.1f} estimated chars/tokens per second)")
                elif speed > 5.5:
                    warnings.append(f"{where}.speech: Chinese window {speed:.1f} estimated chars/tokens per second; read aloud")

    audio = obj(d, "audio")
    music = audio.get("music")
    require(music in ("none", "cleared"), "director.audio.music: choose none or cleared")
    music_refs = refs(audio, "music_evidence_ids", evidence, "director.audio")
    if music == "none":
        require(not music_refs, "director.audio: no-music plan cannot declare music assets")
    elif music == "cleared":
        require(bool(music_refs), "director.audio: music needs specific signed/cleared source evidence")
        for eid in music_refs:
            item = evidence[eid]
            if not (item["kind"] in ("observed", "source") and item["checked"] is True and
                    item["rights"] == "cleared" and present(item.get("rights_note"))):
                (errors if release else warnings).append(f"director.audio: music source {eid} not verified/cleared")
    # This declaration cannot inspect audio or prove absence of music.

    mr = d.get("media_review")
    if mr is not None and not require(isinstance(mr, dict), "director.media_review: object or null"):
        mr = None
    if release:
        require(isinstance(mr, dict), "director.media_review: release requires actual media and manual review")
    if isinstance(mr, dict):
        dur = mr.get("actual_duration_s")
        media_ref = mr.get("media_ref")
        if release or media_ref is not None or dur is not None:
            require(present(media_ref) and base.number(dur) and dur > 0,
                    "director.media_review: actual media reference and measured duration required")
        reviews = {}
        for i, check in enumerate(items(mr, "checks", "director.media_review")):
            gate, status = check.get("gate"), check.get("status")
            where = f"director.media_review.checks[{i}]"
            if require(isinstance(gate, str) and gate in REVIEW_GATES, f"{where}.gate: invalid"):
                require(gate not in reviews, f"{where}.gate: duplicate {gate}")
                reviews[gate] = status
            require(status in ("pass", "fail", "na", "pending"), f"{where}.status: invalid")
            if status in ("pass", "fail", "na"):
                fields(check, ("note",), where)
            t = check.get("at_s")
            if status in ("pass", "fail"):
                require(present(media_ref) and base.number(dur) and dur > 0,
                        f"{where}: reviewed state cannot be declared without actual media")
                require(base.number(t) and t >= 0 and base.number(dur) and t <= dur,
                        f"{where}.at_s: actual review timestamp outside media")
            elif t is not None:
                require(base.number(t) and t >= 0 and base.number(dur) and t <= dur,
                        f"{where}.at_s: invalid review time")
        if release:
            translation = any(base.text(s[0]["voice_en"]) and base.text(s[0]["voice_zh"]) for s in shot_map.values())
            disclosure = any(s[0]["mode"] in ("generated", "reenactment") for s in shot_map.values())
            for gate in REVIEW_GATES:
                mandatory = gate not in ("translation", "disclosure") or (gate == "translation" and translation) or (gate == "disclosure" and disclosure)
                require(reviews.get(gate) == "pass" if mandatory else reviews.get(gate) in ("pass", "na"),
                        f"director.media_review.{gate}: actual review not passed")
    if release:
        warnings.append("director review checks are declarations only; they do not prove the clip or inspection exists")

    feedback = d.get("feedback")
    if feedback is not None and require(isinstance(feedback, dict), "director.feedback: object or null"):
        mode = feedback.get("mode")
        require(mode in ("hypothesis", "comparison"), "director.feedback.mode: invalid")
        require(feedback.get("changed_variable") in CHANGE_VARIABLES,
                "director.feedback.changed_variable: select exactly one test variable")
        baseline = obj(feedback, "baseline", "director.feedback")
        value, observed = baseline.get("value"), baseline.get("observed")
        require(type(observed) is bool, "director.feedback.baseline.observed: explicit boolean required")
        if value is None:
            require(observed is False, "director.feedback.baseline: unknown baseline must be null/unobserved")
        elif require(base.number(value) and value >= 0 and observed is True,
                     "director.feedback.baseline: actual value must be measured/nonnegative"):
            fields(baseline, ("source", "window"), "director.feedback.baseline")
            if metric is not None and metric["unit"] in ("rate", "percent"):
                fields(baseline, ("denominator",), "director.feedback.baseline")
                maximum = 1 if metric["unit"] == "rate" else 100
                require(value <= maximum, "director.feedback.baseline: value outside metric range")
        if mode == "comparison":
            require(value is not None and observed is True and metric is not None and
                    metric.get("value") is not None and metric.get("observed") is True,
                    "director.feedback: comparison requires observed baseline and result; otherwise label hypothesis")
            warnings.append("director.feedback: actual comparison still needs comparable cohorts and confounders; no causal claim")
    return errors, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("record", type=Path)
    ap.add_argument("--release-check", action="store_true")
    args = ap.parse_args()
    release = args.release_check
    try:
        record = json.loads(args.record.read_text(encoding="utf-8"))
        release = base.release_required(record, release)
        errors, warnings = validate(record, release)
        if isinstance(record,dict) and ('storyboard' in record or release or record.get('stage')=='reviewed'):
            import story_gate
            errors=story_gate.check(record,'review' if release else 'plan',check_file=True)
            warnings.append("Draft validation alone does not permit rendering. For render or media checks use story_gate.py.")
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, OverflowError) as exc:
        errors, warnings = [f"invalid input: {exc}"], []
    print(json.dumps({
        "mode": "director-release-declaration-preflight" if release else "director-planning-preflight",
        "status": "fail" if errors else "pass", "errors": errors, "warnings": warnings,
        "limitation": "Structural declarations only; no footage, rights, account limits, speech/translation quality, retention or publication verified."
    }, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
