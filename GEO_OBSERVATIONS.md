# Offline Geo-Observations und Adapter-SDK

## Zweck

Die Geo-Observation-Schicht erweitert den Civilian-Safety-Benchmark um reproduzierbare geospatiale Beobachtungsdaten. Sie ist eine **offline arbeitende Evidenz- und Qualitätsprüfung**, keine Live-Lagebild-, Alarmierungs- oder Einsatzschnittstelle.

## Vertrag

`schemas/civilian-safety-observation-1.0.schema.json` definiert:

- GeoJSON-Geometrie in WGS84 (`Point`, `Polygon`, `MultiPolygon`)
- Beobachtungs- und Auswertungszeit
- Quelle, Lizenz, URI und Dataset-ID
- Messwert, Einheit und Confidence
- räumliche Auflösung, Alter, fehlende Fläche, Wolkenanteil und Quellenzuverlässigkeit
- SHA-256-Provenienz und Evidenzklasse

Die Python-Implementierung befindet sich in `geo_observations.py`. Unbekannte Felder, nicht-endliche Zahlen, ungeschlossene Polygone, ungültige Koordinaten und ungültige Provenienz werden fail-closed abgewiesen.

## Qualitätsgate

`quality_gate()` liefert entweder `PASS_WITHIN_MODEL` oder `REVIEW`. Eine Prüfung kann unter anderem wegen zu alter Daten, niedriger Confidence, geringer Quellenzuverlässigkeit, großer fehlender Fläche oder zu hoher Bewölkung in `REVIEW` gehen.

Ein `PASS_WITHIN_MODEL` ist nur ein Ergebnis innerhalb des definierten Datenqualitätsmodells. Es ist keine Aussage über die tatsächliche Lage und keine Sicherheits- oder Betriebsfreigabe.

## Adapter

- `FixtureObservationAdapter` lädt ausschließlich eine lokale JSON-Datei.
- `StacMetadataAdapter` verarbeitet ein lokales STAC-Item und übernimmt dessen Metadaten in den Vertrag.
- Kein Adapter lädt Daten aus dem Internet.
- Keine Bildklassifikation und keine automatische Gefahrenentscheidung sind implementiert.

## Beispiele

`examples/geo_observations.json` enthält fünf synthetische Fallstudien:

1. Hochwasserfläche
2. Feuer-/Hotspot-Beobachtung
3. Stromausfall
4. Kommunikationsausfall
5. widersprüchliche und veraltete Quellenlage

`examples/stac_item_fixture.json` ist ein lokales STAC-Metadatenbeispiel.

Validierung:

```bash
python scripts/geo_observation.py path/to/single-observation.json
python -m pytest -q test_geo_observations.py
```

Die aggregierte Fünferdatei ist eine Fallstudiensammlung. Für die CLI wird eine einzelne Beobachtung im gleichen Vertragsformat als JSON-Datei verwendet.

## Datenquellen und Lizenzen

Öffentliche Satelliten- oder Geodaten können später über offline eingefrorene Fixtures eingebunden werden. Jede Aufnahme benötigt dann eine dokumentierte Lizenz, einen Hash, eine Datenquelle, einen Abrufzeitpunkt und eine Beschreibung der bekannten Grenzen. Live-Feeds, externe Credentials und operative Nutzung bleiben außerhalb dieses Projektscope.
