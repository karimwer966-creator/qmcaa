# QSMC verification report

**Run date:** 2026-12-01
**Source under final host test:** `31d5ed2cf73efd89547241b77aab04d2e888e56a`
**Machine-readable result:** `docs/local_host_results.json`
**Result:** host PASS only; **not an MQL compile certificate or trading release**.

## Post-merge terminal-include follow-up

A user-supplied MetaEditor log for `Experts/QSMC/QSMC_SafetySelftest.mq5` reported
`file 'Tests\\Harness\\QSMC_SafetySelftest.mqh' not found` at line 4, column 10:
**1 error, 0 warnings**. The file existed, but the wrapper depended on a nonstandard
MQL5/Tests installation layout.

Both terminal harness implementations now live under `Include/QSMC/Tests`; all three
affected entry points use standard `<QSMC/Tests/...>` includes, and the two old
repository paths retain forwarding headers. A host regression checks these paths.
Current follow-up result: **19/19 host methods passed, 0 failed, 0 skipped; 96 MQL
files passed structural checks; 96 include nodes, 324 local edges, zero cycles**.
The corrected entry point has **not** been recompiled here, so MetaEditor success
remains NOT RUN/UNKNOWN pending a new terminal log.

## Original audit commands and results (source `31d5ed2`)

| Check | Command | Executed result |
|---|---|---|
| Original baseline suite | `python3 -B Tests/run_host_checks.py` at starting commit | **16/16 test methods passed**, 0 failed, 0 skipped; 94 MQL files passed structural checks. |
| Final complete host suite | `python3 -B Tests/run_host_checks.py --report docs/local_host_results.json` | **18/18 test methods passed**, 0 failed, 0 skipped in 3.063 s; exit 0. |
| Static source structure | invoked by the same runner | **94 MQL files passed** nonempty/include/guard/delimiter checks. |
| Include graph | local static resolver over relative, repository, and MQL `Include/` paths | **94 nodes, 322 resolved local include edges, 0 unresolved local edges, 0 cycles**. This is not runtime reachability. |
| Diff hygiene | `git diff --check` | Passed before repair commits; no whitespace errors. |

The final 18 methods comprise the original 16 plus `AnalysisMathTests` and `DataIntegrityTests`. The two new methods execute **11 independently selected C++ cases**, so there are 27 method/selected-case units when subcases are counted separately. The authoritative unittest count remains **18**, not 27.

## New red-to-green regression matrix

The starting commit was exported with `git archive` into an isolated temporary directory. Current tests/shims were copied there. For the old scanner only, the test call was adapted to its original signature and a read-only lookback accessor was added to the archived test copy; production algorithms were not changed in that archive.

Each selected case was then run against the archived source. Assertion aborts appear as unittest `ERROR` because the C++ subprocess exits with `SIGABRT`; these are genuine failed analytical/data assertions, not skipped tests. The same cases pass against repaired source.

| Selected C++ case | Starting source | Repaired source | What is proven |
|---|---:|---:|---|
| `atr` | ERROR / assertion failed | PASS | Requested-bar inclusion, exact period, chronological previous close. |
| `ema` | ERROR / assertion failed | PASS | Single oldest-window SMA seed and chronological recursion. |
| `fvg` | ERROR / assertion failed | PASS | Mirrored direction, geometry, unfilled current retest, formation ATR. |
| `value_area` | ERROR / assertion failed | PASS | Contiguous 70% value area beyond immediate POC neighbors. |
| `wrapping_session` | ERROR / assertion failed | PASS | Active post-midnight bars excluded from previous completed liquidity. |
| `zone_lookback` | ERROR / assertion failed | PASS | Scanner uses independent zone window through the real scan path. |
| `ict_chronology` | ERROR / assertion failed | PASS | Complete BUY and SELL ICT sequences are reachable with `swing_right=2`. |
| `zone_merge` | ERROR / assertion failed | PASS | Newer geometry and its own mitigation survive older overlap. |
| `snapshot_lifecycle` | ERROR / assertion failed | PASS | Empty/short/failed allocation cannot expose stale bars; full reset. |
| `validation_readiness` | ERROR / assertion failed | PASS | NaN/future data rejected; 50/51 HTF boundary; readiness reset. |
| `provider_market_data` | ERROR / assertion failed | PASS | Same-tick spread/capture, reinit invalidation, future tick and unsynchronized history rejection. |

Archived run summary: **2 unittest methods, 11 selected-case errors, 0 passes among those cases**. Final run of those methods: **2/2 methods and 11/11 selected cases passed**.

## Existing host coverage retained

| Area | Methods | Coverage summary |
|---|---:|---|
| Entry filters | 2 | Actual policy headers and entry-only integration shape. |
| Execution boundary | 5 | Release checks, blocked manager, build matrix, reconciliation guard, source structure. |
| Incident latch | 1 | Actual header with failure injection. |
| Persistence | 2 | Scope/codec and storage/recovery source boundaries. |
| Presets | 4 | Safe inputs/effective risk, parser, pure-terminal harness, explicit NOT_RUN matrix. |
| Risk math | 1 | Actual arithmetic header. |
| Risk recovery | 1 | Actual replay with mock history. |
| **Original subtotal** | **16** | All passed again after repairs. |
| Analytical math | 1 method / 8 cases | Actual analytical headers under host shims. |
| Data integrity | 1 method / 3 cases | Actual data headers, fake terminal API, allocation fault injection. |
| **Final total** | **18 methods / 11 new selected cases** | All executed and passed. |

## Harness fidelity and limitations

- `Tests/Harness/host_analysis_shims.hpp` supplies host-only scalar/time/string/array/math and fake terminal surfaces. It is not deployed with the EA.
- Tests copy analytical/data headers only to adapt C++-incompatible MQL dynamic-array declarations and MQL pointer-member syntax. Algorithms and expected values come from the production source; independent Python reimplementations are not used as product tests.
- The fake terminal tests prove control flow against controlled data. They do not prove MetaQuotes API semantics, thread timing, terminal history behavior, filesystem behavior, or MQL compiler acceptance.
- `-Werror` applies to host C++ warnings, with `-Wno-unused-parameter` for MQL interfaces whose unused contextual parameters are valid. This says nothing about MetaEditor warnings.
- No broker order, calendar request, terminal file operation, or live account function was executed.

## NOT RUN / UNKNOWN — mandatory release limitations

The following were **not executed** because MetaEditor, MT5, Wine, and a standalone MQL compiler are unavailable:

1. MetaEditor compilation of the main EA, scripts, test experts, and every include combination; MQL errors and warnings remain **UNKNOWN**.
2. The 42-check pure terminal safety suite, safety wrappers, enrollment script, and preset imports.
3. The 23 terminal scenarios in `Tests/StrategyTester/results_template.csv`; they remain **NOT_RUN**.
4. Calendar/CSV coverage semantics, Unicode/EOF behavior, file locks/flush/move, Global Variables, crashes/restarts, multi-terminal ownership, and broker history/lifecycle integration.
5. Strategy Tester backtests, real-tick stress, out-of-sample performance, forward-demo observation, or any broker execution.
6. Chart rendering, object cleanup under a real terminal, timer saturation, worst-case event duration, and long-run file growth.

Accordingly, no claim is made about compilation, runtime safety, broker readiness, strategy profitability, or production release. The next mandatory gate is isolated MT5 compilation and terminal testing with saved logs.
