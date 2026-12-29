# Evidence-first mobile storytelling and one-variable review

A useful short video is not necessarily a drama. A proof-led explanation, practical demonstration, or recognizable question can work without artificial conflict. Choose fictional drama when it helps viewers understand a decision, not to disguise an advertisement.

## Decide the answer and evidence

- Specify one viewer, a particular situation, one difficulty and a useful next action. Choose a single purpose: reach, validation, developing trust, or conversion. Views, completion, saves and questions are different signals with different denominators, not sales or proof of trust.
- When permission and checked evidence support a genuine result, a concrete visual detail of the result can open the story. Otherwise open with a specific question or openly labeled teaching demonstration. Do not invent a before/after, client, receipt, price, shipment, testimonial, or outcome.
- Make the first few seconds intelligible with audio off: can a reviewer identify the subject and problem from the visible action and legible captions, without watching a previous episode? Deliver a complete answer within one video even if the viewer never returns.
- Show a few concrete actions that change what somebody can see, understand, or decide. Explain their significance and relevant limits. Avoid claims implied by staged visuals.
- Close on a useful visible object, decision, method, or verified result. Allow time to read it; two seconds is a planning default, not a guarantee of comprehension. One small next action is enough.

Review of publicly available author text and sampled video frames suggested that a stable medium or close shot, natural gesture, ordinary setting and precise caption can be stronger than constant cuts. Choose a shot scale that clearly shows the relevant object and action, not a decorative pan. Do not reproduce the author's set, identity, exact visual styling, scripts, voice or recordings.

## Prepare for actual free rendering

Check the user's chosen authorized renderer's actual interface, duration cap, remaining free attempts, portrait output, reference options and sound controls. A model specification is not proof of an account entitlement. If unknown, keep the cap and attempt budget explicitly assumed, not confirmed. Prefer a self-contained short clip before a long sequence when capacity is uncertain. A longer 20–30-second narrative can be useful if the account can actually produce it; it is not mandatory. Do not repeatedly submit failures or switch tools against the user's instruction.

Keep stable visual traits of the person, product, prop and setting. At each boundary record the last visible state and the next starting state. A deliberate new time or setting needs a reason and link to the story. Do not generate a different product or person for every clip. Each spoken line must fit its own time window, including pauses. Use one actual spoken language and a separate translation. Never treat machine-estimated word count as proof of a natural voice.

Use approved actual footage or original generated media with clear disclosures. Research access does not grant redistribution rights. If you cannot play the original, do not report invented timecodes or specific footage faults; provide conditional coaching separately. Generated props cannot prove a transaction. Verify source audio rights too; music-free is a useful default for process demonstrations.

## Optional director preflight

The original schema-1 record and checker remain usable. The optional director extension adds another structured check for mobile stories. It checks declarations, references, timing and continuity; it does **not** prove that media exists, rights are cleared, account limits are current, dialogue is natural, or a video was published.

    python3 scripts/validate_director.py examples/director-restaurant-demo.json
    python3 scripts/validate_director.py path/to/record.json --release-check

The three director examples are synthetic planning fixtures. They have deliberately unknown account limits and pending rights. They should pass planning and fail release checks. They are not completed footage, advertisements, orders or actual diagnoses.

## Director fields

- version = 1, purpose and metric_name: one matching existing metrics entry. Reach uses impressions/view starts; validation completion/correct-answer rate; trust saves or qualified questions as proxies; conversion qualified clicks or orders. An exposure is not a sale.
- story: mode process/diagnosis/drama; hook global time, shot ID, visible detail and evidence references; real result previews require checked non-illustrative evidence tied to the shot. Each process step identifies shot/time/friction/action/meaning. Turning shot required only for drama. Payoff in the last shot names the visual and next action, with a hold that fits the shot.
- anchors and shot_checks: list stable visible traits and the per-shot subject action, change, transition, visible anchors' in/out state, and actual planned spoken language/window in clip-local seconds, or null when silent. Matching adjacent states are required for declared continuity; deliberate cuts need a reason.
- mobile: app, actual timezone-aware observation time, non-sensitive UI evidence reference and free attempts. Unknown is null. Only clips needing video generation consume the planning generation budget; one attempt per generated clip is a lower bound, not proof of success. Recorded screens, actual capture and non-generated diagrams do not require free generation attempts.
- audio: no music or individually checked rights references for cleared music. Music, voice, and media rights still require human review. Model-generated reenactments count as generated and require disclosure; filmed reenactments remain reenactments.
- media_review: null until there is a clip. Record actual media reference and measured duration; relevant checks have a real timestamp, status and note. Watch the entire rendered clip; opening/payoff review notes should cover independent comprehension and static/quiet viewing. Read each caption, listen to dialogue and verify translation. A declared pass cannot prove viewing.
- feedback: optional hypothesis/comparison, one changed variable, observed baseline or null/unobserved. Compare only actual results with appropriate time windows, denominators and comparable groups; note confounders and avoid causal claims from small uncontrolled tests.

## Applications

Restaurant coaching: when the actual source video is accessible and permission allows use, identify a real moment relevant to a new customer's decision, distinguish observation from inference, then propose a specific reshoot. The synthetic plan uses a generic sandwich; no shop, analytics or restaurant diagnosis is claimed.

Product sourcing: separate listing price from verified total, record dates, shipping and destination, and show what was checked versus unknown. The illustrative pouch and blank quote checklist do not demonstrate a real order.

Fictional mini-drama: use a recognizable everyday question and physical decision, consistent people and props, and a useful takeaway. The example delays a lodging booking until checking eligible dates, inclusion and cancellation; all actual offer details require verification.

After publication, identify real new audience questions; preserve each standalone answer. Change one meaningful element, state the hypothesis, collect the matching actual measure, and retain, revise or discard the change. Without data say unknown. If progress does not improve, revisit the audience's problem, value, and type of delivery before making more copies.
