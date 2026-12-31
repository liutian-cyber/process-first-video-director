#!/usr/bin/env python3
"""Offline structural preflight for an original short-video planning record."""
import argparse
import json
import math
import re
from pathlib import Path

GATES = ("evidence", "rights_privacy", "disclosure", "visual", "audio_captions", "outcome", "platform")
def text(v): return isinstance(v, str) and bool(v.strip())
def number(v): return isinstance(v, (int,float)) and not isinstance(v,bool) and math.isfinite(v)
def slug(v): return isinstance(v,str) and bool(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}",v))
def objects(v): return isinstance(v,list) and all(isinstance(x,dict) for x in v)

def release_required(record, explicit=False):
    if not isinstance(record,dict): return bool(explicit)
    publication=record.get("publication")
    return bool(explicit or record.get("stage")=="published" or
                (isinstance(publication,dict) and publication.get("status")=="published"))

def validate(record, release=False):
    release=release_required(record,release)
    errors, warnings = [], []
    def require(condition,label):
        if not condition: errors.append(label)
        return condition
    def obj(container,key):
        value=container.get(key)
        require(isinstance(value,dict),f"{key}: expected object")
        return value if isinstance(value,dict) else {}
    def array(container,key):
        value=container.get(key)
        require(objects(value),f"{key}: expected object list")
        return value if objects(value) else []
    def fields(container,names,where):
        for key in names:
            require(text(container.get(key)),f"{where}.{key}: required text")
    def index(items,where):
        result={}
        for item in items:
            key=item.get("id")
            if require(slug(key),f"{where}: invalid id") and require(key not in result,f"{where}: duplicate id {key}"):
                result[key]=item
        return result
    def refs(container,key,pool,where):
        v=container.get(key)
        if not require(isinstance(v,list) and all(isinstance(x,str) for x in v),f"{where}.{key}: expected reference IDs"): return []
        require(len(v)==len(set(v)),f"{where}.{key}: duplicate references")
        for ref in v: require(ref in pool,f"{where}.{key}: unknown reference {ref}")
        return [pool[x] for x in v if x in pool]
    if not isinstance(record,dict): return ["record must be an object"],[]
    require(type(record.get("schema")) is int and record["schema"]==1,"schema must be 1")
    require(slug(record.get("record_id")),"record_id must be a slug")
    require(record.get("stage") in ("plan","reviewed","published"),"invalid stage")
    problem=obj(record,"problem")
    fields(problem,("audience","situation","question","value","limits"),"problem")
    require(problem.get("demand") in ("observed","hypothesis"),"problem.demand: invalid")
    fmt=obj(record,"format"); fields(fmt,("aspect","resolution"),"format")
    duration,cap=fmt.get("target_seconds"),fmt.get("max_clip_seconds")
    require(number(duration) and duration>0,"format.target_seconds must be positive")
    require(number(cap) and cap>0,"format.max_clip_seconds must be positive")
    require(fmt.get("limit_basis") in ("confirmed_ui","official_reference","assumed"),"format.limit_basis: invalid")
    if fmt.get("limit_basis")!="confirmed_ui":
        (errors if release else warnings).append("app duration cap not confirmed in actual interface")
    ev=index(array(record,"evidence"),"evidence")
    for k,e in ev.items():
        require(e.get("kind") in ("observed","source","illustration"),f"{k}: invalid evidence kind")
        require(type(e.get("checked")) is bool,f"{k}: checked must be boolean")
        fields(e,("source_ref","observation"),k)
        require(e.get("rights") in ("cleared","pending","not_used"),f"{k}: invalid rights")
        if e.get("rights")=="cleared": fields(e,("rights_note",),k)
        if e.get("kind")=="illustration":
            require(e.get("checked") is not True,f"{k}: illustrative evidence cannot be marked factual checked")
    demand_refs=refs(problem,"demand_evidence_ids",ev,"problem")
    if problem.get("demand")=="observed":
        require(any(x.get("kind") in ("observed","source") and x.get("checked") is True for x in demand_refs),"observed demand lacks checked evidence")
    claims=index(array(record,"claims"),"claims")
    require(bool(claims),"at least one claim or teaching takeaway required")
    for k,c in claims.items():
        fields(c,("text",),k)
        require(c.get("kind") in ("fact","advice","hypothesis","illustration"),f"{k}: invalid claim kind")
        refs0=refs(c,"evidence_ids",ev,k)
        if c.get("kind")=="fact":
            require(any(x.get("kind") in ("observed","source") and x.get("checked") is True for x in refs0),f"{k}: factual claim lacks checked non-illustrative evidence")
    clips=index(array(record,"clips"),"clips")
    require(bool(clips),"at least one clip required")
    total=0; shot_ids=set(); synthetic=False; speech=False; used_claims=set()
    for k,clip in clips.items():
        length=clip.get("duration_s")
        if not require(number(length) and length>0,f"{k}: positive duration required"): continue
        total+=length
        if number(cap): require(length<=cap+.001,f"{k}: exceeds selected per-clip cap")
        shots=array(clip,"shots"); require(bool(shots),f"{k}: no shots")
        last=0; words=0
        for shot in shots:
            sid=shot.get("id"); label=f"{k}/{sid}"
            if require(slug(sid),f"{label}: invalid shot id"):
                require(sid not in shot_ids,f"{label}: duplicate shot id");shot_ids.add(sid)
            fields(shot,("action","camera","sound"),label)
            a,b=shot.get("start_s"),shot.get("end_s")
            if require(number(a) and number(b) and 0<=a<b<=length+.001,f"{label}: invalid shot range"):
                require(abs(a-last)<.01,f"{label}: overlapping/noncontiguous shots")
                last=b
            mode=shot.get("mode")
            require(mode in ("actual","screen_recording","generated","reenactment","diagram"),f"{label}: invalid mode")
            shot_ev=refs(shot,"evidence_ids",ev,label)
            shot_claims=refs(shot,"claim_ids",claims,label)
            used_claims.update(x["id"] for x in shot_claims)
            if mode in ("actual","screen_recording"):
                require(any(x.get("kind") in ("observed","source") and x.get("checked") is True for x in shot_ev),f"{label}: actual media lacks checked evidence")
                for x in shot_ev:
                    if x.get("rights")!="cleared":
                        (errors if release else warnings).append(f"{label}: media rights not cleared for {x['id']}")
            if mode in ("generated","reenactment","diagram"):
                for x in shot_ev:
                    if x.get("rights")=="pending":
                        (errors if release else warnings).append(f"{label}: referenced material rights pending for {x['id']}")
            if mode in ("generated","reenactment"):
                synthetic=True
                require(text(shot.get("disclosure")),f"{label}: synthetic/staged visual needs in-video disclosure")
            shot_checked={x["id"] for x in shot_ev if x.get("checked") is True and x.get("kind") in ("observed","source")}
            for claim in shot_claims:
                if claim.get("kind")=="fact":
                    claim_refs=claim.get("evidence_ids")
                    require(isinstance(claim_refs,list) and any(isinstance(ref,str) and ref in shot_checked for ref in claim_refs),
                            f"{label}: factual explanation lacks same checked reference for {claim['id']}")
            en,zh=shot.get("voice_en"),shot.get("voice_zh")
            require(isinstance(en,str) and isinstance(zh,str),f"{label}: voice fields must be strings")
            if text(en):
                speech=True; require(text(zh),f"{label}: missing Chinese script translation")
                words+=len(en.split())
            elif text(zh): speech=True
            caption_en,caption_zh=shot.get("caption_en"),shot.get("caption_zh")
            require(isinstance(caption_en,str) and isinstance(caption_zh,str),f"{label}: caption fields must be strings")
            if text(en): require(text(caption_en) and text(caption_zh),f"{label}: missing planned bilingual captions")
            elif text(zh): require(text(caption_zh),f"{label}: missing planned Chinese caption")
        require(abs(last-length)<.01,f"{k}: timeline does not cover clip")
        if words*60/length>165: warnings.append(f"{k}: planned English speech exceeds 165 words/minute; review aloud")
    if number(duration): require(abs(total-duration)<.01,"total clip duration differs from target")
    for k in claims:
        require(k in used_claims,f"{k}: claim has no associated shot")
    review=obj(record,"review")
    for gate in GATES:
        g=obj(review,gate); status=g.get("status")
        require(status in ("pending","pass","fail","na"),f"{gate}: invalid review status")
        if status in ("pass","na"): fields(g,("note",),gate)
        # Certain gates always matter; synthetic disclosure and spoken captions are conditionally mandatory.
        if release:
            unconditional=gate in ("evidence","rights_privacy","visual","outcome","platform")
            mandatory=unconditional or (gate=="disclosure" and synthetic) or (gate=="audio_captions" and speech)
            require(status=="pass" if mandatory else status in ("pass","na"),f"{gate}: release review not passed")
    pub=obj(record,"publication")
    require(pub.get("status") in ("draft","published"),"invalid publication.status")
    require(type(pub.get("verified")) is bool,"publication.verified must be boolean")
    if pub.get("status")=="published" or record.get("stage")=="published":
        require(pub.get("status")=="published" and record.get("stage")=="published","published stage/status disagree")
        require(pub.get("verified") is True,"publication not verified")
        fields(pub,("public_url","authorized_destination"),"publication")
        require(isinstance(pub.get("public_url"),str) and pub["public_url"].startswith(("https://","http://")),"public_url needs http(s) address")
    else:
        require(pub.get("verified") is False and not text(pub.get("public_url")),"draft cannot claim verified public publication")
    asset=obj(record,"asset")
    fields(asset,("question_family","answer","limits"),"asset")
    require(isinstance(asset.get("actual_transcript"),str),"asset.actual_transcript must be a string")
    if release and speech: fields(asset,("actual_transcript",),"asset")
    if release: require(record.get("stage") in ("reviewed","published"),"stage is still a plan")
    for i,reuse in enumerate(array(asset,"reuse_events")):
        fields(reuse,("occurred_at","use","record_ref"),f"reuse_events[{i}]")
    for i,m in enumerate(array(record,"metrics")):
        where=f"metrics[{i}]"; fields(m,("name","unit"),where)
        value=m.get("value"); obs=m.get("observed")
        require(type(obs) is bool,f"{where}: observed boolean required")
        if value is None: require(obs is False,f"{where}: unknown metric cannot be observed")
        else:
            require(number(value) and value>=0 and obs is True,f"{where}: metric value must be measured, finite, nonnegative")
            fields(m,("source","window"),where)
            if m.get("unit") in ("rate","percent"): fields(m,("denominator",),where)
            if number(value) and m.get("unit")=="percent": require(value<=100,f"{where}: percent above 100")
            if number(value) and m.get("unit")=="rate": require(value<=1,f"{where}: rate above 1")
    return errors,warnings

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("record",type=Path)
    ap.add_argument("--release-check",action="store_true")
    args=ap.parse_args()
    effective_release=args.release_check
    try:
        obj=json.loads(args.record.read_text(encoding="utf-8"))
        effective_release=release_required(obj,args.release_check)
        errors,warnings=validate(obj,effective_release)
        if isinstance(obj,dict) and ('storyboard' in obj or effective_release or obj.get('stage')=='reviewed'):
            import story_gate
            errors=story_gate.check(obj,'review' if effective_release else 'plan',check_file=True)
            warnings.append("Draft validation alone does not permit rendering. For render or media checks use story_gate.py.")
    except (OSError,UnicodeError,ValueError,TypeError,KeyError,OverflowError) as exc:
        errors,warnings=[f"invalid input: {exc}"],[]
    print(json.dumps({"mode":"release-declaration-preflight" if effective_release else "planning-preflight","status":"fail" if errors else "pass","errors":errors,"warnings":warnings,
                      "limitation":"Structural declarations only; no footage, license, platform or publication verified."},ensure_ascii=False,indent=2))
    return 1 if errors else 0
if __name__=="__main__": raise SystemExit(main())
