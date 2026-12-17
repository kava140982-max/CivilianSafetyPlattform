# Phase 2 – Threat Model und Security Case

**Geltungsbereich:** Offline-/Simulationsbaseline des zivilen Safety-Monitoring-Prototypen. Nicht freigegeben für reale UAS, Cloud-LLM oder Personenbilder.

## Schutzobjekte

| Asset | Schutzbedarf | Primäre Kontrollen |
|---|---|---|
| Safety-Konfiguration | kritisch | Versionierung, Digest, Vier-Augen-Review, kein LLM-Schreibzugriff |
| Geozonen und Familienbereiche | kritisch | signierte/verifizierte Konfiguration, Integritätsdigest, Fail-Closed |
| Safety-Engine-Code | kritisch | Review, reproduzierbare Tests, SBOM, signierte Artefakte |
| Telemetrie und Auditlog | hoch | Hashkette, Zugriffskontrolle, Zeitintegrität, minimale Speicherung |
| LLM-Szenarien | mittel | untrusted boundary, Schema, Allowlist, Quarantäne |
| Schlüssel und Credentials | kritisch | nicht in Konfigurationsdateien, Secret Manager in späterer Betriebsphase |
| Personen- und Rohmedien | besonders hoch | Phase-2-Testmodus verbietet sie vollständig |

## Bedrohungen und Gegenmaßnahmen

| ID | Bedrohung | Auswirkung | Gegenmaßnahme | Nachweis |
|---|---|---|---|---|
| T-01 | manipulierte Geofence-Konfiguration | unsichere Freigabe | Digest- und Versionsprüfung, `FAIL_CLOSED` | Runtime-/Tamper-Test |
| T-02 | Replay alter Telemetrie | veraltete Lage wird akzeptiert | Monotonic Clock, Freshness Gate, Frame-ID | Fault-Injection-Test |
| T-03 | LLM Prompt Injection | verbotene oder unklare Aktion | isolierter Prozess, Schema, Allowlist, kein Toolzugriff | Gateway-Adversarialtest |
| T-04 | unbekannte Policy-Aktion | Policy-Bypass | explizite Allowlist statt Deny-only | `POLICY_ACTION_NOT_ALLOWLISTED` |
| T-05 | manipuliertes Auditlog | fehlende Nachvollziehbarkeit | Hashkette und Replay-Verifikation | Tamper-Test |
| T-06 | Dependency-Schwachstelle | Codeausführung/Manipulation | SBOM, Pinning-/Updateprozess, Vulnerability Review | SBOM und VDP |
| T-07 | Rohbild-/Personenabfluss | Datenschutzverletzung | Allowlist-Datenmodus, LLM-Redaction, DPIA-Gate | Privacy-Tests |
| T-08 | Insider ändert Sicherheitsparameter | abgesenkte Schutzgrenzen | getrennte Rollen, Review, unveränderliche Releases | Rollen- und Change-Log |
| T-09 | Cloud-/Netzausfall | blinde oder inkonsistente Lage | Offline-Fail-Closed, kein LLM-Zwangspfad | Ausfalltest |
| T-10 | Zeit-/Positionsintegrität | falsche Geometrie | signierte Zeit-/Konfigurationsquelle, Qualitätsgate | Runtime-Test |

## Security-Entscheidungen

Die Phase-2-Baseline hat keine Secrets, keine Netzwerkabhängigkeit, keine Rohmedien und keine Aktuator-Schnittstelle. Ein späterer Betrieb benötigt zusätzlich Secure Boot, Gerätezertifikate, signierte Updates, Netzwerksegmentierung, Secret Management und eine externe Penetration-/Red-Team-Prüfung.

## Residualrisiken

Die aktuelle Hashkette schützt gegen nachträgliche Manipulation innerhalb des Testprozesses, ist aber kein Hardware-Root-of-Trust. Die SBOM ist ein deklaratives Inventar und ersetzt keine laufende Schwachstellenüberwachung. Der Datenschutzmodus beweist die Verhaltensgrenze des Prototyps, ersetzt aber keine DPIA für einen konkreten Standort.
