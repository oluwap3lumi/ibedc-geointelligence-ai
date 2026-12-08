# Phase 5 release report

The annotated `v0.5.0` tag points to `b05aff2cf6ab833ac025bd5e36be9c9b448e49d0`.
GitHub Actions passed all four jobs for that commit. This verifies the tagged build and a
synthetic deployment. Production sign-in, hosting controls, and operational acceptance
remain open. [Release tag](https://github.com/oluwap3lumi/ibedc-geointelligence-ai/tree/v0.5.0)
· [Tagged commit CI](https://github.com/oluwap3lumi/ibedc-geointelligence-ai/actions/runs/47510981461)

## Build plan exit checklist

| Exit item | Status | Evidence and outstanding verification |
| --- | --- | --- |
| Clean deploy from scratch using only the runbook; ingest refresh works | Partially verified | CI started both production images with isolated synthetic PostGIS and checked migration ordering, readiness, anonymous access denial, and static assets. A separate local drill staged and cleaned 300 synthetic rows, flagged 25 rows as invalid, and reused the completed batch on rerun. Backup restore and API cutover passed locally. A subsequent CI run rolled back both application images against the original synthetic database. A clean runbook deployment, refresh, and rollback on the selected host remain unverified. See the [deployment runbook](deployment.md) and [rollback rehearsal](https://github.com/oluwap3lumi/ibedc-geointelligence-ai/actions/runs/47982244287). |
| RBAC verified for each role; audit log shows a full trail of a sample session | Partially verified | Synthetic tests cover viewer, analyst, and admin development sessions, export ownership, expiry, denied tool dispatch, and administrator audit access. The audit test checks sanitized metadata, pagination, and a denied Copilot report call. Production identity, admin ingest and user-management authorization, and an end-to-end production audit trail remain unverified. See [test coverage](phase-5-test-coverage.md). |
| Performance budgets met or documented with remediation | Verified with documented exceptions | Local four-worker dashboard and register p95 met their draft targets. Map viewport p95 was 1,677 ms against 1,000 ms, and broad map p95 was 5,394 ms against 2,500 ms. The performance report documents profiling and payload remediation. Production browser transfer and current map-pan and register-filter p95 remain unverified. See [performance results](phase-5-performance.md). |
| Security checklist complete; repo scanned and free of private data | Partially verified | The tracked-path check passed. Applying the same path rules to 82 reachable commits found zero forbidden paths across 202 distinct paths. The scan checked filenames and paths. The tagged CI run passed dependency audits and production image scans for fixable high and critical findings. A content-level history audit and a separate license review remain unverified. Organizational sign-in, edge controls, audit retention, and recovery on secured infrastructure are open. See [security baseline](security.md). |
| All phase checklists re-run; release report written | Partially verified | This report records the release evidence. The tagged CI run passed backend and frontend lint, type checks and tests, the Next.js production build, and the synthetic browser suite. Earlier phase handoffs provide historical evidence. A fresh rerun of every manual exit check remains unverified. |

## Regression evidence by phase

- **Phase 0 and 1.** CI exercised privacy guardrails, the PostGIS migration and repeat ingest using
  synthetic fixtures. The data foundation handoff documents the original aggregate reconciliation,
  approved data rules, and unresolved field and boundary checks. [Phase 1 handoff](phase-1-handoff.md)
- **Phase 2.** The browser suite covered the dashboard, register, data-quality navigation, metering,
  filters and theme. The earlier validation records full-register measurements and manual checks.
  [Phase 2 validation](phase-2-validation.md)
- **Phase 3.** The tagged Linux run passed the DSS cluster, state filter, register link, and rectangle
  selection test on its first attempt. The preceding run needed a retry. Pointer diagnostics showed
  that browser events reached the canvas during the earlier failure. The cause of the missing ArcGIS
  event is still unconfirmed. [Phase 3 validation](phase-3-validation.md)
  · [Earlier Linux CI](https://github.com/oluwap3lumi/ibedc-geointelligence-ai/actions/runs/47492796989)
- **Phase 4.** Synthetic PostGIS integration exercised all six golden prompts through
  `FakeLLMClient`. Browser and API tests cover evidence, report outputs and access checks. Live
  provider behavior in the production environment remains unverified. [Phase 4 validation](phase-4-validation.md)

## Private hosting acceptance

1. Confirm the hosting environment and organizational identity provider. Configure production
   sign-in, secrets, the HTTPS edge, rate limits and audit retention.
2. Rehearse a clean deployment from the runbook. Verify identity and audit behavior for each role
   and rehearse ingest, restore, and earlier-image rollback with synthetic fixtures.
3. Run the release security and license checks and remeasure map performance on the target
   infrastructure before authorizing production access and the private workbook refresh.

The V1 geographic scope remains Oyo, Ogun and Kwara. The map uses valid DSS coordinates and
labels simulated feeder overlays. Loading coverage is too sparse for system-wide conclusions.
The ArcGIS Enterprise gateway opens the portal and carries no authenticated FeatureServer
integration.
