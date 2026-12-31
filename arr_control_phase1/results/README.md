# ARR controlled credit-assignment test: summary files

Aggregates only (counts, agreement, kappa, confusion tables, strict-pair id lists). No review sheets, keys, per-item labels or raw critic outputs; those stay in the rohpc bundle `grse_p1_bundle/experiments/arr_control_phase1_20261228/credit_assignment_20261230/` (same folder names). Read `../STATUS_zh.md` first.

| Folder | Content |
|---|---|
| `1_human_gt/` | strict gate: original and revised pass rule, consensus and raw labels (`strict_*.json`) |
| `2_critic_with_gold/` | phase-2 pair-level report, 8 critic settings (`critic_report.json`) |
| `3_critic_no_gold/` | supplementary no-gold run, pair-level report |
| `4_per_fault_agreement/` | per-fault critic vs human Q3: `item_agreement_v2_*` (main), `item_agreement_rootcause_*` (both counted as agent_1), `item_agreement_v1_grouplevel_*` (superseded) |
| `5_2x2/` | 2x2 test (gold keep/drop x grep keep/drop): `v2_<cell>` per-fault, `rc_<cell>` root cause, `pair_<cell>` pair hits |
| `6_natural_failures/` | natural failures: `natural_agreement_report.json` (pre-specified mapping), `natural_sensitivity_report.txt` (post-hoc) |
