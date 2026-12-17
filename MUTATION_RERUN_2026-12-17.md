# Mutation hardening rerun — 2026-12-17

## Revision and evidence

- Branch: `docs/roadmap-ci-status-donation`
- Tested revision: `58f107fb71156a0044898f16df509af1f1a70a2d`
- CI push run: https://github.com/kava140982-max/CivilianSafetyPlattform/actions/runs/50061039450
- CI pull-request run: https://github.com/kava140982-max/CivilianSafetyPlattform/actions/runs/50061031357

## Results

| Check | Result |
|---|---|
| Report and deterministic SBOM integrity | PASS |
| Focused Python regression/property suite, including `test_mutation_regressions.py` | PASS |
| Mutmut execution step | PASS (process completed) |
| Current survivor export | 286 survivors |
| Previous recorded survivor baseline | 299 survivors |
| Net survivor reduction | 13 |
| Julia test suite | PASS |
| Julia deterministic fuzz suite | PASS |
| Julia report replay/determinism check | PASS |
| Workflow lint | PASS |
| Mutation triage gate | BLOCKED as intended |
| Full Python coverage suite | NOT RUN; gate blocked before this step |

## Interpretation

The new regression suite is accepted by the focused Python test command. The mutation campaign now exports 286 surviving mutants, 13 fewer than the previously recorded 299-survivor baseline.

The CI gate then blocks because the checked-in triage inventory still contains unresolved HIGH-priority cases (207 in that inventory). This is intentional: successful execution of Mutmut is not treated as proof that the survivors have been resolved. The triage inventory must be reconciled against the exact current survivor set and each HIGH case must receive an individual distinguishing test or a documented equivalence argument.

The 286 current survivors are an aggregate rerun result, not a claim that all 13 absent baseline survivors have been individually reviewed. The existing `MUTATION_TRIAGE_299.json` remains the earlier triage snapshot and must not be read as the current campaign inventory.

## Remaining work

1. Reconcile the current 286-name survivor export against the prior triage snapshot.
2. Inspect exact mutation diffs, beginning with model-bound and dynamics validation, then pipeline and reachability.
3. Add a distinguishing regression test for every behavior-changing survivor.
4. Only record KILLED when the exact mutant is shown killed by the current campaign; only record EQUIVALENT with a defensible argument.
5. Re-run the complete Python suite with branch coverage after the gate can pass.
6. Keep the release blocked while HIGH-priority survivors remain unresolved.

## Scope

All evidence here is from offline synthetic tests and CI. It is not a real-world operational safety validation, certification, or independent external assessment.
