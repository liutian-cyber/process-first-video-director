# Process-first Video Director

**Public starter v0.1.3 — this tool plans and structurally checks short-video drafts; it does not generate or publish media.**

A compact, industry-neutral workflow for planning short videos as reusable answers to audience questions. Start with a real problem, show the process that answers it, check every claim and its right to be shown, and keep the transcript/evidence so the next answer builds on the last.

Why: past draft workflows exposed weaknesses in process clarity, continuity, natural speech, visible actions and factual qualification. This skill turns those failure modes into concrete checks, not claims of successful commercial delivery. It works for sourcing goods, restaurant video coaching, services, crafts or software tutorials.

## Use

1. Read SKILL.md and the relevant references. No external installation or paid API is required.
2. Start with a question, evidence inventory, a staged-versus-real decision and shot plan.
3. Copy examples/record-template.json for a structured record. Run: python3 scripts/validate_record.py path/to/record.json. Add --release-check only when review evidence is ready.
4. Attach the verified transcript, source IDs, outcome and reuse log after actual production and publication.

This is an independent workflow informed by publicly available research, not affiliated with or endorsed by the creator cited in NOTICE or by the referenced tool/repository owners. Always manually inspect actual generated output and verify evidence and permissions before use.

Examples are fictional teaching plans, not customer orders or actual restaurant diagnoses. The declaration validators remain local structural preflights. The new optional local verifier checks exact expected bytes, hash, dimensions, duration and full decoding of already obtained media; it does not download URLs, establish rights or approve content. No tracking or publication actions.

- [中文说明](README.zh-CN.md)
- [Directing guide](references/directing.md)
- [Examples](references/examples.md)
- [Artifact recovery and local verification](references/artifact-handoff.md)
- [Review, release and reuse](references/review-and-reuse.md)
- [Record fields](references/record-format.md)
- [Source notes](NOTICE)

Run tests: python3 -m unittest discover -s tests -v.

The original text and validator are released under Apache-2.0; see LICENSE and NOTICE. No third-party scripts, videos, model weights, media or business source code are included. The first public edition is distributed in a dedicated branch, separately from the game-release skill. The original 51 declaration tests remain; nine added synthetic local video-file tests cover exact-byte and real decoder checks. Actual content and platform approval remain independent.

## New in v0.1.2

Past drafts exposed vague actions, portrait-format drift, lines too long for their shots and declarations mistaken for evidence. Independent research and discussion led to a proof-led or question-led opening, a useful standalone answer, a visible close, continuity checks and one measurable iteration. The optional director checker preserves the original schema-1 workflow. Three synthetic plans cover restaurant coaching, transparent sourcing and a fictional stay-decision vignette. Run python3 scripts/validate_director.py examples/director-restaurant-demo.json; use --release-check plus actual independent viewing before release. No claim of video production quality, views, commercial success or rendering in this release.
