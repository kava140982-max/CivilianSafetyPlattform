# Mutation hardening rerun — 2026-12-17

## Latest completed evidence

- Branch: `docs/roadmap-ci-status-donation`
- Tested revision: `0b31cb8dcb50c74015670be51bb738b805c274b3`
- CI push run: https://github.com/kava140982-max/CivilianSafetyPlattform/actions/runs/50068731817
- CI pull-request run: https://github.com/kava140982-max/CivilianSafetyPlattform/actions/runs/50068742049

## Results

| Check | Result |
|---|---|
| Report and deterministic SBOM integrity | PASS |
| Focused Python regression/property suite | 198 passed |
| Full Python test suite | 198 passed |
| Statement / branch coverage | 93.46% / 80.00% (thresholds 85% / 75%) |
| Current commit-bound mutation inventory | 173 survivors |
| HIGH / MEDIUM survivors | 120 / 53 |
| Untriaged current survivors | 0 |
| Stale unresolved inventory records | 0 |
| Julia test suite | PASS |
| Julia deterministic fuzz suite | PASS |
| Julia report replay/determinism check | PASS |
| Workflow lint | PASS |
| Mutation release gate | BLOCKED: all 173 current survivors remain unresolved |

## Interpretation

The previous full campaign reported 286 current survivors. After further validation hardening and distinguishing regression tests, the latest completed campaign reports 173. This is a reduction in the current survivor count across successive runs; it is not a claim that every absent prior mutant has been individually reviewed.

The gate now uses a commit-bound `MUTATION_TRIAGE_CURRENT.json` generated from the exact current `mutation-results.txt`. It rejects unchecked mutants, untracked survivors, stale unresolved entries, unsupported equivalence claims, and any remaining unresolved HIGH, MEDIUM, or LOW survivor. The historical `MUTATION_TRIAGE_299.json` remains a prior snapshot and is not used as the current inventory.

A bounded mutation-diff artifact exposed surviving `run_pipeline` proof-record mutations involving solver inputs, collision results, unknown/error records, counters and diagnostic fields. Additional tests now assert exact fail-closed reasons, solver arguments, collision evidence, unknown/error records, and successful disjoint-proof records.

The newest tests for the proof-record wave are committed after the latest completed run. Their CI run is pending and their effect on the survivor count is not yet claimed.

## Remaining work

1. Review exact current mutation diffs, prioritizing `run_pipeline` and `batch_reachability`.
2. Add a distinguishing regression test for every behavior-changing survivor.
3. Mark a mutant KILLED only when the current campaign confirms it; mark EQUIVALENT only with an explicit, defensible equivalence argument.
4. Repeat full regression, mutation, coverage, Julia, fuzz, SBOM and report-replay checks after each wave.
5. Keep release blocked until every current survivor is resolved and the inventory matches the tested commit.

## Scope

All evidence here is from offline synthetic tests and CI. It is not real-world operational safety validation, certification, or an independent external assessment.
