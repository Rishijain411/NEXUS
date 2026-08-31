# Decision 004 — Fixtures Before Live APIs

**Date**: 2026-08-31
**Status**: ACCEPTED
**Deciders**: Architecture agent (genesis)

## Context

NEXUS depends on multiple external data sources: IMD weather API, ISRO satellite data, FOIS rail freight data, CEA power generation reports, POSOCO grid data. These APIs have inconsistent availability, require institutional access credentials, and some have no public sandbox. Building Phase 1 against live APIs would block all development on API access, rate limits, and data freshness issues — before the core ML pipeline exists.

## Decision

**Phase 1 uses fixture/demo data exclusively.** Live API integration begins in Phase 2. All ingestion code must have a fixture mode that is the default when `DATA_MODE=fixture` (the default in `.env.example`).

## Fixture Protocol

1. Fixture data is stored in `data/fixtures/` — versioned, committed to the repository.
2. Fixture loaders return data that is schema-identical to live API data — same field names, types, units, and ranges.
3. Every API response and dashboard display in fixture mode must include `"data_mode": "fixture"` (INV-003).
4. Fixture data covers: 12 months of historical weather for 10 representative locations, coal stock data for 15 plants, 30 days of transport disruption events, 6 months of generation telemetry.

## Rationale

1. **Unblocked development**: Phase 1 can be built, tested, and demonstrated without any external API credentials or approvals.
2. **Failure tolerance (project requirement)**: The system must remain useful when APIs are unavailable. Fixture mode is the production fallback, not just a dev shortcut.
3. **Test isolation**: Automated tests never depend on external network calls. CI is fast and reliable.
4. **INV-003 compliance**: Fixture data is always labeled — no risk of accidentally serving synthetic data as real observations.
5. **Faster iteration**: No rate limits, no API downtime, no schema drift between runs.

## Consequences

- `DATA_MODE` environment variable controls fixture vs. live mode. Default is `fixture`.
- `make demo` always runs in fixture mode — it must work offline.
- Live API clients are built with the same interface as fixture loaders (duck-typed). Switching to live is a config change, not a code change.
- Fixture data must be realistic (correct units, reasonable ranges, India-specific geography) — not random noise.

## Alternatives Rejected

- **Build against live APIs from day one**: Rejected — blocked by credential access, rate limits, and API availability. FM-05 risk.
- **Mock all APIs with unittest.mock**: Rejected — mocks diverge from real API behavior silently. Fixture files with real-world-realistic data are more trustworthy.
- **Use a third-party API sandbox**: Rejected — no sandbox exists for IMD/FOIS/CEA. Would require significant custom infrastructure.
