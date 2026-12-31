---
name: process-first-video-director
description: Develop practical short videos from recurring audience problems, real evidence and visible process steps. Use for topic selection, storyboards, bilingual natural dialogue and captions, reference-driven video prompts, truthful publishing checks, and turning verified content into reusable knowledge assets. Not a video generator or a guarantee of reach, revenue, or rights clearance.
---

# Process-first video director

Produce a useful answer that can be seen in the footage, not a slogan that could fit any business. A viewer should leave with a concrete decision, useful check, or repeatable action. Keep each video useful on its own, then connect it to a growing question-and-answer library.

## 1. Decide the job before describing shots

Identify the audience, situation, recurring problem, consequence, useful action, and limits of the answer. Use actual questions or observed friction when available. If demand is only an idea, label it a hypothesis. Choose one task per short; don't promise results you cannot verify.

Separate:
- **Evidence:** what the source actually shows or says; source/time range and rights status.
- **Interpretation:** what may explain it, with uncertainty.
- **Instruction:** what the viewer can try next.
- **Illustration:** a sample or reenactment, never proof that an order, sale, visit, test or result occurred.

If the user wants a real case and footage cannot be accessed, don't substitute a made-up case. Provide a useful conditional plan, mark missing evidence, or offer a clearly labeled teaching demonstration. Public availability does not equal permission to reuse footage.

## 2. Turn the process into a visual narrative

For evidence-first mobile shorts, consult [story and director preflight](references/evidence-first-story.md). Choose one audience decision and one measurement purpose; a standalone answer is more important than a fixed plot or high cut count. A checked real result may be the opening visual, otherwise open with a specific question or openly labeled illustration. Use a dramatic turn only when it clarifies the decision.

Start with a concrete problem or an action that makes the problem apparent. Show progressively useful steps; when there is a result, show what can actually be observed. End with one actionable takeaway or honest next step.

Use each shot for one main visible action, one camera behavior, and one clear purpose. Settle identity, scene and prop references before video; keep clothing, lighting, relative size, screen direction and object continuity across clips. Avoid extra performers, busy pans, complicated handoffs, fictional receipts, unreadable precision text and decorative action that misleads.

For each shot plan: clip/shot ID, approximate time budget, action, framing and camera, relevant source IDs, sound, spoken line, subtitle and disclosure. Use [directing](references/directing.md) for prompts, audio and continuity and [examples](references/examples.md) for sourcing and restaurant cases. Planning time is not a promise the generative model will hit exact timing.

## 3. Render only within actual capability

If asked for prompts, deliver prompts, not claimed video output. Respect the user’s chosen renderer; do not substitute one merely because it is available. Put duration, orientation, resolution and other UI controls on a separate settings line. Verify currently available tool settings first. For Doubao/Seedance 2.0, published documentation describes up to 15 seconds per audiovisual output; the mobile UI may offer less. For free-tier generation, verify the actual account UI. Design one short problem–action–answer clip per generation, with a clear opening by 3 seconds and a final 2-second reveal. Do not spend credits testing unavailable settings. In one manually generated free-account test, two 15.07-second 720×1280 clips with AAC audio were supplied for review; that is evidence for this account/test only, not a general quota or resolution guarantee. For longer videos use two compatible clips only if both can be generated without extra cost. A useful default is 9:16, 720p when adequate, natural sound, restrained motion, English speech for English-speaking viewers, accurately translated Chinese script.

If a clip is rejected, assess the tool's explanation, rights and input safety. Simplify legitimately; do not bypass restrictions or repeatedly submit the same failed prompt. Keep actual evidence footage unchanged. Prompting or a structural test does not establish good lip sync, clear hands, or factual accuracy.

## 4. Review and publish only after evidence is ready

First distinguish a sender claim from the actual artifact. Recover the existing original, verify its exact bytes and independently decode it using [artifact handoff](references/artifact-handoff.md) before content review. Do not regenerate solely because a transfer failed. Read [review and reuse](references/review-and-reuse.md). Watch the rendered clip, check each claimed fact against its source, inspect hand/object integrity, voice, subtitle meaning/timing and crop, and confirm identity/continuity and applicable rights. Synthetic or staged scenes that could be mistaken for documentary proof need visible, understandable disclosure. Fix discrepancies or remove affected assertions; a good-looking false detail is unacceptable.

Never claim a video, publication, sale, shipping event, tested conversion improvement or audience metric unless separately verified. Only publish with user authorization and explicit destination. If upload status is unknown, read it back before retrying.

## 5. Keep the value reusable

After actual production, archive verified transcript, evidence IDs and timestamps, source rights, public version (if authorized), problem solved and limits, question tags, and repeatable action. Group recurring problems across cases rather than regenerating identical content. Use actual analytics and questions to improve one significant variable at a time. Unknown metrics stay unknown; reuse means actual subsequent use, not a hypothetical one.

## Optional offline structural check

Copy examples/record-template.json and fill your own plan. See [record fields](references/record-format.md). Run:

~~~sh
python3 scripts/validate_record.py plan.json
python3 scripts/validate_record.py plan.json --release-check
~~~

The first catches malformed records and common evidence/timing mistakes; declaring a record published automatically triggers the same stricter checks as the second, which requires reported review states and cleared referenced rights. Neither plays media, verifies URLs, validates ownership, guarantees quality, nor authorizes publication. Keep private source data outside this distributable skill.

## Additional director preflight (v0.1.2)

For new mobile stories, inspect the three fictional director examples in examples/, add the director extension and run python3 scripts/validate_director.py plan.json. The optional checker verifies chronological story points, proof-led openings, purpose/metric match, stable object states, generation-only free attempt budget, individual spoken windows, and review declarations. Original schema 1 remains unchanged. Use --release-check only with actual fully reviewed media. Both tools check structured declarations, not media, rights or publishing. See [the director reference](references/evidence-first-story.md).
