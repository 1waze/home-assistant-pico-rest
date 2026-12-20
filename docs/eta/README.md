# ETA-Heizungsmonitor – v0.6.0-beta.1

**Entwicklungsfassung:** Firmware 0.4.7, HA Pico REST 0.6.0-beta.1, Explorer
0.3.8. Nicht auf der produktiven Anlage installieren, bevor der Testplan
abgeschlossen ist. Die bisherige Integration bleibt vorerst bestehen.

## Aufbau

- Firmware und OTA-Tool: [firmware/eta_gateway](../../firmware/eta_gateway).
- Desktop-Explorer: [tools/eta_protocol_explorer](../../tools/eta_protocol_explorer).
- Einzige HACS-Integration: `custom_components/pico_rest`.

Der Gateway-Typ ist `eta_gateway`, die Geräte-ID wird aus der Mikrocontroller-ID
gebildet und ist unabhängig von der IP. Die Firmware fragt die ETA-Steuerung
lesend ab. Die Diagnoseschnittstelle liefert Fehler und Rohwerte. Das
Ethernet-Gateway ist kein WLAN-Gerät.

## Migration (bewusst noch nicht automatisiert)

1. Vor dem Test ein vollständiges HA-Backup und einen Gateway-Konfigurationsbackup
   erstellen. Bei produktiven HA-Installationen auch Entitäts-IDs, Automationen,
   Dashboards sowie Recorder-/Statistikdaten sichern.
2. Wenn möglich auf einem separaten Testsystem testen. Vor Firmware 0.4.7 muss
   die bisherige `hsz_eta` 0.3.5 in ihrer Datei `api.py` zusätzlich die Version
   `"0.4.7"` in der expliziten Status-Allowlist akzeptieren, sonst wird sie offline.
   Es sind keine Änderungen ihrer Entitäten erforderlich.
3. Neue Firmware nur über das bestehende OTA-Bootsystem installieren, nicht
   während einer Schnellmessung. Vorhandene RS232- und Fehlerwerte prüfen.
4. Eine Testinstallation des Feature-Branches von Pico REST einrichten. In HA
   Integration hinzufügen → Pico REST → Gateway-Adresse (Port 80). Kein
   OTA-Token in HA eingeben; ETA erhält ausschließlich Sensorplattformen.
5. Alte und neue Entitäten vergleichen. HA erzeugt für den neuen Integrations-
   Domain neue IDs, auch bei gleicher Hardware. Die alte Integration NICHT löschen
   und Recorder-Daten nicht manipulieren. Automatisches Umhängen der Registry ist
   nicht implementiert; eine sichere Migration inklusive Historie und Automationen
   ist ein Freigabekriterium für den stabilen Release. Parallele Pollinglast auf
   einer produktiven Anlage möglichst vermeiden.
6. Neue Anlagenübersicht mit den tatsächlichen Entity-IDs konfigurieren, siehe
   `card-example.yaml`. Die bisherige Dashboard-Konfiguration bleibt bestehen.
7. Erst nach erfolgreichem Praxistest die produktive Konfiguration gezielt
   umstellen. Kein automatischer Umbau bisheriger Geräte oder Automationen.

## Testplan

- ETA online: Werte, Alter, RAW und 0/1-Fehlerlogik prüfen.
- RS232 unterbrochen: alle Livewerte unbekannt, Banner nie als „gesund“
  interpretieren. Ethernet-/HA-Ausfall ebenfalls testen.
- IM-Fehlertext inklusive Umlauten im Banner und Archiv prüfen. Altes,
  gespeichertes Fehlerereignis ist nicht automatisch ein aktuell aktiver Fehler.
- 3-Punkt-Mischer, Pumpenansteuerung und korrelierte Kesselaktoren mit Bedienteil
  vergleichen. Entaschung/Reinigung bleiben vorläufig; keine Aussage über
  mechanische Richtung bzw. endgültige Zuordnung.
- Andere fünf Gerätetypen, Konfiguration, Wartungsbuttons und Frontend testen.
- HACS, Hassfest, Ruff, JavaScript und tatsächliche HA-Laufzeit verifizieren.
- Vor Freigabe den vollständigen Bootloader-/Erstinstallationspfad ergänzen.

Die Karte zeigt Aktor-Ansteuerungen, keine mechanische Rückmeldung. Sie ist
keine Sicherheitsüberwachung und ersetzt nicht das Heizungsbedienteil.
