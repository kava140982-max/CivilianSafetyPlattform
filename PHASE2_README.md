# Phase 2 – Cybersecurity und Datenschutz

## Ergebnis

Phase 2 ist als Offline-Baseline abgeschlossen. Sie schützt den aktuellen Prototyp gegen typische Konfigurations-, Replay-, LLM-, Datenminimierungs- und Auditrisiken. Es werden weder Netzwerkzugriffe noch Geheimnisse oder reale Medien benötigt.

## Umgesetzte Kontrollen

- explizite zivile Sicherheitsflags in der Konfiguration;
- Ablehnung secret-artiger Konfigurationsschlüssel;
- Threat Model mit Assets, Bedrohungen, Gegenmaßnahmen und Residualrisiken;
- Allowlist für minimierte Ereignisdaten;
- Ablehnung von Personen-IDs, biometrischen Merkmalen, Rohbildern, Rohvideo, Audio, Kennzeichen und individuellen GPS-Tracks;
- Redaction-Grenze für LLM-Payloads;
- reproduzierbarer Lightweight-SBOM mit Source-Digests;
- SHA-256-Verifikation von Source-Artefakten;
- Incident- und Vulnerability-Prozess;
- DPIA-Arbeitsstruktur mit offenen standortabhängigen Entscheidungen.

## Dateien

| Datei | Zweck |
|---|---|
| `phase2_security.py` | Security-, Privacy- und SBOM-Funktionen |
| `test_phase2_security.py` | negative und positive Security-/Privacy-Tests |
| `phase2_threat_model.md` | Threat Model und Security Case |
| `phase2_dpia_working_structure.md` | DPIA-Arbeitsstruktur |
| `phase2_vulnerability_and_incident_process.md` | Incident-/Vulnerability-Prozess |
| `sbom_phase2.json` | erzeugtes Dependency- und Source-Inventar |
| `phase2_status.json` | maschinenlesbarer Abnahmestatus |

## Abnahme

```text
41 Tests ausgeführt
41 Tests erfolgreich
0 Tests fehlgeschlagen
```

## Grenzen

Diese Phase beweist keine CRA-, NIS2-, RED-, DSGVO- oder AI-Act-Konformität. Die SBOM ist ein reproduzierbares Inventar, aber kein laufender Vulnerability-Service. Die Hashkette ist kein Hardware-Root-of-Trust. Vor realem Betrieb fehlen insbesondere Secure Boot, Gerätezertifikate, signierte Updates, produktive Schlüsselverwaltung, konkrete Rollen, Standort-DPIA, Behördenabstimmung und unabhängige Penetrationstests.

## Nächster Schritt

Phase 3 umfasst Digital-Twin-Simulation, Monte-Carlo-/Fault-Injection-Szenarien, Hardware-in-the-Loop-Schnittstellen, Last-/Latenzmessung und eine unabhängige Safety-Review.
