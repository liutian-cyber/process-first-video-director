# Process-first Video Director

**Public starter v0.1.1 — this tool plans and structurally checks short-video drafts; it does not generate or publish media.**

A compact, industry-neutral workflow for planning short videos as reusable answers to audience questions. Start with a real problem, show the process that answers it, check every claim and its right to be shown, and keep the transcript/evidence so the next answer builds on the last.

Why: past draft workflows exposed weaknesses in process clarity, continuity, natural speech, visible actions and factual qualification. This skill turns those failure modes into concrete checks, not claims of successful commercial delivery. It works for sourcing goods, restaurant video coaching, services, crafts or software tutorials.

## Use

1. Read SKILL.md and the relevant references. No external installation or paid API is required.
2. Start with a question, evidence inventory, a staged-versus-real decision and shot plan.
3. Copy examples/record-template.json for a structured record. Run: python3 scripts/validate_record.py path/to/record.json. Add --release-check only when review evidence is ready.
4. Attach the verified transcript, source IDs, outcome and reuse log after actual production and publication.

This is an independent workflow informed by publicly available research, not affiliated with or endorsed by the creator cited in NOTICE or by the referenced tool/repository owners. Always manually inspect actual generated output and verify evidence and permissions before use.

Examples are fictional teaching plans, not customer orders or actual restaurant diagnoses. The validator is a local preflight only: no media recognition, URL downloads, rights verification, uploads, tracking or publication actions.

- [中文说明](README.zh-CN.md)
- [Directing guide](references/directing.md)
- [Examples](references/examples.md)
- [Review, release and reuse](references/review-and-reuse.md)
- [Record fields](references/record-format.md)
- [Source notes](NOTICE)

Run tests: python3 -m unittest discover -s tests -v.

The original text and validator are released under Apache-2.0; see LICENSE and NOTICE. No third-party scripts, videos, model weights, media or business source code are included. The first public edition is distributed in a dedicated branch, separately from the game-release skill. The 21 synthetic tests cover record structure, not actual video or platform verification.
