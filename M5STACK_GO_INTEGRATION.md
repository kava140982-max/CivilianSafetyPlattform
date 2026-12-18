# M5Stack GO und lokale Geo-Observation-Pipeline

## Zielbild

Der M5Stack GO arbeitet als **passiver lokaler Sensor-/Telemetrie-Knoten**. Er sendet Messwerte über eine newline-delimited JSON-Verbindung, typischerweise USB-Serial. Der Host übernimmt Validierung, lokale Speicherung, Replay und die optionale Umwandlung einer Messung in eine Geo-Observation.

```text
M5Stack Arduino/UiFlow sketch
        │  NDJSON over USB-Serial
        ▼
hardware/m5stack_go_bridge.py
        │  strict schema + sequence gate
        ▼
local replay/cache (.ndjson)
        │
        ▼
Geo-Observation contract + quality_gate()
        │
        ▼
offline benchmark trace / human review
```

Die offizielle M5Stack-Dokumentation beschreibt Arduino, UiFlow, M5Unified und serielle Überwachung als unterstützte Entwicklungs-/Betriebswege. Dieses Repository implementiert absichtlich nur den transportneutralen Protokoll- und Replayteil; eine konkrete Firmware muss auf dem vorhandenen Hardwaremodell und Sensor-Setup separat getestet werden.

## Frame-Protokoll

Schema: `civilian-safety-m5stack-telemetry/1.0`

```json
{
  "schema": "civilian-safety-m5stack-telemetry/1.0",
  "device_id": "m5go-01",
  "sequence": 42,
  "captured_at": "2026-01-06T08:00:00Z",
  "location": {"lat": 50.1001, "lon": 8.5001},
  "sensors": {"temperature_c": 21.4, "humidity_pct": 48.2},
  "battery_pct": 92.0,
  "transport": "usb-serial"
}
```

Die Hostseite verwirft ungültige JSON-Zeilen, nicht-endliche Sensorwerte, ungültige Koordinaten, doppelte/nicht-monotone Sequenzen und unzulässige Batterieangaben. Die Verbindung ist keine Authentisierung und kein Manipulationsschutz; für echte Hardware wären Geräteidentität, Signaturen, Schlüsselverwaltung und physische Vertrauensannahmen separate Arbeitspakete.

## Lokaler Replay

```python
from hardware.m5stack_go_bridge import replay, frame_to_observation

frames = replay("examples/m5stack_go_telemetry.ndjson")
observation = frame_to_observation(frames[0], sensor="temperature_c", unit="degC")
```

Die erzeugte Geo-Observation erhält die Evidenzklasse `observed`, aber nur eine konservative Standard-Confidence. Das ist absichtlich kein Mess- oder Safety-Nachweis. Ohne Standort wird keine Geo-Observation erzeugt; der Frame kann trotzdem als reine Telemetrie archiviert werden.

## Was noch hardwareabhängig bleibt

- konkrete M5Stack-GO-Variante und Firmware
- Sensor-Unit, Kalibrierung und Messfehler
- USB-Treiber/Port und Baudrate
- Zeitquelle und Clock-Drift
- GPS- oder manuelle Standortquelle
- Gerätesignatur und Schlüssel-Lifecycle

Der sichere nächste Hardwaretest ist ein lokaler Loopback: Fixture senden, Host empfangen, Frame validieren, speichern, replayen und identischen Hash/Trace erzeugen. Es gibt dabei keine Netzwerkübertragung, keinen Aktuator und keine Alarmfunktion.

## Zusätzliche lokale Open-Data-Quellen

`data_catalog/open_data_catalog.json` enthält einen metadata-only Katalog für mögliche lokale Fixtures:

- Copernicus Sentinel-1 GRD für Radar-/Hochwasser- und Oberflächenänderungen
- Copernicus Sentinel-2 L2A für Vegetation, Brandnarben und Oberflächenwasser
- NASA FIRMS VIIRS für attribuierte Feuer-Hotspots
- Copernicus DEM für kleine Höhen-/Gefälle-Statistiken
- OpenStreetMap/Geofabrik für Straßen-, Gebäude- und Infrastrukturkontext
- Copernicus EMS für generalisierte Ereignis-/Schadengeometrien

Die Pipeline soll zunächst nur kleine, eingefrorene Metadaten-/Geometrie-Fixtures speichern. Für jedes spätere Dataset müssen Lizenz, Attribution, Abrufzeitpunkt, Hash, räumlich-zeitlicher Ausschnitt und bekannte Unsicherheiten mitgeliefert werden. Es werden keine Live-Feeds oder Zugangsdaten in das Projekt integriert.
