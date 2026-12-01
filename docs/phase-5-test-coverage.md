# Phase 5 test coverage

## Browser flows

Chromium covers these routes with synthetic API responses in `apps/web/e2e/home.spec.ts`.

| Route | Verified flow |
| --- | --- |
| `/` | Dashboard load, operational filter cascade, command palette navigation and theme persistence. |
| `/assets` | Filtered navigation, sorting, record drawer and focus restoration. |
| `/map` | Coordinate coverage, layer controls, cluster interaction, state filtering, record link and Copilot highlights. |
| `/data-quality` | Issue navigation into the supporting register record. |
| `/metering` | Navigation and rendering of feeder-pillar metering metrics. |
| `/reports` | Filtered report request, combined PDF selection and Excel download. |
| `/copilot` | Conversation across routes, evidence, charts, map action, regenerate, CSV and reset. |
| `/admin/audit` | Event filtering and navigation to older results. |

The PostGIS integration test runs all six golden prompts with `FakeLLMClient` and reconciles
results with independent register, spatial, issue and KPI queries. The report API tests
generate and reopen synthetic exports and verify session ownership, signature tampering,
expiry at the cutoff and conversation reset.

## Access-control verification

The current API tests verify production gating for Copilot chat and report generation, request
origin checks for Copilot chat, and private export ownership. The API tests exercise the
development viewer, analyst and admin sessions against the register, issue and export
permissions below. They also verify session expiry, tampering, denied Copilot report
dispatch, and cross-account export isolation. Production identity and admin operations
still need integration tests once those interfaces are available. A synthetic PostGIS test
verifies the administrator audit trail, denial for other roles, pagination, sanitized metadata
and logging of a denied Copilot report tool call.

| Operation | Anonymous | Viewer | Analyst | Admin |
| --- | --- | --- | --- | --- |
| Dashboard, GIS, register reads and read-only Copilot | Deny | Allow | Allow | Allow |
| Data-quality issue detail | Deny | Deny | Allow | Allow |
| Register CSV, reports and Copilot report generation | Deny | Deny | Allow | Allow |
| Ingest, user management and audit log | Deny | Deny | Deny | Allow |

Test anonymous and invalid or expired credentials separately. Cover direct API calls and
Copilot report tool dispatch as well as standalone generation. A valid export also needs
the owning session. Admin and ingest cases depend on the corresponding supported interfaces.
