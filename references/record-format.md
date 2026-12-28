# Offline record format (schema v1)

Start with examples/record-template.json, or inspect the two synthetic examples. The file is a planning and review record, not a permission to publish. Use stable non-sensitive IDs; keep actual private evidence separately with appropriate access controls.

| Field | Meaning |
| --- | --- |
| schema, record_id, stage | Schema 1, unique slug, stage: plan/reviewed/published |
| problem | audience, situation, question, value, limits, demand (observed/hypothesis), demand_evidence_ids (checked refs for observed demand) |
| format | aspect, resolution, target_seconds, max_clip_seconds, limit_basis (confirmed_ui/official_reference/assumed) |
| evidence[] | id, kind (observed/source/illustration), checked boolean, source_ref, observation, rights (cleared/pending/not_used), rights_note |
| claims[] | id, kind (fact/advice/hypothesis/illustration), text, evidence_ids; factual case claims need checked non-illustrative evidence; each shot that presents such a claim references the same checked evidence rather than an unrelated source |
| clips[] | id, duration_s, shots[]; every shot has id/start_s/end_s/action/camera/sound/mode/evidence_ids/claim_ids/disclosure/voice_en/voice_zh/caption_en/caption_zh |
| mode | actual, screen_recording, generated, reenactment, diagram. Actual/screen recording need checked evidence. Generated/reenactment require an explicit displayed disclosure. |
| review | Each gate: status (pending/pass/fail/na), note. Gate names: evidence, rights_privacy, disclosure, visual, audio_captions, outcome, platform |
| publication | status draft/published, verified bool, public_url, authorized_destination; do not fill confirmed status until genuinely observed |
| asset | question_family, answer, limits, actual_transcript (empty until verified), reuse_events |
| metrics[] | name, value (number/null), unit, window, source, denominator (when applicable), observed bool; unavailable metrics use null |

The timeline is a planned editorial budget. Shots are contiguous within each clip. Set actual tool caps from the interface where possible; an official model reference is not proof that an individual app account supports it. A 15-second cap can accommodate a 20-second finished plan by two consecutive clips under the limit. Shot times are not necessarily prompt timestamps.

Review-gate notes refer to independently reviewed evidence or explicitly explain an inapplicable gate. Declared published stage or publication status automatically triggers release-level checks, even without the switch. The release check requires reported pass/appropriate na states, cleared rights for evidence used as media or pending reference assets, confirmed app limits, and real transcript for speech. A draft plan may still be useful with pending permissions/review, but cannot pass the release preflight. Evidence not used as media can be cited without asserting permission to redistribute content. Keep the actual rights documents and source material separate.

Generated and staged visual disclosures must actually be visible in the rendered picture if a scene is shown as an example. A field saying it is visible is only a planned requirement, not proof of execution.

The script reports errors and warnings, returns 0 when no errors and 1 when validation fails. It checks type, time relationships, evidence references and declared status. It never downloads, executes or inspects external content, assesses rights or verifies the user actually reviewed the clip. Manual and platform review remain required.
