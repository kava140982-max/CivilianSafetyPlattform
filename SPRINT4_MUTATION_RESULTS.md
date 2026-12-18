# Sprint 4 – Adversarial Assurance und unabhängige Evaluation

## Mutation-Katalog

| Mutation | Erwartete Abwehr | Regression |
|---|---|---|
| Manifestfeld ergänzt oder Capability dupliziert | `ModuleManifestError` / Default-Deny | `test_manifest_mutation_is_rejected` |
| Manifest nach Signatur verändert | Digest-/Signaturfehler | `test_signed_manifest_binds_manifest_key_and_release` |
| Release-ID oder Schlüssel ausgetauscht | Trust-/Versionsfehler | `test_signed_manifest_binds_manifest_key_and_release` |
| `PASS` bei unvollständiger Evidence | `PASS_WITH_INCOMPLETE_EVIDENCE` | `test_verification_mutations_fail_closed` |
| Falsche Input-Hashbindung | `INPUT_HASH_NOT_BOUND` | `test_independent_evaluator_rejects_unbound_pass` |
| Doppelte Resultate | `DUPLICATE_RESULT` | `test_duplicate_and_contradictory_results_rejected` |
| Widersprüchliche Resultate | `CONTRADICTORY_RESULTS` | `test_duplicate_and_contradictory_results_rejected` |
| Artefakt-Symlink | `SYMLINK_ARTIFACT` / `UNSAFE_ARTIFACT_TARGET` | `test_symlink_and_role_attacks_rejected` |
| Fehlende Pflichtrolle | `MISSING_REQUIRED_ROLE` | Security-Validator-Gate |
| Pfad-Traversal | `INVALID_ARTIFACT_PATH` | Sprint-3-Regression und Evaluator |

## Vertrauensgrenzen

Der unabhängige Evaluator in `independent_evaluator.py` importiert weder `evidence_bundle.py`, `verification_engine.py` noch den Simulator. Er liest ausschließlich das maschinenlesbare Bundle über stdin und gibt einen neuen Verdict-Datensatz aus. Damit bleibt die Gegenprüfung von der geprüften Implementierung getrennt.

## Signierte Nachweiskette

`signed_manifest.py` verwendet Ed25519 aus der deklarativen `cryptography`-Abhängigkeit. Signiert wird eine kanonische Hülle aus Manifest, Manifest-SHA-256, `key_id` und `release_id`. Die Verifikation prüft:

- vertrauenswürdige Schlüssel-ID,
- Ed25519-Signatur,
- Manifest-Digest,
- erlaubte Release-Identität,
- Manifestversion und Manifestvertrag.

Die Schlüsselverwaltung bleibt absichtlich außerhalb des Repositorys: `trusted_keys` muss vom aufrufenden Release-/Evaluator-System bereitgestellt werden. Ein Repository-eigener Schlüssel wäre keine unabhängige Vertrauenswurzel.

## Einschränkung

Ed25519-Signaturen sichern Herkunft und Integrität unter einer vertrauenswürdigen Schlüsselverwaltung; sie beweisen weder die fachliche Richtigkeit eines Moduls noch eine externe Zertifizierung.
