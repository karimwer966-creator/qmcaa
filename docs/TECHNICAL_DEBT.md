# QSMC technical debt and residual risk

**Status source:** `31d5ed2cf73efd89547241b77aab04d2e888e56a`
**Rule:** host PASS does not close terminal, runtime, strategy-performance, or broker-safety debt.

## P0 — mandatory verification before any deployment claim

### Target build and runtime evidence is absent

MetaEditor, MT5, Wine, and a standalone MQL compiler were unavailable. Compile every EA/script/test entry with zero errors/warnings and save the complete environment/logs. Run the 42-check terminal suite and the 23 terminal matrix cases, then isolated real-tick Strategy Tester and recovery scenarios. Current host shims are useful regressions but cannot validate MQL syntax/API behavior.

**Release state:** NOT APPROVED FOR BROKER TRADING. Even ANALYSIS deployment remains target-unverified.

### Profitability and realistic strategy behavior are unmeasured

No backtest, OOS result, cost model validation, forward-demo period, or benchmark was produced. Corrected math does not imply a profitable or superior strategy. Candidate scores are heuristic, tick volume is not aggressor-side order flow, SVP is approximate, and Elliott labels are guides.

## P1 — safety/runtime design debt

### Dormant execution is not a complete production execution system

The main App intentionally has no normal intent route. There is no certified transaction-driven pending resolver, all-time intent archive, automatic residual/partial handling, protective close/modify system, or atomic final check/send/reconcile operation. Hedging policy is source-only; netting/exchange is unsupported. `REAL` must remain blocked pending separately scoped implementation and validation.

Risk estimates cannot bound gaps, commissions, slippage outside checked bounds, or execution races. DEMO is in-memory simulation, not broker-demo evidence.

### Persistence/recovery durability remains platform-dependent

Schema-2 alternating checksummed snapshots and claims are conservative, not cryptographic authentication, filesystem `fsync`, or a cross-file/GV transaction. Deletion/rollback can be ambiguous. General legacy migration, poisoned-state repair, review release, automatic day rollover, history compaction/anchors, and pending clearance remain unsupported.

Replay is bounded to 100,000 deals/256 lifecycles and cannot prove omitted history or atomic broker snapshots. Run two-terminal, crash, power-loss, lock-contention, corrupt-state, and enrollment/recovery tests before considering operational use.

### Quote freshness is only partially addressed

Ticks now have finite/ordered prices, valid nonfuture timestamps, and coherent spread. A monotonic receipt-age policy for “connected but no ticks,” market-closed/reopen behavior, and server-time estimate changes still needs terminal validation. Do not interpret `TimeCurrent` alone as proof of fresh quotes.

### Historical causality is not fully certified

FVG formation ATR and active wrapping-session ownership are repaired. Zones still use current-decision ATR for rebuilt origin/displacement geometry, and displacement availability is not a separately stored event. Generic liquidity levels lack a complete formation-availability timeline. Session weekend/trading-day and DST/window changes need reviewed behavior.

Build chronological prefix-replay tests: finalized historical events must not change when only later bars are appended. Define zone confirmation/availability, prior-range completion, and liquidity identity before further model changes; do not loosen rules merely to create candidates.

## P2 — correctness envelopes and lifecycle hardening

### Data readiness and snapshot coherence remain incomplete

The 51-bar HTF minimum fixes the current EMA50 closed-bar contradiction, but readiness does not derive all requirements from configured structure/zone/SVP lookbacks. A single explicit cross-timeframe decision cutoff and future/capture alignment are not complete. `HasGap` is not a general corrupt-history verdict; weekends and session gaps must remain valid.

Add partial-history/download, closure/reopen, clock-skew, maximum-bars, and cross-timeframe boundary terminal fixtures. Preserve retry after failed scans; do not add a gate that prevents same-candle recovery.

### Generic liquidity metadata (QSMC-035)

Price-near merging can mix upper/lower reference types; range extrema and sweep searches are not a complete prior-level timeline; `RecentSweep` lacks true latest-event timestamps. The final funnel uses separate session-sweep flags, so direct entry impact is limited, but descriptive output can still mislead. Keep this limitation visible until side/type identity, formation time, raid time/index, and latest-event selection are specified and tested.

### Public analytical/execution envelopes (QSMC-036)

Dormant geometry/registry APIs still need exhaustive enum/domain/finite-value validation, clear fatal-veto versus informational-rejection semantics, normalized geometry, and stable owner+symbol+timeframe+bar+setup identity. No current App order-intent caller should be inferred from these foundations. Strengthen them with direct unit tests before enabling an execution path.

### Stale decisions and recovery observability

A later invalid snapshot/health transition can leave earlier scanner/presentation evidence looking current. SAFE_MODE retains deliberate manual recovery, but retained reason, decision age/invalidity, and restart/recovery instructions need terminal UX review. Do not auto-clear emergency latches or auto-resume to simplify the display.

### Analytical regression breadth

New tests prove specific concrete defects, not every shape. Add central/asymmetric/zero-volume SVP profiles, targets near 0/100, multiple ATR/EMA indices and warm-up boundaries, Friday→Monday and DST session cases, negative ICT temporal-order cases, reversed zone input order, and prefix replay. Re-run original MQL selftests after target compilation; some historical fixtures may encode the old inverted FVG behavior and must be reviewed rather than force-passed.

## P2 — performance, storage, and API operations

- History retry sleeps, three-timeframe copying, full scans, rendering, and file I/O lack a measured worst-case event-time budget at 5,000 bars/80 bins/64 structure points.
- Persistent scan failure can repeat bounded but expensive work and logging. Add measured backoff without delaying risk monitoring or successful-scan retry semantics.
- Opportunity/log/state files lack a complete retention/rotation policy. Some seek/write outcomes and concurrent append ownership need stronger runtime verification.
- Three opportunity rows can reopen/flush/close per successful candle. Optimize only after measuring and preserving audit durability.
- Calendar/file/history calls are synchronous. Entry vetoes must never delay independent protection.
- Calendar omissions/rescheduling/localized keywords/unscheduled news and CSV provider-completeness claims cannot be disproved by a successful API call.

## P3 — maintainability and deployment debt

- `CQSMCOrchestrator` and `CQSMCScanners` are coordination-heavy. Refactor only with regression parity and a concrete cohesion/performance reason.
- `Docs/` versus `docs/` remains a case-insensitive checkout/deployment hazard. Historical reports retain old line references and phase-specific claims; use this audit and current operational docs for current state.
- Include-unreferenced public headers/notes were retained pending proof of external consumers. Do not delete based only on the static graph.
- Gold point-based configuration and server-session windows require broker-specific review. No universal price-unit, DST, or suffix assumption is valid.
- Chart object failures, multiline clipping, DPI/layout, and cleanup of only instance-owned objects require terminal verification.

## Recommended next sequence

1. Compile all target entries in MetaEditor; fix only verified compiler issues and save zero-warning logs.
2. Run pure terminal safety tests and all new analytical scenarios in MQL/Strategy Tester; review any fixture that encoded old behavior.
3. Add chronological prefix replay and negative temporal fixtures before expanding strategy behavior.
4. Execute persistence/restart/news/calendar/clock/render/performance fault matrices in isolated terminals.
5. Produce realistic-cost backtests/OOS and a separately reviewed forward-demo protocol; make no profitability claim from host tests.
6. Scope production execution/recovery separately. Keep ANALYSIS default and REAL interlocks closed until explicit authorization and complete evidence exist.
