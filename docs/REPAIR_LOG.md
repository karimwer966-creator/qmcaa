# QSMC repair log

## Provenance and constraints

- **Fixed Arena branch:** `arena/99b9f083-qmcaa`.
- **Requested name `audit/qsmc-full-system-repair` was not created** because this session is tracked on the Arena branch.
- **Starting commit:** `bb05fd59e57294421db8b1e9ff2912fd59746ef6`.
- **Starting worktree:** clean; no pre-existing user modifications were overwritten or discarded.
- **Repair commits:**
  1. `50860002114d40d4dd8024989b8493e916badef3` — `fix: repair analytical math and snapshot state`.
  2. `31d5ed2cf73efd89547241b77aab04d2e888e56a` — `fix: harden market data readiness and capture`.
  3. Documentation/current-status updates are committed separately after these hashes; the final commit is available from `git log -1`.
- **Push:** none. No pull request, merge, default-branch push, or broker operation was performed.

## Change policy

The repairs preserve the ANALYSIS-first safety posture and existing strategy concepts. No machine learning, indicator, execution route, risk setting, trade-frequency threshold, preset, or release permission was added or changed. `REAL` remains blocked and the normal App path still does not construct/submit order intents.

The ICT repair makes an existing intended sequence causally reachable; it does not widen the four-bar raid search, lower displacement, change swing confirmation, or relax FVG thresholds. The FVG/zone changes correct attribution and state consistency rather than optimize outcomes.

## Commit 1 — analytical math and snapshot state

`50860002114d40d4dd8024989b8493e916badef3`

| File | Repair |
|---|---|
| `Include/QSMC/Data/QSMC_MarketSnapshot.mqh` | Correct simple ATR window/previous close; conventional oldest-window EMA seed; index guards; checked bar attachment; authoritative counts; complete reset. |
| `Include/QSMC/Analysis/QSMC_FairValueGaps.mqh` | Correct bullish/bearish labels and use formation-time ATR for historical width/eligibility/score. |
| `Include/QSMC/SVP/QSMC_SvpCore.mqh` | Expand a contiguous value area from maintained boundaries until target/exhaustion. |
| `Include/QSMC/Analysis/QSMC_Sessions.mqh` | Classify current and previous wrapping-session ranges without treating active bars as completed liquidity. |
| `Include/QSMC/Analysis/QSMC_Scanners.mqh` | Accept an independent zone lookback and expose it read-only for diagnostics/regression verification. |
| `Include/QSMC/App/QSMC_Orchestrator.mqh` | Forward configured `zone_lookback` to the scanner. |
| `Include/QSMC/Analysis/QSMC_ICTSetup.mqh` | Allow a pre-raid opposing pivot only when confirmed at/before MSS; preserve subsequent FVG chronology. |
| `Include/QSMC/Analysis/QSMC_Zones.mqh` | Keep the newest complete overlapping-zone record instead of mixing older geometry with newer state. |
| `Tests/Harness/host_analysis_shims.hpp` | Add host-only MQL compatibility/fake terminal shims and allocation failure injection; not deployment code. |
| `Tests/test_analysis_math.py` | Add eight concrete C++ cases for ATR, EMA, FVG, SVP, wrapping sessions, zone lookback, mirrored ICT, and zone merge. |

## Commit 2 — market-data readiness and capture

`31d5ed2cf73efd89547241b77aab04d2e888e56a`

| File | Repair |
|---|---|
| `Include/QSMC/Data/QSMC_DataProvider.mqh` | Require synchronized history and finite, positive, ordered, timestamped ticks. |
| `Include/QSMC/Data/QSMC_DataReadiness.mqh` | Reset all state on reinitialization and require 51 HTF bars for closed-bar EMA50. |
| `Include/QSMC/Data/QSMC_DataValidator.mqh` | Reject non-finite bars/quotes/point, missing capture clock, and future stale timestamps. |
| `Include/QSMC/Data/QSMC_MarketData.mqh` | Invalidate state on reinitialization; validate tick time/point; derive spread and capture time from one tick. |
| `Tests/test_data_integrity.py` | Add three host groups covering allocation/reset, numeric/readiness checks, and fake provider/market-data capture. |

## Documentation/current-status group

The documentation group adds:

- `docs/ARCHITECTURE_AUDIT.md`
- `docs/REPOSITORY_TREE.md`
- `docs/BUG_REPORT.md`
- `docs/REPAIR_LOG.md`
- `docs/TEST_REPORT.md`
- `docs/TECHNICAL_DEBT.md`
- `docs/local_host_results.json` (actual host-runner evidence at source commit `31d5ed2`)

It updates `README.md`, `Docs/ARCHITECTURE.md`, and `Docs/KNOWN_LIMITATIONS.md` so current operational documents no longer claim that analytical defects were untouched or that only 16 tests exist. Historical checkpoint/audit files remain unchanged as historical records.

## Verification sequence

1. At the clean starting commit, ran the existing suite: 16/16 methods passed, 0 skipped; 94-source structure check passed.
2. Built host shims and concrete expected-geometry/math fixtures. Initial C++ adapter compilation errors were treated as harness errors, not product test results.
3. Ran all 11 new selected cases against an archived starting-source tree: every case failed its intended assertion.
4. Applied targeted repairs without changing risk/execution policy.
5. Ran both new groups and the complete suite repeatedly during development. Final source run: 18/18 methods passed, 0 failed, 0 skipped; 11/11 new selected cases passed; 94-source structure check passed.
6. Confirmed no new App order-submission calls and no diff whitespace errors.
7. Committed repairs locally in two logical groups. No unexecuted terminal test is reported as passing.

## Deliberately rejected/excluded changes

- An experimental new-bar gate inside `MarketData.Refresh` was removed before commit because it would prevent same-candle retries after a failed scan, contrary to the orchestrator's explicit retry contract.
- No files were deleted merely because the static include graph did not reference them. Entry points, public facades, and notes can be externally consumed.
- No blanket rewrite of dormant execution/recovery, generic liquidity semantics, or historical zone modeling was attempted without a clearer strategy/platform contract.
- Historical documents and preset thresholds were not rewritten to imply a release or increased trading activity.

## Post-merge terminal include repair

A user-supplied MetaEditor error showed that the safety tester wrapper could not
resolve `Tests\\Harness\\QSMC_SafetySelftest.mqh`. The implementations of both MQL
harnesses were moved to `Include/QSMC/Tests`, the safety expert and two self-test
scripts now use `<QSMC/Tests/...>`, and legacy repository headers forward to the
canonical files. Deployment instructions no longer require a nonstandard MQL5/Tests
folder. A host regression covers all three entry points and both forwarding headers;
19 host methods and 96-source structural checks pass. Corrected MetaEditor compilation
has not been run in this workspace and remains unverified.
