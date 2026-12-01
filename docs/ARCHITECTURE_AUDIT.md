# QSMC architecture and engineering audit

**Date:** 2026-12-01
**Baseline:** `bb05fd59e57294421db8b1e9ff2912fd59746ef6`
**Repaired source:** `31d5ed2cf73efd89547241b77aab04d2e888e56a`
**Branch:** `arena/99b9f083-qmcaa`

## Executive assessment

QSMC is a layered, include-based MQL5 Expert Advisor with a deliberately closed broker-execution boundary. Its strongest architectural feature is separation between analytical composition and dormant execution/risk foundations. Its weakest starting feature was correctness of the analytical math and temporal attribution feeding the decision/audit layers.

**Current health: AMBER for source-level ANALYSIS development; RED / NOT READY for broker trading or deployment without target-terminal validation.** The repaired source passes all 18 available host test methods and a 94-file structural check. MetaEditor compilation, MT5 runtime behavior, Strategy Tester, profitability, and broker recovery remain unverified.

This audit does not certify every historical finding closed. It records 15 targeted defect groups repaired with 11 new red-to-green host cases and leaves explicit technical debt where semantics or terminal evidence are still required.

## Repository and dependency discovery

- Starting inventory: 133 tracked files, approximately 16 K lines across source, tests, presets, and two documentation trees.
- MQL inventory: 94 `.mq5`/`.mqh` files under `Experts`, `Include`, `Scripts`, and `Tests`.
- Static include graph: **94 nodes, 322 resolved local include edges, zero unresolved local edges, zero cycles**.
- Entry/include-unreferenced nodes: main/test entry points plus `Include/QSMC/Analysis/QSMC_ZonesPublic.mqh`, `Include/QSMC/Decision/QSMC_ArbiterNotes.mqh`, and the public aggregator. They were retained: include-unreferenced does not mean externally unused.
- `Docs/` and `docs/` are distinct case-sensitive trees. The former is operational/current documentation; the latter contains historical inventory, audit, and checkpoints plus this audit. No rename was attempted.
- No external source dependencies were added. Host tests use Python's standard library and C++17.

## Original architecture

| Layer | Responsibility and principal files |
|---|---|
| Entry | `Experts/QSMC/QSMC.mq5` binds inputs and terminal events; default is `QSMC_MODE_ANALYSIS`. Separate script/test entries exercise enrollment and safety. |
| Public aggregation | `Include/QSMC/QSMC.mqh` exposes the library composition; it is not an alternate order authority. |
| Core | Configuration/presets, constants/types, instance identity/ownership, input fingerprint, root/state machine, and literal-false release interlock. |
| App | Bootstrap, lifecycle, event dispatcher, and `CQSMCOrchestrator`, the composition root for data, analysis, decision, safety, audit, rendering, and risk monitoring. |
| Data | Terminal provider, three-timeframe snapshot, validation/readiness, and timeframe rules. Series are newest-first; closed-only consumers start at index 1. |
| Analysis | Swings/bias, zones/scoring, sessions/FVG/ICT, liquidity/reaction, BOS/CHoCH-OB proxies, tick-volume pressure, and Elliott guides. `CQSMCScanners` produces one scan context. |
| SVP | Approximate tick-volume-at-price profile, POC/value area, decision/liquidity/chart facades. This is not exchange order-flow data. |
| Decision | Snapshot gates, candidate funnel/accounting, signal registry, deterministic arbiter, unified decision, and dormant geometry/execution rules. |
| Safety | Diagnostics, health/incident latch, entry-only time/session/Friday/rollover rules, USD news policy/provider, and controller composition. |
| Execution | Risk math/manager/replay, preflight, checked order boundary, simulated and dormant real adapters, journal, reconciliation, recovery, position/mode/alerts. |
| Infrastructure | Server clock, logging, opportunity CSV audit, schema-2 codec/state store, and counters. |
| Presentation | Dashboard and chart layers render copied state only. |

## Reconstructed event and data flow

```text
OnInit
  -> defaults/preset/input validation
  -> owner scope + bootstrap/store/recovery checks
  -> provider/data/scanners/safety/execution/renderer initialization
  -> timer and READY/SAFE_MODE/RUNNING state policy

OnTick / OnTimer (analysis)
  -> EventDispatcher -> Orchestrator.RefreshAndEvaluate
  -> DataProvider.CopyRates / SymbolInfoTick
  -> MarketData builds all-or-nothing MarketSnapshot
  -> DataValidator + DataReadiness
  -> snapshot gate and closed-bar deduplication/retry
  -> SVP profile -> shared scanners
       structure/EMA bias -> sessions/FVG/ICT
       zones/liquidity/OB + tick-volume/Elliott proxies
  -> opportunity funnel -> signal registry -> deterministic arbiter
  -> analytical decision + opportunity audit + stats + rendering

Operational DEMO/REAL-capability timer path
  -> independent risk monitoring/reconciliation
  -> entry-only news/time vetoes do not disable monitoring

OnTradeTransaction
  -> diagnostics/journal observation only; no automatic pending clearance

OnDeinit
  -> stop events/timer -> persist/report failures -> release claims
  -> cleanup rendering/provider resources -> root shutdown
```

There is no normal App intent-construction/submission route. `ANALYSIS` and `OFF` are read-only. `DEMO` resolves to an in-memory simulated adapter; `REAL` resolves to `REAL_BLOCKED`. Both real-trading compile defines ship disabled and `CQSMCExecutionGates::ReleaseApproved()` is independently false.

## Architectural findings

### Strengths retained

1. **Closed execution by composition and policy.** Analysis cannot accidentally submit through the normal orchestrator; multiple independent gates protect dormant code.
2. **Single snapshot path.** Analytical modules consume copied plain data rather than independently querying terminal history.
3. **Fail-closed persistence posture.** Typed/scoped/checksummed schema-2 snapshots, writer claims, reviewed baselines, pending UIDs, and incident latches prefer blocking over inventing state.
4. **Deterministic candidate accounting.** Funnel and arbiter preserve reasons rather than hiding rejected candidates.
5. **Independent protection scheduling.** Entry filters are prospective-entry controls, not permission to suspend risk monitoring.
6. **Bounded analytical containers.** Fixed-capacity structure/profile/zone arrays constrain ordinary model memory, though file growth and event duration still need measurement.

### Problems corrected in this pass

- Shared ATR/EMA primitives violated their series-order contracts, contaminating multiple downstream models.
- FVG direction and historical ATR attribution were wrong; SVP readiness did not imply target value-area coverage.
- Session range ownership, ICT chronology, zone-window wiring, and overlapping-zone state were internally inconsistent.
- Snapshot allocation/count/reset behavior could preserve stale or inconsistent data; readiness/warm-up and tick/history validation were incomplete.

### Remaining structural weaknesses

- `CQSMCOrchestrator` and `CQSMCScanners` remain large coordination units. Further decomposition should occur only with measured benefit; this audit did not add layers.
- Readiness still has generic thresholds rather than a complete declaration of every configured lookback and cross-timeframe cutoff requirement.
- Rebuilt historical zones/liquidity do not yet provide a full formation-availability/prefix-replay contract. FVG ATR causality and active-session ownership were repaired, not the entire historical model.
- Public facades and notes are externally plausible consumers, so static reachability cannot justify deletion.
- The current and historical documentation trees can diverge; operational status now links this audit while old reports intentionally remain historical.

## MQL5 API and resource-safety review

- `CopyRates` is isolated in the provider with bounded retry/`Sleep`; synchronization is now checked. Actual terminal download/partial-history semantics remain unexecuted.
- Snapshot dynamic-array attachment now validates source length/allocation and uses authoritative counts. Market-data refresh invalidates stale state on failure and reinitialization.
- OHLC/quote finiteness, tick ordering/timestamp, capture clock, and closed-bar HTF warm-up received targeted guards. Full multi-timeframe decision-cutoff alignment and market-closure semantics remain open.
- Terminal file/GV/lock code was reviewed statically. Checksums and alternating files are not cryptographic authentication, filesystem `fsync`, or cross-store transactions.
- Rendering is scoped to instance-owned names, but actual object failure behavior and DPI/layout remain terminal tests.
- History retries, full snapshot copies, scan work, chart operations, and per-row file I/O can occupy the EA thread. No worst-case duration budget has been measured.

## Risk, execution, and recovery review

The risk foundations use equity-based loss-side sizing, tick/profit calculation fallbacks, volume flooring, spread/stops/margin/preflight checks, explicit magic ownership, and bounded history replay. Existing host arithmetic/replay tests still pass. These are not guarantees of maximum realized loss through gaps, fees, slippage, or races.

The following intentional restrictions were preserved:

- no live enablement or acknowledgement bypass;
- no automatic pending clearance, retry, protective close/modify, migration, day rollover, or incident reset;
- no netting/exchange support claim;
- no removal of enrollment or recovery uncertainty blocks.

Dormant broker functionality remains incomplete as a production execution system. Passing source-boundary tests cannot certify broker behavior.

## Diagnostics, lifecycle, and performance

Initialization and refresh paths generally fail closed and preserve retry after failed scans. The audit explicitly rejected a new-bar gate that would have broken that retry contract. Shutdown and persistent incident paths are layered conservatively, but real crash/restart timing is untested.

Residual observability concerns include stale decision/analysis evidence after later invalidation, retained SAFE_MODE reason clarity, repeated failing-scan/log backoff, and file-retention/event-duration budgets. None was “fixed” by suppressing diagnostics.

## Release conclusion

The source is materially safer and analytically more coherent than the baseline, with reproducible host evidence. It is **ready for isolated MetaEditor/MT5 validation**, not ready for broker trading. A release decision requires zero-warning target compilation, terminal self-tests and recovery scenarios, Strategy Tester evidence, operational review, and separately authorized execution work.
