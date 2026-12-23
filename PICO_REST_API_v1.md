# Pico REST API v1 – Technische Referenz

**Stand:** 22.12.2026  
**Plattform:** Raspberry Pi Pico W / MicroPython; W5100S-EVB-Pico / MicroPython (ETA)  
**Herstellerkennung:** `HSZ-IT`  
**Home Assistant:** v0.5.2 stabil; v0.6.0-rc.1 (ETA-Release-Candidate)

Diese Referenz beschreibt den gemeinsamen HTTP-Vertrag und die gerätespezifischen Erweiterungen. Die API-Version bleibt **1**: ETA erweitert den Standard additiv und führt keine neue API-Version ein. Die ETA-Funktionen sind auf dem Feature-Branch erprobt, aber noch nicht Bestandteil des stabilen Releases.

## 1. Grundprinzipien

- Einheitliche Geräteidentifikation, Statusabfrage und optionale Konfiguration.
- Stabile Hardware-Identität, unabhängig von IP-Adresse und Firmwareversion.
- Schreibschutz durch Bearer-Authentifizierung und extern gespeicherte Secrets.
- Funktionsumfang abhängig von `device_type` und gemeldeten `capabilities`.
- WLAN und Ethernet sind unterschiedliche Netzwerkprofile; ein Ethernet-Gerät meldet keine künstlichen WLAN-Werte.
- Betrieb über HTTP im geschützten lokalen Netz, keine direkte Internetfreigabe.

Die gerätespezifische Firmware bleibt für Regelung, Interlocks und Sicherheitsfunktionen verantwortlich. Home Assistant ersetzt diese nicht.

## 2. Gerätetypen und Versionsstand

| Gerät | `device_type` | Netzwerk | Firmware-Referenz | HA-Unterstützung |
| --- | --- | --- | --- | --- |
| Pool-Steuerung | `pool_controller` | WLAN | 3.6.0 | Stabil |
| LED-Steuerung | `led_controller` | WLAN | 4.4.0 | Stabil |
| Aufzugsmonitor | `elevator_monitor` | WLAN | 1.5.0 | Stabil |
| Sonnen-/Windmonitor | `sun_wind_monitor` | WLAN | 2.4.0 | Stabil |
| Pool-Sensorserver | `pool_sensor_monitor` | WLAN | 1.5.0 | Stabil |
| ETA-Gateway | `eta_gateway` | Ethernet | 0.4.7 RC1 | v0.6.0-rc.1 |

Die Firmwarestände der ersten fünf Geräte stammen aus der Referenz vom 01.09.2026; sie sind keine neu verifizierten Mindest- oder aktuellen Installationsversionen. Bei der ETA-Abnahme waren die Pool-Geräte in Winterpause. Die ETA-Anwendung 0.4.7 RC1 wurde an einer realen ETA PE25 erprobt.

IP-Adressen werden lokal konfiguriert und sind kein Bestandteil der Geräteidentität. In dieser Referenz werden ausschließlich Platzhalter oder Adressen aus dem Dokumentationsnetz `192.0.2.0/24` verwendet.

## 3. Gemeinsame Endpunkte

| Methode | Pfad | Bedeutung / Voraussetzung |
| --- | --- | --- |
| GET | `/api/info` | Pflicht: Identifikation, API-Version, Fähigkeiten |
| GET | `/api/status` | Pflicht: aktueller Gerätezustand |
| GET | `/api/config` | Optional: Konfiguration lesen |
| POST | `/api/config` | Nur bei schreibbarer Konfiguration (`config`-Capability), Bearer |
| POST | `/api/reboot` | Optional: Neustart, Bearer |
| POST | `/api/rollback` | Optional: Firmware-Rückkehr, Bearer |
| POST | `/api/ota` | WLAN-Geräte mit klassischem OTA-Verfahren, Bearer |

Für ETA gelten die abweichenden Wartungsendpunkte in Abschnitt 10. Das Vorhandensein eines GET-Endpunkts bedeutet nicht automatisch, dass der dazugehörige POST-Endpunkt unterstützt wird. Insbesondere besitzt ETA ein lesbares `/api/config`, aber **keine** schreibbare `config`-Capability.

Vorhandene Legacy-Routen ohne `/api/` dürfen zur Abwärtskompatibilität erhalten bleiben. Neue Clients verwenden die kanonischen Routen.

## 4. GET /api/info

Beispiel für ein WLAN-Gerät mit geschützter Konfiguration (illustrativ):

```json
{
  "api": "pico-rest",
  "api_version": 1,
  "device_id": "0123456789abcdef",
  "device_type": "pool_controller",
  "device_name": "Poolsteuerung",
  "manufacturer": "HSZ-IT",
  "hardware": "Raspberry Pi Pico W",
  "firmware": "3.6.0",
  "auth": {"write": "bearer"},
  "security": {
    "secrets_external": true,
    "secrets_migration": false
  },
  "capabilities": ["status", "config", "reboot", "ota"]
}
```

| Feld | Vertrag |
| --- | --- |
| `api` | Konstanter Wert `pico-rest` |
| `api_version` | Integer 1 |
| `device_id` | Dauerhafte, nichtleere Hardware-ID |
| `device_type` | Eindeutiger Gerätetyp aus Abschnitt 2 |
| `device_name` | Anzeigename, nicht Teil der Identität |
| `manufacturer`, `hardware`, `firmware` | Geräte- und Versionsmetadaten |
| `auth.write` | `bearer`, wenn Schreibzugriffe geschützt sind |
| `security` | Informationen zur externen Secret-Verwaltung |
| `capabilities` | Liste der tatsächlich angebotenen Funktionen |

Die HA-Integration validiert `api`, `api_version`, eine nichtleere `device_id` und den unterstützten Gerätetyp. Geräte sollen alle Metadaten und Capabilities explizit ausgeben.

### Stabile Geräte-ID

`device_id` wird aus `machine.unique_id()` abgeleitet. Die ursprünglichen WLAN-Geräte nutzen die kleingeschriebene Hex-ID, ETA stellt ihr dauerhaft `eta-` voran:

```python
import machine
import binascii

hardware_id = binascii.hexlify(machine.unique_id()).decode().lower()
# WLAN-Geräte:
device_id = hardware_id
# ETA-Gateway:
# device_id = "eta-" + hardware_id
```

Die Identität darf sich bei Update, Neustart, IP-Änderung oder Änderung des Anzeigenamens nicht ändern. Ein Präfix ist zulässig, wenn es Bestandteil der dauerhaften, stabilen ID ist.

## 5. GET /api/status und Netzwerkprofile

`/api/status` liefert ein JSON-Objekt mit gerätespezifischen Feldern. Ein gemeinsamer `system`-Block wird für neue Geräte empfohlen. Legacy-Felder auf oberster Ebene dürfen parallel weitergeführt werden; nicht alle Geräte liefern dieselben Systemmesswerte.

### WLAN-Profil (Beispiel)

```json
{
  "system": {
    "time": [2026, 8, 29, 8, 30, 0, 5, 241],
    "cpu_temp": 40.2,
    "free_mem": 251504,
    "ip": "192.0.2.10",
    "firmware": "3.6.0",
    "wifi": {
      "connected": true,
      "rssi": -52,
      "quality": "vgood",
      "reconnects": 0,
      "interface_resets": 0,
      "offline_sec": 0
    }
  }
}
```

### Ethernet-Profil (ETA, tatsächlich implementiert)

```json
{
  "system": {
    "ip": "192.0.2.20",
    "firmware": "0.4.7",
    "free_mem": 128656,
    "ethernet": {
      "connected": true
    }
  }
}
```

`free_mem` ist in Byte angegeben. Geräte melden nur vorhandene Werte. ETA enthält bewusst weder einen WLAN-Block noch eine CPU-Temperatur oder Echtzeituhr im Systemblock.

### WLAN-Qualitätsstufen

Die gemeinsame WLAN-Konvention verwendet folgende eindeutige Intervalle:

| Bereich (dBm) | Qualitätswert |
| --- | --- |
| >= -50 | `excellent` |
| -60 bis < -50 | `vgood` |
| -70 bis < -60 | `good` |
| -80 bis < -70 | `fair` |
| -90 bis < -80 | `weak` |
| < -90 | `poor` |

Bei unbekanntem RSSI wird `rssi: null` und `quality: "unknown"` empfohlen. Nicht anwendbar auf Ethernet-Geräte.

## 6. Konfiguration und HTTP-Fehler

Bei Geräten mit `config`-Capability stellt `GET /api/config` die Gerätekonfiguration bereit. `POST /api/config` akzeptiert partielle JSON-Updates; nicht angegebene Einstellungen bleiben unverändert. Eine erfolgreiche klassische Schreiboperation soll `{"ok": true}` melden.

Beispiel (Pool, nur zur Illustration des Formats):

```json
{"target_temp": 28.0}
```

Schreibbare Felder und Wertebereiche sind geräteabhängig. Hardware- und Sicherheitsverriegelungen dürfen weder im Client noch über die API umgangen werden.

Ein Client soll HTTP-Fehler, ungültiges JSON und explizite `ok: false`-Antworten als Fehler behandeln. Typische Statuscodes:

| HTTP | Bedeutung |
| --- | --- |
| 200 | Erfolgreiche Abfrage oder Operation |
| 400 | Ungültige Eingabe oder vom Gerät abgelehnte Operation |
| 401 | Fehlende oder ungültige Authentifizierung |
| 404 | Nicht unterstützter Pfad / Methode |
| 409 | Konflikt, Operation beschäftigt oder Trial-Bestätigung abgelehnt (ETA) |

Nicht jede Firmware verwendet sämtliche Statuscodes. ETA liefert je nach Endpunkt eigene Erfolgsfelder, z. B. `confirmed`, `staged` oder `reboot`, statt durchgängig `ok`.

## 7. Authentifizierung und Secrets

### Sicherheitsmodell

Lesende GET-Abfragen sind im vertrauenswürdigen LAN grundsätzlich ohne Token möglich. Neue bzw. migrierte Firmware schützt alle zustandsverändernden POST-Endpunkte mit:

```http
Authorization: Bearer <API_TOKEN>
```

Die klassische Antwort auf fehlende/ungültige Authentifizierung ist HTTP 401 mit `{"error":"unauthorized"}`; WLAN-Firmware kann zusätzlich `auth: "bearer"` und den Header `WWW-Authenticate: Bearer realm="pico-rest"` ausgeben. Der ETA-Server 0.4.7 antwortet mit HTTP 401 und dem JSON-Fehler, ohne diesen zusätzlichen Header.

Pico REST v0.5.2 und RC1 unterstützen auch die bisherigen älteren Geräte ohne Schreibschutz. Für neue Firmware ist das kein empfohlenes Sicherheitsmodell.

- Token niemals in die URL, Query-Parameter, REST-Antworten oder Logs übernehmen.
- Token nicht in Frontend-JavaScript oder öffentliches Git einchecken.
- HTTP verschlüsselt den Netzwerkverkehr nicht. Bearer schützt vor nicht autorisierten Schreibzugriffen, nicht vor dem Mitlesen im Netz. Zugriff auf ein vertrauenswürdiges bzw. isoliertes LAN begrenzen.

### WLAN-Geräte: externe secrets.py

Die fünf ursprünglichen Geräte wurden auf externe Secret-Dateien migriert:

```python
WIFI_SSID = "..."
WIFI_PASSWORD = "..."
API_TOKEN = "..."
```

Empfohlener Import ohne Fallback-Werte:

```python
try:
    from secrets import WIFI_SSID, WIFI_PASSWORD, API_TOKEN
except Exception:
    print("FEHLER: secrets.py fehlt oder ist ungueltig")
    raise RuntimeError("secrets.py required")
```

Die historische Übergangsroute `POST /api/migrate-secrets` war temporär und Bearer-geschützt. Die Migration ist bei den fünf damaligen Geräten abgeschlossen; reguläre Firmware meldet `secrets_external: true` und `secrets_migration: false`. Backups der alten Übergangsfirmware mit eingebetteten Secrets dürfen nicht veröffentlicht werden.

### ETA: externe Gateway-Dateien

ETA 0.4.7 liest die Gateway-Konfiguration aus `/config.json` und den Bearer-/OTA-Token aus `/ota_token.txt` (mindestens 32 Zeichen). Das ist eine eigene externe Secret-Verwaltung, keine WLAN-`secrets.py`. Der Token wird nicht im lesbaren Konfigurations-JSON ausgegeben. Externe Konfiguration und Token dürfen nicht in ein öffentliches Repository gelangen oder durch normale App-OTA-Updates ersetzt werden.

## 8. Klassisches OTA der WLAN-Geräte

Bei den bisherigen Geräten mit dieser OTA-Variante wird `POST /api/ota` mit der Firmware-Datei als Binärinhalt und Bearer-Authentifizierung verwendet. Abhängig von der Firmware erfolgt die Übernahme über eine temporäre Datei und Sicherung der bisherigen `main.py`:

```text
temporäre Firmware → Prüfung/Übernahme → Backup der bisherigen main.py
→ Neustart mit neuer main.py
```

Die konkrete Implementierung und Backup-Datei sind firmwareabhängig. `secrets.py` bleibt beim regulären OTA-Update erhalten. Eine `rollback`-Capability ist optional. Home Assistant führt OTA-Uploads nicht direkt aus.

## 9. ETA-Gateway – Lese-API und Monitor (0.4.7 RC1)

**Hardware:** W5100S-EVB-Pico mit MicroPython, Ethernet und externem RS232-Pegelwandler. Der Gateway liest Monitorwerte und IM-Fehlermeldungen aus der ETA-Steuerung. Er schreibt keine Heizungsparameter und stellt keine Fernsteuerung von Aktoren bereit. `read_only: true` bezieht sich auf die Heizungssteuerung; Gateway-Wartungs-POSTs existieren weiterhin.

### 9.1 Identifikation

Repräsentatives `GET /api/info` (Hardware-ID anonymisiert):

```json
{
  "api": "pico-rest",
  "api_version": 1,
  "device_id": "eta-0123456789abcdef",
  "device_type": "eta_gateway",
  "device_name": "HSZ ETA Gateway",
  "manufacturer": "HSZ-IT",
  "firmware": "0.4.7",
  "auth": {"write": "bearer"},
  "security": {"secrets_external": true, "secrets_migration": false},
  "device": "HSZ ETA Gateway",
  "version": "0.4.7",
  "release": "RC1",
  "hardware": "W5100S-EVB-Pico",
  "network": "ethernet",
  "read_only": true,
  "monitor_profile": "aelt_full",
  "capabilities": [
    "monitor", "diagnostics", "errors", "ota", "reboot", "rollback",
    "ethernet_recovery", "rs232_recovery", "rs232_capture",
    "aelt_full_io", "ota_stream", "monitor_explore"
  ]
}
```

Die Legacy-Felder `device` und `version` bleiben zum bisherigen ETA-Client kompatibel.

### 9.2 Lese-Endpunkte

| GET-Pfad | Ergebnis |
| --- | --- |
| `/api/info` | Geräteidentität und Fähigkeiten |
| `/api/status` | Messwerte, Rohwerte, Alter, Verbindungszustand, Fehlerzusammenfassung |
| `/api/diagnostics` | Gateway-, Ethernet- und RS232-Diagnose |
| `/api/errors` | Persistentes IM-Fehlerarchiv |
| `/api/config` | Lesbare Gateway-Konfiguration; kein zugehöriges POST |
| `/api/io` | Monitorwerte mit Index, Rohwert, Wert und Alter |
| `/api/io/catalog` | JSON-Array des 68 Einträge umfassenden Monitor-Katalogs |
| `/api/io/di`, `/api/io/ai`, `/api/io/do`, `/api/io/ao` | Nach digitalen/analogen Ein- und Ausgängen gefiltertes IO-Objekt |
| `/api/update/status`, `/api/update/events` | OTA-Slotzustand bzw. Ereignisprotokoll |
| `/api/capture/status`, `/api/capture/stats` | RS232-Aufzeichnungsstatus (beide liefern dasselbe Statusobjekt) |
| `/api/capture/data?after=<cursor>` | RX/TX-Rohdaten, seitenweise |
| `/api/explore/status` | Zustand und Messwerte des Explorationsmodus |

### 9.3 Live-Messwerte und Datenalter

Auszug aus `/api/status` (nur beispielhafte Signale; tatsächlich 68 Schlüssel unter `values` und `value_age_ms`):

```json
{
  "version": "0.4.7",
  "ip": "192.0.2.20",
  "ethernet_connected": true,
  "eta_connected": true,
  "eta_age_ms": 1200,
  "uptime_s": 3600,
  "values": {
    "boiler_temperature": 65.3,
    "negative_supply_voltage": -12.0,
    "fault_signal": 1
  },
  "raw": {
    "boiler_temperature": 653,
    "negative_supply_voltage": 64336,
    "fault_signal": 1
  },
  "value_age_ms": {
    "boiler_temperature": 1200,
    "negative_supply_voltage": 18000,
    "fault_signal": 1200
  },
  "errors": {
    "count": 0,
    "last": null,
    "age_ms": null,
    "persisted": true
  },
  "system": {
    "ip": "192.0.2.20",
    "firmware": "0.4.7",
    "free_mem": 128656,
    "ethernet": {"connected": true}
  }
}
```

- `values`: nach bekanntem Datentyp und Skalierung umgerechnete Messwerte. Ist eine Skalierung nicht bekannt, kann der Wert dem Rohwert entsprechen; das ist keine freigegebene physikalische Einheit.
- `raw`: 16-Bit-Rohwerte (0–65535) für aktuell frische Signale. Nicht frische oder fehlende Schlüssel können ganz fehlen.
- `value_age_ms`: individuelles Alter pro Signal oder `null`, wenn noch nicht erfasst. Der Monitor rotiert zusätzliche Signale in Batches; nicht alle Werte stammen aus demselben Zeitpunkt.
- `eta_age_ms`: Alter des letzten gültigen Monitorwerts oder `null`.
- `eta_connected`: Gültigkeit der aktuellen normalen RS232-Monitorverbindung, nicht gleichbedeutend mit Ethernet-Verfügbarkeit.
- Bei alten, fehlenden oder nicht auswertbaren Messwerten sind `null` bzw. unbekannt zu behandeln, nicht 0. Home Assistant unterdrückt Livewerte bei `eta_connected != true`, auch wenn ein Rohwert noch vorhanden ist.

Fixe Signale (z. B. zentrale Temperaturen) werden häufiger erfasst. Das Frischelimit ist abhängig von der konfigurierten Monitorperiode, für rotierende Signale zusätzlich vom Batch-Zyklus. Nach dem Start benötigt der komplette Katalog mehrere Batches; eine konkrete vollständige Anlaufzeit ist nicht garantiert.

### 9.4 IO-Katalog und Interpretation

`/api/io/catalog` gibt ein Array aus. Die Einträge enthalten `index`, `key`, `name`, `category` (DI/AI/DO/AO), `status`, `scale`, `datatype`, `unit`, `decode_status` und optional `note`.

`/api/io` und die Gruppenendpunkte geben ein Objekt mit `profile`, `batch`, `batches`, `dwell_ms` und `values` zurück. Die Werte sind Objekte der Form `{"index": 17, "raw": 2400, "age_ms": 1500, "value": 24.0}`.

Maßgeblich sind der tatsächlich ausgelieferte [Monitor-Katalog](https://github.com/1waze/home-assistant-pico-rest/blob/feature/eta-gateway/firmware/eta_gateway/monitor_catalog.json) und der Laufzeitendpunkt. Kandidaten und nur korrelierte Bedeutungen dürfen nicht als endgültig bestätigte Signale interpretiert werden.

- `fault_signal` ist negiert: 0 = Störung, 1 = keine Störung. Andere oder fehlende Werte = unbekannt.
- Die beobachteten analog angesteuerten Heizkreis-Pumpen sind bei 0 % aus, bei 1–100 % angesteuert. Es handelt sich nicht um eine mechanische Rückmeldung.
- Der 3-Punkt-Mischer hat Auf/Halt/Zu; die Zu-Zuordnung bleibt in den abgeleiteten HA-Entitäten als Kandidat markiert.
- Entaschung und Reinigung bleiben vorläufig interpretiert; keine Sicherheits- oder Betriebsfreigabeentscheidung auf Basis unbestätigter Dekodierung.

### 9.5 Diagnose

`/api/diagnostics` umfasst u. a. `free_mem`, `rx_bytes`, `frames`, `parser_errors`, `bad_md`, `active_clients`, `parser_buffer`, `reset_cause`, `running`, `mc_requests`, `batch_switches`, `recovery_requests`, `watchdog`, `eta_outages` und `eta_recoveries`.

`network` enthält `connected`, `ip`, `listener`, `outages`, `recoveries` und `restarts`. Damit kann zwischen HTTP-/Ethernet-Erreichbarkeit, serieller ETA-Verbindung und Monitor-/Parserfehlern unterschieden werden. Watchdog und automatische Recovery sind Gateway-Funktionen, keine Heizungs-Sicherheitsüberwachung.

### 9.6 IM-Fehlerarchiv

`GET /api/errors` liefert die gleiche Zusammenfassung wie `status.errors` und zusätzlich `messages` mit den letzten bis zu 20 gespeicherten Meldungen.

| Feld | Bedeutung |
| --- | --- |
| `count` | Kumulativer Meldungszähler |
| `last` | Letzter Eintrag oder `null` |
| `messages` | Liste der gespeicherten Einträge |
| `persisted` | Status der lokalen Snapshot-Speicherung |
| `age_ms` | Alter der letzten Meldung seit Boot, sonst `null` |

Ein Eintrag enthält `id`, `message`, `raw_hex` und `ticks_ms`. IM-Bytes werden direkt auf entsprechende Unicode-Codepunkte abgebildet (ISO-8859-1-artige Dekodierung, z. B. 0xFC → ü). JSON-Escapes wie `\u00fc` und der dekodierte Buchstabe sind in JSON gleichwertig. `raw_hex` bleibt erhalten. Der Zeittext stammt gegebenenfalls aus der Meldung selbst; `ticks_ms` ist keine Unix-Zeit.

Das Archiv wird in zwei wechselnden lokalen Snapshots gehalten; nach Neustart kann `age_ms` einer alten Meldung deshalb `null` sein. Archiv und aktueller Störungszustand sind getrennt: eine frühere Meldung bedeutet nicht automatisch, dass gegenwärtig eine Störung anliegt.

## 10. ETA – Gateway-Wartungs-API (alle POSTs Bearer-geschützt)

Die nachfolgenden Routen sind für den separaten OTA-Client und Protocol Explorer bestimmt, **nicht** für die normale Home-Assistant-Integration.

### 10.1 OTA-Slots und Update-Protokoll

| Methode | Pfad | Funktion |
| --- | --- | --- |
| GET | `/api/update/status` | Aktiver, laufender, vorheriger und vorgemerkter Slot, Trial-Zustand |
| GET | `/api/update/events` | Ereignisse des OTA-Managers als `{"events": [...]}` |
| POST | `/api/update` | Älterer JSON-Bundle-Upload (max. 48000 Byte) |
| POST | `/api/update/stream/begin` | Manifest für inaktiven Slot |
| POST | `/api/update/stream/block` | Binärer Block mit Datei und Offset |
| POST | `/api/update/stream/finish` | Dateigrößen und SHA-256 prüfen, Slot vormerken |
| POST | `/api/update/stream/abort` | Upload-Sitzung abbrechen |
| POST | `/api/reboot` | Gateway neu starten |
| POST | `/api/update/confirm` | Aktiven Trial bestätigen, bei Ablehnung HTTP 409 |
| POST | `/api/rollback` | Rückkehr zur vorherigen Gateway-Anwendung mit Neustart |

Der Status enthält `active`, `running`, `previous`, `pending`, `trial`, `trial_timeout_s` und `trial_remaining_s`. Ein stabiler Zustand bedeutet: `active == running`, kein vorgemerkter Slot, `trial: false`.

Die App besteht aus `app.py`, `eta_monitor.py`, `eta_protocol.py` und `rest_server.py`. Der bevorzugte Streaming-Pfad nutzt einen der drei Slots `slot_a`, `slot_b`, `slot_c`, der nicht dem aktiven oder vorherigen Slot entspricht. Das Manifest enthält für jede dieser vier Dateien `size` und `sha256` (max. 24576 Byte pro Datei). Die Blocks sind maximal 2048 Byte groß und verwenden `X-File` / `X-Offset`. Der Server prüft fortlaufenden Offset, Länge und SHA-256 vor der Vormerkung. Der ältere JSON-Bundle-Pfad wird weiterhin vom Client unterstützt.

Ablauf: stabile Ausgangslage → Upload in freien Slot → Vormerkung → Neustart im Trial → Prüfung von Version, RS232-/Ethernet-Verbindung und Parserstatus → Bestätigung → neuer aktiver Slot. Bei nicht bestätigtem Trial greift die vorhandene Boot-/Rollback-Mechanik; bei der Testanlage beträgt der Trial-Zeitraum 90 Sekunden. Gateway-Token, Konfiguration und Fehlerspeicher sind nicht Teil des App-Bundles.

Für das Update den mitgelieferten [OTA-Client](https://github.com/1waze/home-assistant-pico-rest/tree/feature/eta-gateway/firmware/eta_gateway) verwenden. Der Bootloader, OTA-Manager, Konfiguration und Token müssen bereits vorhanden sein. **Das Repository enthält kein vollständiges Gateway-Erstinstallations-Image.** Kein OTA während Capture oder Exploration; nicht manuell in den aktiven Slot kopieren.

### 10.2 RS232-Capture

| POST-Pfad | Funktion |
| --- | --- |
| `/api/capture/start` | JSON mit `mode` (active/passive) und `duration_s` (1–300; Standard 60) |
| `/api/capture/stop` | Aufzeichnung beenden |
| `/api/capture/clear` | Inaktiven Pufferspeicher leeren |

Die Aufzeichnung verwendet einen Ringpuffer mit 64 Datensätzen zu maximal 256 Byte. `GET /api/capture/data?after=<cursor>` liefert maximal acht Datensätze mit `seq`, `tick_ms`, `direction` und `hex`; Antwort enthält `session`, `first`, `next`, `cursor`, `lost` und `records`. Der Rückgabe-`cursor` ist für die nächste Abfrage zu nutzen; `lost` zeigt überschriebene Daten. `status` meldet u. a. `active`, `mode`, `session`, `overwritten` und `remaining_ms`.

Aktive Aufzeichnung protokolliert die normale Kommunikation; passive Aufzeichnung unterbricht das normale Monitor-Polling vorübergehend. Das Dashboard kann dadurch keine frischen Werte liefern.

### 10.3 Monitor-Explorer

| POST-Pfad | Funktion |
| --- | --- |
| `/api/explore/start` | Temporäre Monitorliste mit `indices`, `interval_s`, `duration_s` |
| `/api/explore/stop` | Beendigung anfordern |

Die Firmware unterstützt eine Liste mit 1–20 eindeutigen Integer-Indizes (0–65535), ein Intervall von 1–5 Sekunden und eine Dauer von 10–1800 Sekunden. Die Standardwerte sind 1 Sekunde und 120 Sekunden. Start liefert `{"queued": true}`; Status meldet `active`, `queued`, `session`, `indices`, `interval_s`, `remaining_ms` und `values` pro Index mit `raw` und `age_ms`. Stop liefert `{"stop_requested": true}`. Nach Beendigung startet der normale Monitor neu. Während der Exploration ist `eta_connected` im normalen Status ausdrücklich false; das ist kein bestätigter Heizungsfehler.

Die Exploration ist eine separate Monitorabfrage, kein Verfahren zum Verändern von Heizungsparametern. Sie ist nicht gleichzeitig mit Capture oder OTA zu betreiben; die Firmware validiert Startbedingungen und blockiert bestimmte widersprüchliche Aktionen.

## 11. Home-Assistant-Integration

### v0.5.2 stabil

Die Integration verwendet `/api/info` zur Erkennung, `/api/status` für das Polling und bei `config`-Capability zusätzlich `/api/config`. Konfigurations- und Wartungszugriffe sind geräteabhängig. Der Bearer-Token wird im Backend konfiguriert und nicht an die JavaScript-Karten durchgereicht.

### v0.6.0-rc.1: ETA

- Nur GET auf `/api/info`, `/api/status`, `/api/diagnostics` und `/api/errors`; keine Heizungssteuerungs-, Wartungs- oder OTA-POSTs aus der HA-Integration.
- Polling: ETA-Status 5 Sekunden, Diagnose und Archiv frühestens alle 30 Sekunden, Identitätsprüfung alle 60 Sekunden (Coordinator-Intervalle, keine harte Echtzeitgarantie).
- Unabhängig fehlgeschlagene Hilfsabfragen (Diagnose/Archiv) machen nicht automatisch alle Livewerte unverfügbar.
- 100 Sensoren und 5 Binärsensoren aus dem aktuellen Katalog, abgeleiteten Zuständen, Gateway-/Diagnose- und Fehlermetadaten. Die 105 Entitäten sind nicht mit 105 RS232-Messsignalen zu verwechseln.
- Optionale Migration von `hsz_eta` 0.3.5 bei identischer IP/physischem Gateway und vollständiger Sicherung. Erhalt der 105 Entitäts-IDs und Registry-UUIDs ist auf der Testanlage bestätigt; bei Konflikten wird nicht blind migriert. Details siehe [Migrationsanleitung](https://github.com/1waze/home-assistant-pico-rest/blob/feature/eta-gateway/docs/eta/README.md).
- Die Lovelace-Karte `custom:pico-rest-eta-card` wird automatisch als Frontend-Ressource registriert; ein eigenes Dashboard namens „ETA Heizung“ wird **nicht** automatisch erzeugt. Existierende Dashboards bleiben bei identischen IDs verwendbar; bei Neuinstallation wird das Dashboard manuell angelegt. [Beispiel-YAML](https://github.com/1waze/home-assistant-pico-rest/blob/feature/eta-gateway/docs/eta/card-example.yaml).

**In Entwicklung (nicht Teil von RC1):** Optionaler Dashboard-Installer für Neuinstallationen über die native HA-Lovelace-WebSocket-API; keine Änderung der Pico REST API v1. Siehe [ETA-Dokumentation](docs/eta/README.md).

### Geräteidentität und Frontend

Die Integration verwendet die Hardware-ID als Grundlage für Konfigurationseintrag, Geräte-Registry und Entitäts-Identität. Bei Änderung der IP/Hostname per Reconfigure wird die Hardware-ID überprüft. Bei Kommunikationsfehlern werden Coordinator-Entitäten nicht verfügbar; eine wiederhergestellte Verbindung ermöglicht erneute Aktualisierung.

Statische Frontend-Dateien werden seit v0.5.2 mit hash-basiertem Cache-Busting ausgeliefert:

```text
/pico_rest_static/<build-hash>/<javascript-datei>
```

## 12. Gerätespezifische Funktionen der ursprünglichen Geräte

| Gerät | Beispiele |
| --- | --- |
| Pool-Steuerung | Pumpe, Ventil, AUTO/MANUAL, Reinigungsmodus, Solltemperatur, Temperaturdifferenzen, Zeitplanung, Anomalieinformationen |
| LED-Steuerung | Farben, Effekte, Wochenplan, globale und tagesabhängige Konfiguration, Aufzugs-Overlay |
| Aufzugsmonitor | Fahrtrichtung, Stillstand, Eingangsplausibilität und GPIO-Diagnose |
| Sonnen-/Windmonitor | Wind, Böen, Helligkeit, Grenzwerte, Relaisausgänge |
| Pool-Sensorserver | Mehrere I²C-Sensoren, Distanz, Signalstärke, Temperatur, Sensoranzahl |

Die konkreten JSON-Felder und Konfigurationsmöglichkeiten hängen vom Firmwarestand und den Capabilities ab. Die [README](README.md) beschreibt verfügbare Home-Assistant-Karten und Funktionen.

## 13. Vorgaben für neue Pico-REST-Geräte

1. `GET /api/info` und `GET /api/status` als JSON-Objekte implementieren.
2. Stabile Hardware-ID aus `machine.unique_id()` und dauerhaften Gerätetyp festlegen.
3. `api_version: 1` verwenden, solange der Vertrag kompatibel bleibt.
4. Metadaten einschließlich `manufacturer: "HSZ-IT"`, Hardware, Firmware und Capabilities ausgeben.
5. Möglichst `system`-Block mit tatsächlich vorhandenen Systemdaten implementieren.
6. Nur bei WLAN das WLAN-Profil und einheitliche Qualitätsstufen verwenden; bei Ethernet passenden Ethernet-Status melden.
7. Leseabfragen ohne Token im geschützten LAN ermöglichen; zustandsverändernde POSTs mit Bearer schützen.
8. Zugangsdaten extern speichern; keine Fallback-Secrets, keine Secrets in REST-Antworten oder Logs.
9. OTA und Rollback nur anbieten, wenn das jeweilige Verfahren vollständig implementiert ist; externe Zugangs-/Konfigurationsdaten erhalten.
10. Vorhandene Sicherheits- und Hardware-Interlocks niemals durch REST umgehen.
11. Alte JSON-Felder möglichst erhalten; neue Felder ergänzen statt umbenennen. Legacy-Routen nur zur Kompatibilität weiterführen.
12. Bei unbekanntem Messwert `null` statt erfundener Daten ausgeben, Einheiten und Gültigkeit dokumentieren.

### Grundgerüst für /api/info (WLAN-Beispiel)

```python
def get_info():
    return {
        "api": "pico-rest",
        "api_version": 1,
        "device_id": get_device_id(),
        "device_type": DEVICE_TYPE,
        "device_name": DEVICE_NAME,
        "manufacturer": "HSZ-IT",
        "hardware": "Raspberry Pi Pico W",
        "firmware": VERSION,
        "auth": {"write": "bearer"},
        "security": {
            "secrets_external": True,
            "secrets_migration": False,
        },
        "capabilities": ["status", "reboot", "ota"],
    }
```

Das Beispiel setzt voraus, dass die genannten Fähigkeiten tatsächlich implementiert sind. Für ETA und andere Ethernet-Geräte werden Hardware, Netzwerkprofil und Wartungs-Capabilities entsprechend angepasst.

## 14. Teststand und Referenzen

- Pico REST API v1 bleibt unverändert als Protokollversion.
- Stabile HA-Integration: [v0.5.2](https://github.com/1waze/home-assistant-pico-rest/releases/tag/v0.5.2).
- ETA-Kandidat: [v0.6.0-rc.1](https://github.com/1waze/home-assistant-pico-rest/tree/feature/eta-gateway), Gateway 0.4.7 RC1, Protocol Explorer 0.3.8.
- 21.–22.12.2026: 68/68 gültige Monitorsignale nach Gateway-OTA, 105/105 identische Entitäts-IDs und Registry-UUIDs bei Migration, Dashboard, historische Messdaten und Fehlerarchiv bestätigt, 24 Stunden störungsfreier Betrieb und HA-Neustart. RC1-Update erfolgreich.
- Noch offen: vollständiger Gateway-Erstinstallationspfad, Backup-Rollback, erneute Ende-zu-Ende-Push-Prüfung, vollständige Regression der ursprünglichen fünf Gerätetypen und RC-Dauerbetrieb.

Weitere Dokumentation:
- [Projektübersicht und Installation](README.md)
- [Historische API-Konventionen der ursprünglichen Geräte](docs/pico-rest-api-v1.md)
- [ETA-Installation, Migration und Testplan](https://github.com/1waze/home-assistant-pico-rest/blob/feature/eta-gateway/docs/eta/README.md)
- [ETA-Gateway-Firmware und OTA-Client](https://github.com/1waze/home-assistant-pico-rest/tree/feature/eta-gateway/firmware/eta_gateway)
- [Protocol Explorer](https://github.com/1waze/home-assistant-pico-rest/tree/feature/eta-gateway/tools/eta_protocol_explorer)
- [Changelog](CHANGELOG.md)
