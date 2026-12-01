# QSMC defect report

**Audit date:** 2026-12-01
**Starting source:** `bb05fd59e57294421db8b1e9ff2912fd59746ef6`
**Repaired source:** `31d5ed2cf73efd89547241b77aab04d2e888e56a`
**Scope:** current source, not a certification of the historical 38-finding report or of MetaTrader behavior.

## Severity and evidence convention

- **Verified defect:** a current-source contradiction or a concrete regression that fails on the archived starting source.
- **Host-verified repair:** the same executable case passes after the change. C++ shims adapt MQL array/pointer syntax and fake terminal data; they are not an MQL compiler.
- **Residual risk:** a limitation that remains because target-terminal evidence or a strategy/runtime design decision is still required. Residual risks are in `TECHNICAL_DEBT.md`, not silently counted as fixed.

No defect was inferred solely from an old line reference. The original audit was used as a set of leads and each repaired item was checked against the starting source.

## Verified defects repaired

| ID / historical lead | Severity | Verified starting-source defect and effect | Targeted repair | Executable regression |
|---|---|---|---|---|
| QSMC-020 | High | `Atr` excluded the requested bar, produced a short window, and used newer `Close(i-1)` as the previous chronological close. Gaps and volatility-dependent geometry were misstated. | Include exactly `period` true ranges beginning at `startIndex`; use `Close(i+1)`; validate indices and warm-up. The contract remains simple ATR, not Wilder `iATR`. | `test_analysis_math.py`, `atr`: gapped bars require `(10.0+2.5)/2`. Red before, green after. |
| QSMC-026 | Medium | `Ema` seeded from the requested window and recursively reused overlapping observations, double-counting the seed. | Seed once from the oldest available `period` closes, recurse chronologically toward the requested index, and reject negative indices. | `ema`: five newest-first closes must produce exactly `11.0`. Red before, green after. |
| QSMC-019 | High | Bullish and bearish FVG labels were inverted relative to older/newer three-bar geometry. | Assign upward displacement (`olderHigh < newerLow`) to bullish and its mirror to bearish. | `fvg`: mirrored geometry, boundaries, retest, and direction. Red before, green after. |
| QSMC-022, FVG portion | High | Historical FVG width/eligibility/score used current decision ATR, so later volatility changed historical evidence. | Compute ATR at each gap's formation shift; retain current ATR only as scanner context. | `fvg`: `sizeAtr == width / formationAtr`. Covered by the mirrored red/green case. Full prefix-replay causality remains open. |
| QSMC-023 | High | SVP expansion restarted at POC neighbors and stopped after immediate neighbors were consumed. A uniform edge-POC profile reported ready at 20% instead of 70%. | Maintain current contiguous lower/upper boundaries, compare available neighbors, and expand until target or exhaustion. Deterministic ties prefer the upper bin. | `value_area`: contiguous coverage >=70% and <90%, with VAL at the profile edge. Red before, green after. |
| QSMC-027 | Medium | Post-midnight bars in a wrapping session were assigned to the start day and then misclassified as previous/completed liquidity. | Derive current/previous keys per session, exclude all active-session bars, and retain the actual prior completed wrapping range. | `wrapping_session`: 22:00–04:00 evaluated at 01:00; active 108/92 excluded and previous 120/80 retained. Red before, green after. |
| QSMC-028, zone-lookback portion | Medium | `zone_lookback` was configured and validated but the scanner passed `structure_lookback` to zone construction. | Add an explicit `zoneLookback` scanner parameter and pass `m_cfg.zone_lookback` from the orchestrator. No zone threshold changed. | `zone_lookback`: real multi-timeframe scan with structure 120 and zone 60 must retain 60. Red before, green after. |
| QSMC-021 | High | With shipping `swing_right=2`, the restrictions on sweep, pivot confirmation, MSS, and later FVG retest made the primary ICT chain unreachable. | Permit a causal opposing pivot formed before the raid while retaining pivot confirmation at/before MSS and post-MSS FVG ordering. No time window or displacement threshold was loosened. | `ict_chronology`: complete mirrored BUY/SELL raid→MSS→FVG→retest fixtures. Red before, green after. |
| QSMC-034 | Medium | Older overlapping zones replaced newer geometry but retained the newer record's mitigation and mixed interaction state. | Keep the newest complete zone record and stable ID; do not combine geometry, mitigation, bias, and touches from different records. | `zone_merge`: newer unmitigated 106.00 supply must survive an older mitigated 105.95 overlap. Red before, green after. |
| QSMC-030, allocation portion | High | `AttachBars` ignored input length and allocation failure. Its `m_count` cleanup disagreed with array-size-based reads, permitting stale bars after failure. | Validate source length and `ArrayResize` result; make maintained counts authoritative for `BarCount`, `Bar`, and `IsUsable`. | `snapshot_lifecycle`: short input and injected allocation failure leave zero readable bars. The lifecycle case is red before and green after. |
| QSMC-030 / QSMC-018, snapshot reset | Medium | Empty attachment retained the previous last-bar timestamp; `Reset` left symbol, timeframe, point, and contract residue. | Clear last-bar time on empty attach and reset all snapshot metadata. | `snapshot_lifecycle`: empty attach, reset metadata, slot counts, times, and timeframes. Red before, green after. |
| QSMC-030, numeric/time validation | High | NaN OHLC could pass comparison-based checks; future timestamps were explicitly considered not stale; quote finiteness/capture time were not checked. | Reject non-finite OHLC/quotes/point, missing capture clock, and future bars in staleness checks. | `validation_readiness`: NaN bar and future timestamp. Red before, green after. |
| QSMC-030, warm-up/synchronization | High | Fifty HTF bars passed readiness although closed-bar EMA50 at index 1 needs 51; copied rates were accepted without `SERIES_SYNCHRONIZED`. | Require 51 HTF bars and synchronized copied history. Preserve retry-on-failure behavior. | `validation_readiness` and `provider_market_data`: 50 bars rejected/51 accepted; unsynchronized fake history rejected. Red group before, green after. |
| QSMC-018, reinitialization | Medium | Market-data reinitialization retained a previously usable snapshot and counters; readiness reinitialization retained previous diagnostics. | Invalidate snapshot/refresh/bar markers and reset readiness reason/check/lag state. | `snapshot_lifecycle`, `validation_readiness`, and `provider_market_data`. Covered by red/green groups. |
| QSMC-031 / QSMC-030, tick coherence | High | Zero/future tick timestamps could pass, and spread was recomputed from separate symbol reads rather than the captured tick. | Require finite positive ordered tick quotes and a nonfuture timestamp; capture the tick time and derive spread from that same tick and validated point. | `provider_market_data`: tick spread 25 differs from a later stream spread 75; future tick rejected. Red before, green after. |

## Defects not claimed fixed

The following are **not** silently closed:

- Full historical causality/prefix replay for zones, displacement availability, liquidity references, and sessions (the remainder of QSMC-022).
- Generic liquidity-map side/type identity and true latest-sweep metadata (QSMC-035); this map is descriptive and is not the final session-liquidity funnel.
- Dormant public analytical/execution-envelope domain and stable-UID contracts (QSMC-036).
- Cross-timeframe decision-cutoff completeness, configured lookback-aware readiness, quote-receipt monotonic freshness, event-duration limits, file retention, stale-decision presentation, and all terminal/runtime concerns.

These items need explicit contracts or target-platform evidence. See `TECHNICAL_DEBT.md`; none is represented as repaired by the 18 passing host test methods.

## Execution-safety conclusion

No broker order was submitted and no broker API was executed. No change enabled `REAL`, altered risk limits, weakened a release interlock, or added an order-submission route. Existing execution-boundary, incident-latch, persistence, preset, risk-math, and risk-recovery host tests still pass. Dormant execution/recovery functionality remains unreleased and unverified in MT5.
