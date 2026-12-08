# UI redesign parity checklist

Status meanings: `baseline` means the capability exists before the redesign; `pending` means the
redesign still has to verify or extend it. No row may be removed without an explicit decision in
`open-questions.md`.

| ID range | Baseline status | Redesign verification |
|---|---|---|
| H1–H18 | baseline | pending – Simple view grouping, KPI/filter chips, Add/More and 201-device fixture |
| O1–O6 | baseline | pending – Overview anatomy and attention links |
| D1–D12 | baseline | pending – Devices refinements and Buses & radio cross-links |
| C1 | baseline | pending – standalone Control parity |
| K1 | baseline | pending – standalone Configurations parity |
| T1–T4 | baseline | pending – live preview and existing exports/imports |
| R1 | baseline | pending – Radio reception remains complete |
| S1 | baseline | pending – Reception remains complete |
| ST1 | baseline | pending – Grafana/statistics extension |
| L1 | baseline | pending – Logs remains complete |
| TE1 | baseline | pending – Tests remains complete |
| SI1 | baseline | pending – Simulation improvements and safety |
| SE1 | baseline | pending – Settings import/export and UI group |
| HE1 | baseline | pending – Help catalog and page links |
| A1 | baseline | pending – About diagnostics |
| X1–X16 | baseline | pending – parity additions from `parity-additions.md` |

## Phase-0 fixture checks

| Check | Result |
|---|---|
| Three anonymised PCT14 fixtures copied | PASS |
| Expected fixture names `Musterhaus_EG`, `Musterhaus_1.OG`, `Musterhaus_2.OG` present | PASS |
| USB300 decentral actuator fixture present | PASS |
| Production code changed during Phase 0 | NO |
| 201-device import acceptance test | PENDING (implementation/integration test not present yet) |
