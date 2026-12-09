# Resume IvyCap Axiom after the prior agent's usage cutoff

I will attach the original assignment brief. Use it with this prompt and `HANDOVER.md`. Continue the implementation and verification from the newest recoverable checkpoint.

## Recover the latest work first

The repository is `Sohamgaonkhadkar/ivycap-axiom`, branch `feat/evidence-research-graph`. The latest published **implementation** checkpoint observed at handoff was `9980b2adc787ef679ea5f92edf011351a144691f`. Later commits on that branch may contain documentation. Public Vercel production last reported `87a8fee`.

1. Inspect the previous agent's workspace and attachments for the checkout, local commits, uncommitted diff, Git bundle, retest logs, and edited PDFs. Check `git status -sb`, `git log -5 --oneline`, `git worktree list`, and `git diff --stat`. Preserve changes before any checkout or pull. Check the current remote branch SHA separately.
2. If a bundle is available, verify it and restore it into a scratch checkout. Compare its restored SHA with the reported local SHA when that value is available. Inspect uncommitted changes separately because a bundle contains commits and refs. If the previous workspace and its bundle are unavailable, resume from the remote branch. State which reported changes were inaccessible and selectively reproduce the missing fixes.
3. Read the latest handover section and `docs/CONTINUATION_PROMPT.md` for architecture, test commands, deployment history, and the full remaining acceptance criteria.

## Evidence from the interrupted session

The prior agent reported 69 passing backend baseline tests, successful frontend lint/build, all 80 desktop role-and-route checks, all 16 pages checked at 390 px, and a synthetic microphone test that covered capture, transcription, interruption, reload, and transcript export. The fresh deterministic Arcadia run verified 54 of 70 candidates and ranked four for diligence. The first local open-weight model launch reportedly found identity evidence for three organisations outside the seed catalogue, including New Development Bank. This establishes a discovery lead and identity evidence. Mandate, cheque size, qualification, and outreach generation each require their own evidence.

That agent reported lengthening the bounded local-model timeout, preserving both geographies when a brief explicitly says “Indian and global,” and correcting a citation-review mismatch between claim IDs and statement numbers. It reported adding regressions. It began a local Qwen retest. The usage cutoff arrived before a final retest result, final commit, updated PDF delivery, or verified bundle was reported. Treat these as open until the filesystem or logs establish the outcome.

## Finish in this order

1. Recover the result of the existing local-model retest or rerun it through the normal authenticated research launch path. If the prior local provider implementation survives, use its actual documented launch command and limits. Record the brief, model, interpretation, search queries, retrieved URLs, new verified entities, qualification decisions, cited answers, and reviewed draft pairs. Verify the timeout, geography, and citation fixes with focused regressions. Preserve the result logs before starting more work.
2. Use those results to complete the original brief. Prioritise the gap between four diligence prospects and the top-15 target. Support each qualification and historical cheque signal with appropriate public evidence. Preserve the provenance of the separately researched 15-prospect list. Keep eligibility and prospective commitments marked unknown where evidence is missing. For outreach and voice, keep human approval, consent, suppression, and sandbox execution intact. The candidate owns the two genuine practice calls and the demo recording.
3. Check the latest one-page design and evaluation PDFs against the measured results. Validate their page count and render them for inspection. Update `HANDOVER.md` and `TEST_REPORT.md` with the latest results, exact code SHA, and any blockers. Run the relevant backend tests, frontend lint/build, and any changed browser paths. Reuse verified desktop and mobile results for the same build where the changes warrant it.
4. Commit coherent changes and push to `feat/evidence-research-graph`. Verify that the remote SHA matches local `HEAD`. The previous session reported HTTP 401. A later documentation push from a different workspace does not recover the prior local commits. If GitHub access still prevents publishing the implementation, create a complete bundle of the implementation branch, validate it by restoring it in a fresh checkout, compare the SHA with local `HEAD`, and provide the bundle, SHA, and recovery command.
5. If authenticated Vercel access is available, verify the intended deployed revision and do a runtime smoke test against isolated data. Keep protection and production data in place. Record the exact served revision and any access or deployment blocker. Keep credentials and private participant material out of repository history and logs.

Finish with what you recovered, what you verified, the published branch and exact SHA or bundle, the deployed revision if verified, and the remaining submission items. If the session is nearing its limit, checkpoint immediately so later work can resume without repeating tests.
