# Plan und Umsetzung: lokale Open-Data-Caches

## Umgesetzte lokale Features

1. **Content-addressed Speicherpfade**
   - SHA-256 als stabiler Objektschlüssel
   - gleiche Bytes werden logisch deduplizierbar
   - keine Netzwerk- oder Credential-Abhängigkeit
2. **Atomic Write**
   - temporäre Datei im Zielverzeichnis
   - Flush und atomarer Replace
   - keine halbfertigen Cache-Artefakte im Replaypfad
3. **Versioniertes Cache-Manifest**
   - Dataset, Asset, relativer Pfad, Hash, Größe, Medientyp, Lizenz, Quelle und Evidenzklasse
   - Pfad-Escape und doppelte Asset-IDs werden fail-closed abgewiesen
4. **Integritäts- und Staleness-Gate**
   - `PASS` bei intaktem und frischem Cache
   - `REVIEW_STALE` bei intaktem, aber zu altem Asset
   - `FAIL_CLOSED` bei fehlendem, manipuliertem oder falsch großen Asset
5. **CI und Reproduzierbarkeit**
   - Cache-Schema im Release-Schema-Gate
   - Regressionstests in CI
   - lokale Katalog-/Quellenledger-Datei

## Lokale Nutzung

```bash
python scripts/offline_cache.py \
  data_catalog/cache_fixture_manifest.json \
  . \
  --now 2026-12-19T00:00:00Z \
  --max-age-s 31536000
```

Der Befehl verifiziert nur vorhandene Dateien. Ein Downloader ist bewusst nicht Bestandteil des Projekts.

## Nächste sinnvolle lokale Stufen

- getrennte Cache-Namespaces je Dataset und Georegion
- optionales Zstandard-Kompressionsflag mit Hash über die gespeicherten Bytes
- Merkle-Root für größere Fixture-Sammlungen
- kleine lizenzgeprüfte Sentinel-/FIRMS-/OSM-Fixtures mit begleitender Attribution
- deterministischer Export eines `cache-verification.json`
- Datenqualitätsprofile je Sensor-/Dataset-Typ

Alle Stufen bleiben offline, reproduzierbar und ohne Echtzeitsteuerung.
