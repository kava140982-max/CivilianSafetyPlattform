# Mutation hardening rerun — 2026-12-17

## Revision and evidence

- Branch: `docs/roadmap-ci-status-donation`
- Tested revision: `fcdffe8de9ddf32961d290159570213f256a0741`
- CI push run: https://github.com/kava140982-max/CivilianSafetyPlattform/actions/runs/50062476405
- CI pull-request run: https://github.com/kava140982-max/CivilianSafetyPlattform/actions/runs/50062466705

## Results

| Check | Result |
|---|---|
| Report and deterministic SBOM integrity | PASS |
| Focused Python regression/property suite, including `test_mutation_regressions.py` | PASS |
| Mutmut execution step | PASS (process completed) |
| Current survivor export | 286 survivors |
| Full Python test suite | 164 passed |
| Statement / branch coverage | 92.96% / 79.67% (both thresholds passed) |
| Previous recorded survivor baseline | 299 survivors |
| Net survivor reduction | 13 |
| Julia test suite | PASS |
| Julia deterministic fuzz suite | PASS |
| Julia report replay/determinism check | PASS |
| Workflow lint | PASS |
| Mutation triage gate | BLOCKED as intended |
| Full Python coverage suite | PASS; 164 tests and both coverage thresholds passed before the gate |

## Interpretation

The new regression suite is accepted by the focused Python test command. The full Python suite also passes (164 tests); statement coverage is 92.96% and branch coverage is 79.67%, above the configured 85% / 75% thresholds. The mutation campaign exports 286 surviving mutants, 13 fewer than the previously recorded 299-survivor baseline.

The CI gate then blocks because the checked-in triage inventory does not match the current survivor set: 286 current survivors versus 299 triage records, 33 current survivors not yet in the inventory, 26 unresolved records absent from the current campaign, and 181 already-triaged HIGH survivors still unresolved. The 181 count excludes any HIGH cases among the 33 untriaged names. This is intentional: successful execution of Mutmut is not treated as proof that survivors have been resolved. The inventory must be reconciled against exact current mutation names; each HIGH case needs a distinguishing test or a documented equivalence argument.

The 286 current survivors are an aggregate rerun result, not a claim that all 13 absent baseline survivors have been individually reviewed. The existing `MUTATION_TRIAGE_299.json` remains the earlier triage snapshot and must not be read as the current campaign inventory.

## Remaining work

1. Reconcile the current 286-name survivor export against the prior triage snapshot.
2. Inspect exact mutation diffs, beginning with model-bound and dynamics validation, then pipeline and reachability.
3. Add a distinguishing regression test for every behavior-changing survivor.
4. Only record KILLED when the exact mutant is shown killed by the current campaign; only record EQUIVALENT with a defensible argument.
5. Re-run the complete Python suite with branch coverage after the gate can pass.
6. Keep the release blocked while HIGH-priority survivors remain unresolved or the inventory is inconsistent.

## Scope

All evidence here is from offline synthetic tests and CI. It is not a real-world operational safety validation, certification, or independent external assessment.
