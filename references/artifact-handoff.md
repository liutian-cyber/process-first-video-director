# Recover and verify media before review

A helper's completed status, a file attachment row, an expiring file reference, and a playable original are four different things. Use one task identity and distinguish dispatch, acknowledgement, observed progress, artifact retrieval, and independent review. A failed attachment download does not establish a failed generation. Do not regenerate or spend another attempt just because delivery failed.

## Recover the existing artifact

1. Read the original task and authenticated receipt, record task identity, intended mailbox/recipient, stable message ID, exact attachment name and MIME part. Record sender-declared size, SHA-256, duration and dimensions as **claims**, not verification. A login address is not necessarily the reply mailbox.
2. Fetch the original via the service's documented, authorized attachment method. If an attachment ID fails and the service explicitly supports another displayed identifier (such as a MIME part ID), use that documented path once. Do not guess IDs, use a different account to bypass permissions, or assume a file reference is a local file. If a successful response supplies an authorized short-lived download reference, retrieve it promptly and privately. Keep it out of public logs, archives and posts. If no authorized read path exists, use a permitted original-file handoff; do not force the user to regenerate.
3. Independently compare local bytes and SHA against the sender's exact declared values. If no trusted expected checksum exists, record the local digest and lower the claim to "retrieved artifact, exact sender identity unverified." A filename or a provider-reported size alone is insufficient.
4. Run an actual local decoder probe and full decode. A matching hash can still identify a broken file. Record geometry, duration, audio presence, codecs and decode outcome. Retain the exact original privately; new edits receive distinct identities.
5. Inspect real samples and the full video at phone scale; compare an independently generated transcript or actual listening with visible captions, intended script and timing. Check silence, audible quality, lip motion, hands and props. ASR agreement does not prove lip synchronization, natural delivery, audio quality, or absence of unauthorized music. OCR does not prove visual continuity. If one of those checks is missing, keep it explicitly pending and do not publish.
6. If a response is received via both an event notification and polling, identify it by mailbox + immutable message ID. Process new evidence once, and tie it to the task and exact artifact. A visible new reply does not prove an event listener ran. Check the actual listener's execution records separately. Preserve the existing successful clip instead of blindly repeating the generation.

## Optional exact local-file check

Requires Python 3 and an existing local FFmpeg/ffprobe; no model, network, credentials or paid API used by this checker. Pass the independent expected digest, byte count and media dimensions from the original sender or authoritative source. Example values below are placeholders, not actual media:

```sh
python3 scripts/check_media_delivery.py original.mp4 \
  --expected-sha256 <64_hex_digits> --expected-bytes <bytes> \
  --expected-width 720 --expected-height 1280 --expected-duration 24 --require-audio
```

A zero exit yields `FILE_VERIFIED_NOT_CONTENT_APPROVED`: expected bytes, SHA-256, selected video stream dimensions, duration (within 0.10 seconds), required audio presence and complete local decode matched. Nonzero is HOLD. Never substitute its result for the independent visual, speech/caption, disclosure, rights or publication review. A reported sender hash must be obtained separately, not copied from your own download to manufacture agreement.
