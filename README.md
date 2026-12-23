# Home Assistant Pico REST

Benutzerdefinierte Home-Assistant-Integration für Raspberry-Pi-Pico-Geräte mit **Pico REST API v1**. Eine gemeinsame Integration für lokale Sensoren, Steuerungen und Dashboards – über WLAN oder Ethernet, abhängig von der jeweiligen Hardware.

## Versionsstand

| Version | Status | Inhalt |
| --- | --- | --- |
| [v0.5.2](https://github.com/1waze/home-assistant-pico-rest/releases/tag/v0.5.2) | Stabiles Release | Pool-, LED-, Aufzugs-, Sonnen-/Wind- und Pool-Sensor-Geräte; Bearer-Authentifizierung für geschützte Schreibzugriffe |
| [v0.6.0-rc.1](https://github.com/1waze/home-assistant-pico-rest/tree/feature/eta-gateway) | Release Candidate, noch nicht in `main` übernommen | Zusätzlich ETA-Heizungsmonitor und Registry-Migration von `hsz_eta` 0.3.5 |

**Voraussetzung:** Home Assistant Core ab 2026.8.0 (gemäß HACS-Metadaten) und ein lokal erreichbares Gerät mit Pico REST API v1.

Für reguläre Installationen wird das stabile Release empfohlen. Die ETA-Erweiterung wird derzeit auf dem Branch [`feature/eta-gateway`](https://github.com/1waze/home-assistant-pico-rest/tree/feature/eta-gateway) erprobt. Der zugehörige [Pull Request #1](https://github.com/1waze/home-assistant-pico-rest/pull/1) dokumentiert den Freigabestand.

## Unterstützte Gerätetypen

| Gerätetyp | Funktion | Verfügbarkeit |
| --- | --- | --- |
| `pool_controller` | Pool- und Solarkollektor-Temperatur, Pumpen- und Ventilsteuerung, Betriebsmodi, Zeitplanung | Stabil |
| `led_controller` | LED-Beleuchtung, Farbe, Effekte, Helligkeit, Wochenplan, Sonnenuntergang und Aufzugs-Overlay | Stabil |
| `elevator_monitor` | Aufzugsstatus und GPIO-Diagnose | Stabil |
| `sun_wind_monitor` | Wind- und Helligkeitsmessung, konfigurierbare Grenzwerte | Stabil |
| `pool_sensor_monitor` | Sensoranzahl, Distanz-, Signalstärke- und Temperaturwerte je Sonde | Stabil |
| `eta_gateway` | ETA-Heizungsüberwachung, Messwerte, Aktoranzeigen, Diagnose und Fehlerarchiv | Nur RC1 |

Die konkreten Entitäten und Steuerfunktionen werden durch den Gerätetyp und die vom Gerät gemeldeten `capabilities` bestimmt. Schreibende Entitäten setzen die entsprechende Gerätefunktion voraus.

## Installation

### Stabile Version über HACS

1. HACS öffnen und das Repository `1waze/home-assistant-pico-rest` als benutzerdefiniertes Repository der Kategorie **Integration** hinzufügen.
2. **Pico REST** installieren; das stabile Release wählen.
3. Home Assistant neu starten.
4. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach Pico REST suchen.
5. IP-Adresse oder Hostname und HTTP-Port (Standard: 80) des Pico-Geräts angeben.
6. Bei Geräten mit Bearer-geschützten Schreibzugriffen den API-Token eingeben, wenn der Dialog ihn anfordert.

### Manuelle Installation / Update

- Vor Änderungen eine Home-Assistant-Sicherung erstellen.
- Den Inhalt von `custom_components/pico_rest` aus der gewünschten Version nach `/config/custom_components/pico_rest` kopieren.
- Home Assistant neu starten.
- Bereits eingerichtete Pico-Geräte müssen bei einem normalen Update nicht erneut hinzugefügt werden.

Für ETA gilt der separate [Installations- und Migrationsleitfaden](https://github.com/1waze/home-assistant-pico-rest/blob/feature/eta-gateway/docs/eta/README.md). Bereits erfolgreich migrierte Beta.3-Installationen werden nur auf RC1 aktualisiert, ohne erneute Migration und ohne Gateway-Firmwareupdate.

## Funktionen und Dashboards

Die mitgelieferten Lovelace-Karten werden von der Integration automatisch registriert. Die normale Home-Assistant-Entitätenansicht kann unabhängig davon verwendet werden.

### Poolsteuerung

- Automatik-/Manuellbetrieb, Reinigungsmodus, Solltemperatur
- Temperaturdifferenzen für Ein- und Ausschalten
- Pumpenlaufzeiten sowie manueller Pumpen- und Ventilbetrieb im manuellen Modus
- Live-Status, Diagnose und Temperaturverlauf

```yaml
type: custom:pico-rest-pool-card
title: Poolsteuerung
hours_to_show: 8
```

### LED-Steuerung

- Helligkeit, Farben, Effekte, Effektgeschwindigkeit, Intensität und Verzögerung
- Wochenplan mit Ein-/Ausschaltzeiten und Effekten pro Wochentag
- Freie RGB-Farbauswahl für Wochentage sowie beide Farben des `two_color`-Effekts
- Sonnenuntergang, Standort, Zeitzone, Aufzugs-Overlay und Hardware-/Legacy-Parameter
- Eigenes Panel **Pico REST Farben**

Wochentagskarte:

```yaml
type: custom:pico-rest-day-card
day: 1
title: Dienstag
```

Globale LED-Konfiguration:

```yaml
type: custom:pico-rest-led-config-card
title: Globale LED-Konfiguration
```

`day` verwendet 0 = Montag bis 6 = Sonntag. Bei mehreren LED-Controllern kann bei beiden Karten zusätzlich `device_name` oder `entry_id` angegeben werden. Im getesteten Sections-Layout belegt die Wochentagskarte neun Grid-Spalten, die globale Karte 18. Bestehende lesende Wochenplan-Sensoren bleiben aus Kompatibilitätsgründen erhalten.

### Sonnen-/Wind-, Aufzugs- und Pool-Sensor-Monitoring

- Sonnen-/Windmonitor: Wind, Helligkeit, Wind-, Böen- und Helligkeits-Grenzwerte
- Aufzugsmonitor: Bewegungsstatus, GPIO-Zustände und Diagnosewerte
- Pool-Sensor-Monitor: separate Messwerte pro erkannter Sonde

### ETA-Heizungsüberwachung (nur v0.6.0 RC1)

Ein W5100S-EVB-Pico mit Ethernet verbindet die ältere ETA-Steuerung über RS232 mit Home Assistant. Die Heizungsanbindung arbeitet **lesend** und verändert keine Heizungsparameter.

- 68 Monitorwerte mit Rohwerten, Betriebszuständen und Diagnose
- Native Anlagenübersicht (`custom:pico-rest-eta-card`) mit Pumpen-, Mischer- und Kesselanzeigen
- Störungsbanner, Fehlertexte und Fehlerarchiv
- Bestehende Home-Assistant-Verläufe können bei erhaltener Entitätsidentität weiterverwendet werden
- Gateway-Wartung und OTA über die separate, authentifizierte Gateway-Schnittstelle

**In Entwicklung (nicht Teil von RC1):** Optionaler [Dashboard-Installer](docs/eta/README.md) für Neuinstallationen. Nach Bestätigung erzeugt er ein bearbeitbares „ETA Heizung“-Dashboard mit den tatsächlichen Entity-IDs. Bestehende Dashboards werden nicht geändert.

**Praxistest:** Auf einer ETA PE25 mit Gateway-Firmware 0.4.7 RC1 und Home Assistant Core 2026.12.3 wurden 105 vorhandene Entitäts-IDs und Registry-UUIDs unverändert von `hsz_eta` 0.3.5 übernommen. Das bisherige Dashboard, historische Messdaten, das Fehlerarchiv, ein 24-Stunden-Dauerbetrieb und ein HA-Neustart wurden erfolgreich überprüft. Das anschließende Update auf RC1 war ebenfalls erfolgreich.

Die Anzeigen geben Ansteuerungen wieder, keine mechanische Rückmeldung. Entaschung und Reinigung enthalten noch vorläufige Interpretationen. Die Integration ersetzt weder das Bedienteil noch eine Sicherheitsüberwachung.

- [ETA-Installation, Migration und Teststand](https://github.com/1waze/home-assistant-pico-rest/blob/feature/eta-gateway/docs/eta/README.md)
- [Beispielkonfiguration der ETA-Karte](https://github.com/1waze/home-assistant-pico-rest/blob/feature/eta-gateway/docs/eta/card-example.yaml)
- [Gateway-Firmware 0.4.7](https://github.com/1waze/home-assistant-pico-rest/tree/feature/eta-gateway/firmware/eta_gateway)
- [Protocol Explorer 0.3.8](https://github.com/1waze/home-assistant-pico-rest/tree/feature/eta-gateway/tools/eta_protocol_explorer)

Der vollständige Gateway-Erstinstallationspfad, Backup-Rollback, weitere Regressionen der bisherigen Gerätetypen (Pool-Geräte in Winterpause) und ein erneuter Push-Test sind vor der stabilen Freigabe noch offen.

## Geräteidentität, Verfügbarkeit und Sicherheit

- Die stabile `device_id` identifiziert das physische Gerät unabhängig von IP-Adresse und Hostname.
- Eine IP-Änderung kann über **Neu konfigurieren** vorgenommen werden, ohne das Gerät neu anzulegen.
- Bei Kommunikationsausfall werden coordinator-basierte Entitäten als nicht verfügbar behandelt; nach Wiederherstellung der Verbindung werden sie erneut aktualisiert.
- Für Geräte mit passenden Wartungs-Capabilities sind Neustart- und Firmware-Rollback-Buttons vorhanden. Rollback ist standardmäßig deaktiviert. ETA ist davon ausgenommen und nutzt den separaten Gateway-Wartungsweg.
- Seit v0.5.2 unterstützt die Integration Bearer-Token für geschützte Schreibzugriffe; ältere Firmware ohne Authentifizierung bleibt kompatibel.
- Die Geräte verwenden lokales HTTP; ein Bearer-Token verschlüsselt den Netzwerkverkehr nicht. Betrieb nur in einem vertrauenswürdigen bzw. isolierten Netzwerk, keine direkte Internetfreigabe. Tokens und `secrets.py` niemals veröffentlichen.
- OTA-Updates werden nicht direkt aus Home Assistant ausgelöst.

## Technische Dokumentation und Entwicklung

- [Pico REST API v1 – technische Referenz](PICO_REST_API_v1.md)
- [API-Konventionen der ursprünglichen fünf Gerätetypen](docs/pico-rest-api-v1.md)
- [Änderungshistorie](CHANGELOG.md)
- [Beitragsrichtlinien](CONTRIBUTING.md)
- [Sicherheitshinweise](SECURITY.md)

Für die ETA-spezifischen Erweiterungen gelten die oben verlinkten Firmware- und Migrationshinweise auf dem Feature-Branch.

Die Integration wird mit GitHub Actions (Hassfest, HACS und Ruff) validiert. Lokale Prüfungen mit Python 3.13:

```bash
python -m compileall -q custom_components tests
ruff check custom_components tests
```

Auf dem ETA-Feature-Branch zusätzlich:

```bash
python -m unittest discover -s tests -p "test_eta_*.py"
```

Versionen folgen Semantic Versioning. Stabile Releases erhalten Git-Tags im Format `vX.Y.Z`; Release Candidates werden ausdrücklich als Vorabversionen gekennzeichnet.

## Lizenz

Siehe [LICENSE](LICENSE).
