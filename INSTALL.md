# Installation / Update

## v0.6.0-rc.1 – Release Candidate

Der Kandidat befindet sich auf dem Feature-Branch `feature/eta-gateway`.
Das letzte stabile Release bleibt v0.5.2.

### Update von Beta.3 nach erfolgreicher ETA-Migration

1. Vollständiges HA-Backup inklusive Recorder anlegen und gegebenenfalls
   externen Recorder separat sichern. Alte Sicherung von vor der Migration
   weiterhin behalten.
2. RC1-Paket vom Feature-Branch beziehen und nach erfolgreichem Download
   den Inhalt von `custom_components/pico_rest` in den vorhandenen Ordner
   `/config/custom_components/pico_rest` kopieren. Keine Konfigurationsdateien
   oder Registry-Einträge von Hand ändern.
3. Home Assistant neu starten.
4. Integration Pico REST auf Version `0.6.0-rc.1` prüfen; ETA-Gateway
   weiterhin mit Firmware 0.4.7 betreiben.
5. Die übernommene ETA-Instanz bleibt aktiv, die alte hsz_eta-Instanz deaktiviert.
   Keine neue Instanz erstellen und Migration nicht erneut durchführen.
6. Dashboard, 105 Entitäten, Entitäts-IDs/UUIDs, Historie und Fehlerarchiv
   erneut prüfen. Andere angeschlossene Pico-Geräte ebenfalls kontrollieren.

Für eine erstmalige Migration von hsz_eta 0.3.5 gelten die gesonderten
[ETA-Migrationshinweise](docs/eta/README.md), einschließlich Backup,
Vorabprüfung und Rückweg. Der vollständige Erstinstallationspfad für das
Gateway ist noch nicht freigegeben.

## Update auf v0.2.1

1. Home Assistant nicht zwingend vorher stoppen.
2. Den vorhandenen Ordner `/config/custom_components/pico_rest` durch den Ordner `custom_components/pico_rest` aus diesem Paket ersetzen.
3. Home Assistant neu starten.
4. Die bereits eingerichteten Pico-Geräte müssen nicht neu hinzugefügt werden.

Nach dem Neustart erscheinen bei Geräten mit `config`-Capability zusätzliche `number`, `select`, `switch` und `time` Entities. Bei Geräten mit `reboot`-Capability erscheint ein Neustart-Button.

Hinweis: Die alten read-only Sensoren bleiben bestehen; damit bleiben vorhandene Dashboards und Automationen kompatibel.
