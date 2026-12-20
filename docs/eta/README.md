# ETA-Heizungsmonitor – v0.6.0-beta.2

**Entwicklungsfassung:** Firmware 0.4.7, HA Pico REST 0.6.0-beta.2, Explorer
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

## Migration von hsz_eta 0.3.5 (beta.2, noch nicht live getestet)

Das Verfahren nutzt Home Assistant Core ab 2026.8.0. Es ist ausschließlich für
den erstmaligen Wechsel von einer vorhandenen hsz_eta-0.3.5-Instanz an
derselben IPv4-Adresse (Port 80) vorgesehen. Keine Zusammenführung bereits
parallel angelegter Pico-REST-ETA-Entitäten. Die alte Integration kennt keine
Hardware-ID; die Zuordnung derselben physischen Anlage muss der Nutzer bestätigen.

1. Vollständiges HA-Backup inklusive Recorder-Datenbank und Gateway-Backup
   erstellen und Wiederherstellungsmöglichkeit prüfen. Bei externem Recorder
   auch dessen Datenbank separat sichern. Entitäts-IDs, Gerät, Automationen und
   aktuelle Statistiken dokumentieren. Beide Integrationen und alte Firmware
   für die Rückkehr aufbewahren.
2. HA-Integration hsz_eta 0.3.5 **deaktivieren, nicht löschen** (Einstellungen →
   Geräte & Dienste → Integration → Menü der Instanz → Deaktivieren). Warten,
   bis sie entladen ist. Die alte 0.3.5 muss bei diesem Ablauf nicht geändert
   werden; sie akzeptiert Gateway 0.4.7 jedoch nicht, falls sie wieder aktiviert wird.
3. Gateway 0.4.7 über den bestehenden OTA-Weg installieren (siehe Firmware-README).
   Status, Fehler und RS232 prüfen. Nicht während einer Schnellmessung.
4. Beta.2 von Pico REST zunächst im Testsystem installieren. HA: Integration
   hinzufügen → Pico REST → dieselbe IPv4-Adresse, Port 80.
   Falls die alte Instanz gefunden wird, erscheint der Migrationsdialog.
   Bestätigen nur bei vorhandenem Backup und demselben physischen Gateway.
   Auswahl abbrechen, falls die Adresse geändert wurde oder die Instanz fehlt.
5. Die Migration startet nach erfolgreicher Statusabfrage und ETA-Verbindung:
   Sie prüft alle vorhandenen Quell- und Ziel-Registry-Einträge auf Konflikte.
   Die vorhandenen Sensoren/Binärsensoren und das Gerät werden über die
   Home-Assistant-Registry-API umgehängt. Entitäts-IDs, Registry-UUIDs, manuelle
   Namen, Bereiche und Benutzer-Optionen werden nicht absichtlich verändert.
   Neue, bisher fehlende Signale werden normal erstellt. Es findet keine
   Recorder-Manipulation statt. Gleiche Entitäts-/Statistik-IDs sind
   Voraussetzung für die Kontinuität; diese muss im Praxistest verifiziert werden.
6. Alte Instanz weiterhin deaktiviert lassen. Entitäten, Historie, Dashboard,
   Automationen (auch Geräte-Trigger) und Push-Nachrichten prüfen. Für die neue
   Karte tatsächliche IDs aus HA in `card-example.yaml` übernehmen.
7. Keine Produktionsumstellung vor erfolgreichem Praxistest.

### Fehler und Rückweg

Bei Vorabkonflikten wird die Migration abgebrochen, ohne Quell-Entitäten zu
entfernen. Bei Fehlern während des Umhängens versucht die Integration, die
Registry-Übertragung rückgängig zu machen. Nicht erneut blind starten oder
vorhandene Entitäten löschen. Nach abgeschlossener Migration wird nicht erneut
migriert; bei später fehlgeschlagenem Setup bleiben die übertragenen Entitäten
dem neuen Eintrag zugeordnet. Fehler im HA-Protokoll prüfen.

Für einen **vollständigen Rollback nach der Migration**: HA-Backup von vor dem
Wechsel wiederherstellen (einschließlich der Recorder-Datenbank nach Bedarf;
Messwerte seit Backup können verloren gehen). Gateway 0.4.6 über den
bestehenden Rollback-Weg wiederherstellen oder mit der getesteten alten
Firmware/Integration-Kombination arbeiten. Die alte Integration erst dann
wieder aktivieren, wenn die Registry zurückgesetzt wurde. Nicht einfach
die neue Instanz löschen und die alte gleichzeitig aktivieren.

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
