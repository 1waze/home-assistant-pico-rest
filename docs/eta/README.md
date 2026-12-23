# ETA-Heizungsmonitor – v0.6.0-rc.1

**Release Candidate:** Firmware 0.4.7 RC1, HA Pico REST 0.6.0-rc.1,
Explorer 0.3.8. Der Kandidat enthält die unveränderte Beta.3-Migrationslogik.
Der Test auf einer ETA PE25 war erfolgreich; dies ist noch keine allgemeine
Produktionsfreigabe. Die bisherige Integration bleibt vorerst bestehen.

## Praxistest (21.–22.12.2026)

Getestet mit Home Assistant Core 2026.12.3, HAOS 18.5 und W5100S-EVB-Pico:
- Gateway 0.4.7 RC1: 68/68 gültige Monitorsignale nach dem OTA-Update.
- Beta.3-Migration: 105/105 Entitäten, identische Entity-IDs und Registry-UUIDs
  (Vergleich mit der vor der Migration gesicherten Liste).
- Vorhandenes Anlagen-Dashboard, historische Messdaten und Fehlerarchiv bestätigt.
- 24 Stunden störungsfreier Betrieb und HA-Neustart erfolgreich.
- GitHub CI für Beta.3 bestanden (Hassfest, HACS, Python/Ruff/ETA-Regressionen).

Nicht bestätigt: erneute Ende-zu-Ende-Push-Nachricht bei aktiver Störung,
vollständiger Rückweg aus Backup, alle fünf bestehenden Gerätetypen
(Pool-Geräte waren in Winterpause), vollständiger Gateway-Erstinstallationspfad.
Keinen echten Heizungsfehler für den Test provozieren.

Bei bereits erfolgreicher Beta.3-Migration: nur die
[Pico-REST-Integration aktualisieren](../../INSTALL.md), nicht erneut migrieren
und Gateway-Firmware unverändert lassen.

## Aufbau

- Firmware und OTA-Tool: [firmware/eta_gateway](../../firmware/eta_gateway).
- Desktop-Explorer: [tools/eta_protocol_explorer](../../tools/eta_protocol_explorer).
- Einzige HACS-Integration: `custom_components/pico_rest`.

Der Gateway-Typ ist `eta_gateway`, die Geräte-ID wird aus der Mikrocontroller-ID
gebildet und ist unabhängig von der IP. Die Firmware fragt die ETA-Steuerung
lesend ab. Die Diagnoseschnittstelle liefert Fehler und Rohwerte. Das
Ethernet-Gateway ist kein WLAN-Gerät.

## Optionales Dashboard (Entwicklungszweig, noch nicht in RC1)

Bei einer **Neuinstallation** eines ETA-Gateways kann im Einrichtungsdialog
„Dashboard ‚ETA Heizung‘ anbieten“ gewählt werden (standardmäßig aus).
Nach erfolgreichem Setup erscheint ein Link in den HA-Benachrichtigungen.
Dort das ETA-Gateway auswählen und **Dashboard erstellen** anklicken.
Die Erstellung verwendet die normale Lovelace-WebSocket-API im Browser
des angemeldeten Administrators. Sie erzeugt ein natives, bearbeitbares
Storage-Dashboard mit Titel **ETA Heizung**, Pfad `/eta-heizung`,
Feuer-Symbol und den Ansichten Anlagenübersicht, Betriebsanalyse,
Störungen (inklusive Archiv) und Diagnose. Die PE25-Anlagenübersicht ist
die mitgelieferte ETA-Karte; keine zusätzlichen HACS-Karten nötig.

Der Installer kann auch später unter `/pico-rest-eta-setup` aufgerufen werden.
Er liest die aktuellen IDs ausschließlich aus der Registry der gewählten
Pico-REST-Instanz; keine festen ID-Präfixe, keine Änderung von Entitäten
und kein Zugriff auf den Recorder. Fehlende/deaktivierte benötigte
Entitäten stoppen die Erstellung vor dem ersten Schreibzugriff.
Bei mehreren Gateways wird eines ausgewählt; dieser Installer erstellt
höchstens ein Dashboard mit dem vorgesehenen Titel/Pfad.
Ein bestehendes Dashboard mit demselben Namen oder Pfad wird niemals
überschrieben. Die Migration zeigt die Option nicht an. HA-Neustarts,
Integrationsupdates und das Löschen eines Dashboards lösen keine
erneute Erstellung aus. Spätere Änderungen (auch Umbenennungen von
Entitäten) können wie bei jedem nativen Dashboard im HA-Editor erfolgen.

Falls HA den Dashboard-Eintrag bereits angelegt hat, das Speichern des
Inhalts jedoch scheitert, bleibt der Eintrag bewusst bestehen.
Unter Einstellungen → Dashboards prüfen, gegebenenfalls den eindeutig
neu erzeugten leeren Eintrag manuell entfernen und den Installer wieder
aufrufen. Keine automatische Löschung. Die Einrichtung des Gateways
und die Datenhistorie sind davon unabhängig.

Vor einem Release: Erstinstallation mit Option aus/ein, tatsächliches
Speichern und Bearbeiten in HA, Konflikt mit Bestandsdashboard, HA-Reboot,
erneutes Anlegen nach Umbenennen von Entitäten sowie Benutzerrechte prüfen.

## Migration von hsz_eta 0.3.5 (mit Beta.3 erprobt, RC1 unverändert)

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
   werden; sie akzeptiert Gateway 0.4.7 jedoch erst nach Erweiterung der
   Versionsliste in der alten api.py (oder Rückkehr zur Firmware 0.4.6).
3. Gateway 0.4.7 über den bestehenden OTA-Weg installieren (siehe Firmware-README).
   Status, Fehler und RS232 prüfen. Nicht während einer Schnellmessung.
4. RC1 von Pico REST zunächst im Testsystem installieren. HA: Integration
   hinzufügen → Pico REST → dieselbe IPv4-Adresse, Port 80.
   Falls die alte Instanz gefunden wird, erscheint der Migrationsdialog.
   Bestätigen nur bei vorhandenem Backup und demselben physischen Gateway.
   Auswahl abbrechen, falls die Adresse geändert wurde oder die Instanz fehlt.
5. Die Migration startet nach erfolgreicher Statusabfrage und ETA-Verbindung:
   Sie verlangt die vollständigen 100 Sensoren und 5 Binärsensoren von
   hsz_eta 0.3.5. Passende gelöschte Einträge derselben Quellinstanz werden
   mit ihrer alten Unique-ID über die HA-Registry-API wiederhergestellt.
   Dabei werden ursprüngliche Entitäts-ID und Registry-UUID geprüft.
   Historische, nicht zum aktuellen Katalog gehörende gelöschte Einträge
   (z. B. alte raw_*-Signale) werden nicht übernommen.
   Die Entitäten werden vor dem Gerätewechsel vorübergehend vom Gerät gelöst,
   damit synchrone HA-Callbacks sie nicht löschen. Danach erfolgt die
   Übertragung von Geräte- und Entitätszuordnung. Bei gelöschten Einträgen
   fehlt die alte Gerätezuordnung; sie erhalten daher das eindeutig
   identifizierte ETA-Gerät. Ziel-ID, UUID und Anzahl werden geprüft.
   HA stellt die in gelöschten Einträgen vorhandenen Benutzermetadaten wieder
   her; automatische Entity-Metadaten werden beim Setup neu aufgebaut.
   Es findet keine Recorder-Manipulation statt. Gleiche Entitäts-/Statistik-IDs sind
   Voraussetzung für die Kontinuität; der Erhalt der Historie wurde auf der
   Testanlage bestätigt und ist bei jeder weiteren Anlage zu prüfen.
6. Alte Instanz weiterhin deaktiviert lassen. Entitäten, Historie, Dashboard,
   Automationen (auch Geräte-Trigger) und Push-Nachrichten prüfen. Für die neue
   Karte tatsächliche IDs aus HA in `card-example.yaml` übernehmen.
7. Keine Produktionsumstellung vor erfolgreichem Praxistest.

### Fehler und Rückweg

Bei Vorabkonflikten wird die Migration vor Registry-Änderungen abgebrochen.
Bei Wiederherstellungsfehlern bleiben bereits wiederhergestellte Quell-Einträge
bei hsz_eta, statt sie erneut zu löschen. Die genaue Ursache, weshalb die
105 Einträge bei Beta.2 teilweise aus der aktiven Registry verschwanden, ist
noch nicht abschließend geklärt. Bei Fehlern während des Umhängens versucht die Integration, die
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

### Wiederholung nach fehlgeschlagenem Beta.2-Versuch

Die alte Integration zunächst reaktivieren und das bisherige Dashboard sowie die
105 Entitäten prüfen. Bei Firmware 0.4.7 muss die alte Versionsliste angepasst sein.
Die fehlgeschlagene Pico-REST-ETA-Instanz deaktiviert lassen, RC1 installieren
und HA neu starten. Dann die alte Instanz deaktivieren (nicht löschen) und nur
die vorhandene Pico-REST-ETA-Instanz reaktivieren; keine zweite Instanz anlegen.
Vor Abschluss Identitäten und Historie überprüfen. Bei einem Fehler keine
weiteren Versuche ohne Log-Auswertung; bei teilweise übertragener Registry
das Backup nach obigem Verfahren wiederherstellen.

## Weiterer Testplan vor stabiler Freigabe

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
