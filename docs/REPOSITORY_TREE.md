# QSMC repository tree

**Inventory baseline:** 133 tracked files at `bb05fd59e57294421db8b1e9ff2912fd59746ef6`.
**After repair/documentation:** the same repository content plus three host-test files, six audit reports, and one current host-result JSON.
**VCS metadata:** `.git/` is intentionally excluded. No file was deleted or renamed.

## Top-level map

| Path | Purpose |
|---|---|
| `Experts/QSMC/` | Main ANALYSIS-first EA and terminal safety-test expert. |
| `Include/QSMC/` | MQL implementation split into Core, Data, Analysis, SVP, Decision, Safety, Execution, Infrastructure, App, and Presentation. |
| `Scripts/` | Enrollment and standalone terminal test scripts. |
| `Tests/` | Python/C++ host checks, MQL harnesses, synthetic news fixture, OOS descriptive tool, and NOT_RUN terminal matrix. |
| `Presets/` | Conservative/balanced ANALYSIS-only gold configurations and usage notes. |
| `Docs/` | Current operational architecture, configuration, deployment, safety, testing, and migration documents. |
| `docs/` | Historical inventory/audit/checkpoints plus this current engineering audit and evidence. |
| `README.md` | Current safety posture and entry documentation. |

## Source tree — 96 MQL files

```text
Experts/QSMC/
├── QSMC.mq5
└── QSMC_SafetySelftest.mq5
Include/QSMC/
├── QSMC.mqh
├── Analysis/
│   ├── QSMC_Bias.mqh
│   ├── QSMC_BreakOrderBlock.mqh
│   ├── QSMC_CandlePatterns.mqh
│   ├── QSMC_EarlyBreakDetector.mqh
│   ├── QSMC_ElliottGuide.mqh
│   ├── QSMC_FairValueGaps.mqh
│   ├── QSMC_ICTSetup.mqh
│   ├── QSMC_Liquidity.mqh
│   ├── QSMC_LiquidityValue.mqh
│   ├── QSMC_OrderFlowProxy.mqh
│   ├── QSMC_Reaction.mqh
│   ├── QSMC_Scanners.mqh
│   ├── QSMC_Sessions.mqh
│   ├── QSMC_Structure.mqh
│   ├── QSMC_StructurePoints.mqh
│   ├── QSMC_SupplyDemand.mqh
│   ├── QSMC_ZoneScorer.mqh
│   ├── QSMC_Zones.mqh
│   └── QSMC_ZonesPublic.mqh
├── App/
│   ├── QSMC_Bootstrap.mqh
│   ├── QSMC_EventDispatcher.mqh
│   ├── QSMC_Lifecycle.mqh
│   └── QSMC_Orchestrator.mqh
├── Core/
│   ├── QSMC_Config.mqh
│   ├── QSMC_Constants.mqh
│   ├── QSMC_ExecutionGates.mqh
│   ├── QSMC_InputFingerprint.mqh
│   ├── QSMC_InstanceIdentity.mqh
│   ├── QSMC_OwnerScope.mqh
│   ├── QSMC_Preset.mqh
│   ├── QSMC_Root.mqh
│   ├── QSMC_StateMachine.mqh
│   ├── QSMC_Types.mqh
│   └── QSMC_Version.mqh
├── Data/
│   ├── QSMC_DataProvider.mqh
│   ├── QSMC_DataReadiness.mqh
│   ├── QSMC_DataValidator.mqh
│   ├── QSMC_MarketData.mqh
│   ├── QSMC_MarketSnapshot.mqh
│   └── QSMC_TimeframeManager.mqh
├── Decision/
│   ├── QSMC_Arbiter.mqh
│   ├── QSMC_ArbiterNotes.mqh
│   ├── QSMC_ExecutionRules.mqh
│   ├── QSMC_Gates.mqh
│   ├── QSMC_OpportunityFunnel.mqh
│   ├── QSMC_SignalRegistry.mqh
│   └── QSMC_UnifiedDecision.mqh
├── Execution/
│   ├── QSMC_AlertManager.mqh
│   ├── QSMC_BrokerRules.mqh
│   ├── QSMC_DemoAdapter.mqh
│   ├── QSMC_ExecutionAdapter.mqh
│   ├── QSMC_ExecutionJournal.mqh
│   ├── QSMC_ExecutionManager.mqh
│   ├── QSMC_ExecutionMode.mqh
│   ├── QSMC_ExecutionPreflight.mqh
│   ├── QSMC_OrderManager.mqh
│   ├── QSMC_PositionManager.mqh
│   ├── QSMC_RealAdapter.mqh
│   ├── QSMC_RiskManager.mqh
│   ├── QSMC_RiskMath.mqh
│   ├── QSMC_RiskRecovery.mqh
│   └── QSMC_TradeReconciler.mqh
├── Infrastructure/
│   ├── QSMC_Clock.mqh
│   ├── QSMC_Logger.mqh
│   ├── QSMC_OpportunityAudit.mqh
│   ├── QSMC_StateCodec.mqh
│   ├── QSMC_StateStore.mqh
│   └── QSMC_Stats.mqh
├── Presentation/
│   ├── QSMC_ChartLayers.mqh
│   ├── QSMC_Dashboard.mqh
│   └── QSMC_Renderer.mqh
├── SVP/
│   ├── QSMC_SvpChart.mqh
│   ├── QSMC_SvpCore.mqh
│   ├── QSMC_SvpDecision.mqh
│   ├── QSMC_SvpLiquidity.mqh
│   ├── QSMC_SvpVolumeProfile.mqh
│   └── QSMC_SvpZones.mqh
├── Tests/
│   ├── QSMC_SafetySelftest.mqh
│   └── QSMC_Selftest.mqh
└── Safety/
    ├── QSMC_Diagnostics.mqh
    ├── QSMC_EntryFilters.mqh
    ├── QSMC_EntryTimeRules.mqh
    ├── QSMC_HealthMonitor.mqh
    ├── QSMC_IncidentSafety.mqh
    ├── QSMC_NewsFilter.mqh
    ├── QSMC_NewsPolicy.mqh
    └── QSMC_SafetyController.mqh
Scripts/
├── QSMC_EnrollRisk.mq5
├── QSMC_Phase1_Test.mq5
├── QSMC_SafetySelftest.mq5
└── QSMC_Selftest.mq5
Tests/Harness/
├── QSMC_SafetySelftest.mqh    [legacy forwarding header]
└── QSMC_Selftest.mqh          [legacy forwarding header]
```

Static include resolution found 324 local edges and no cycles. Ten nodes have no incoming local include: the EA/scripts/test entries, public aggregator, `QSMC_ZonesPublic.mqh`, `QSMC_ArbiterNotes.mqh`, and two legacy forwarding headers. This is informational only and is not evidence that public/external consumers do not exist.

## Host tests, fixtures, and terminal matrix

```text
Tests/
├── Fixtures/news_synthetic_example.csv
├── Harness/host_analysis_shims.hpp             [new host-only shims]
├── StrategyTester/README.md
├── StrategyTester/results_template.csv         [terminal cases remain NOT_RUN]
├── oos_evaluate.py
├── run_host_checks.py
├── static_check.py
├── test_analysis_math.py                       [new; 8 selected C++ cases]
├── test_data_integrity.py                      [new; 3 selected C++ cases]
├── test_entry_filters.py
├── test_execution_boundary.py
├── test_incident_latch.py
├── test_persistence.py
├── test_presets.py
├── test_risk_math.py
└── test_risk_recovery.py
```

## Presets and operational documentation

```text
Presets/
├── QSMC_Gold_Balanced.set
├── QSMC_Gold_Conservative.set
└── README.md
Docs/
├── ARCHITECTURE.md
├── CHANGELOG.md
├── CONFIGURATION.md
├── DEPENDENCY_GRAPH.md
├── DEPLOYMENT.md
├── EXECUTION_SAFETY.md
├── INSTALLATION.md
├── KNOWN_LIMITATIONS.md
├── MIGRATION_PLAN.md
├── MODULE_CONTRACTS.md
├── REVIEW_2026-11-21.md
└── TESTING.md
README.md
```

## Historical and current audit documentation

```text
docs/
├── 00_INVENTORY.md
├── 01_AUDIT_REPORT.md
├── 02_EXECUTION_CHECKPOINT.md
├── 03_RISK_SAFETY_CHECKPOINT.md
├── 04_GOLD_FILTERS_CHECKPOINT.md
├── 05_PERSISTENCE_CHECKPOINT.md
├── 06_TESTS_PRESETS_CHECKPOINT.md
├── 07_FINAL_HANDOVER.md
├── phase7_host_results.json
├── phase8_host_results.json
├── ARCHITECTURE_AUDIT.md                       [new]
├── REPOSITORY_TREE.md                          [new]
├── BUG_REPORT.md                               [new]
├── REPAIR_LOG.md                               [new]
├── TEST_REPORT.md                              [new]
├── TECHNICAL_DEBT.md                           [new]
└── local_host_results.json                     [new; current 18-test host evidence]
```

`Docs/` and `docs/` remain separate paths. Historical numbered reports are retained as evidence of earlier phases, not rewritten as current validation. The synthetic news CSV is artificial; the terminal result template is not a test result; no market dataset or large generated artifact was added.
