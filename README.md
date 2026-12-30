<img src="app/icon-192.png" width="96" align="right" alt="">

# Attersee Cruiser

**Leinen los. Der See gehört dir.**

Mit dem Elektroboot über den echten Attersee, direkt im Browser. Gelände, Ufer, Orte und Wälder stammen aus amtlichen Geodaten, Wetter und Uhrzeit stellst du selbst ein. Den Startort wählst du im Hauptmenü, von der schwimmenden Bar vor Attersee über Schloss Litzlberg bis Unterach. Unterwegs sind 18 Bootsarten, vom Tretboot bis zum Ausflugsschiff. Wer sie rammt, sieht es am Rumpf. Auf dem Handy spielt es sich wie mit einem Controller, installiert läuft es auch ohne Netz.

![Fahrt am Westufer](app/vorschau.jpg)

## Drei Fassungen

| Ordner | Fassung | Technik |
|---|---|---|
| `app/` | die Webseite für Handy und PC | JavaScript, three.js |
| [`blood/`](blood/README.md) | dasselbe Spiel zum Vergleichen | Blood, WebAssembly |
| [`pc/`](pc/README.md) | Attersee Real, das Windows-Spiel | C#, Direct3D 12, Path Tracing |

Jeder Ordner ist für sich vollständig, samt eigenen Daten und Werkzeugen. Der Rest dieser Seite beschreibt die Webseite in `app/`.

## GTA-Modus: Grand Theft Attersee

Im Hauptmenü anklicken. Der See ist voller Verrückter in Haien, Badewannen, Maßkrügen und Leberkässemmeln, und einige werfen Mollis. Du auch.

![Boot entern](docs/gta.jpg)

- **Boote kapern:** nah heranfahren oder hinschwimmen, dann „Boot kapern“ (E). Der Fahrer geht baden. 18 Boote fahren sich unterschiedlich, das Piratenschiff feuert beim Hupen die Kanonen ab.
- **Fahndung:** Mit den Sternen kommt die Seepolizei. Abhängen, oder einen Krapfen finden.
- **Aufträge, Schanzen, Kisten:** Geld gibt es für Versenktes, Sprünge, knappes Vorbeifahren und erledigte Aufträge.
- **Radio:** fünf Sender, komplett im Browser komponiert und berechnet, keine fremde Musik.
- Und irgendwo da unten wohnt Atti.

## Steuerung

Im Spiel jederzeit nachzuschlagen: **F1** oder „Steuerung“ im Hauptmenü, am Handy unter „Menü“.

| | Handy (quer oder hoch) | PC | Gamepad |
|---|---|---|---|
| Lenken | linker Daumen, Stick entsteht dort, wo du tippst | A / D | linker Stick |
| Gas, Bremse | Tasten rechts | W / S | RT / LT |
| Tempomat | Gas doppelt antippen | | |
| Turbo | Blitz-Taste, lädt sich wieder auf | Leertaste | A |
| Umschauen | über das Bild wischen | Maus ziehen | rechter Stick |
| Ego- oder Verfolgersicht | Kamera | V | Y |
| Aus dem Getränkehalter trinken | Prost | C | Steuerkreuz oben |
| Aussteigen, einsteigen, Boot kapern | Raus / Boot / Kapern | E | B |
| Molli werfen (GTA) | Molli | Q | RB |
| Radio, Hupe (GTA) | Radio, Hupe | N, H | LB, rechter Stick drücken |
| Hauptmenü | Menü, dann „Zum Hauptmenü“ | Esc | Start |
| Motor, Plane, Fender, Sonnenschutz, Wetter, Zeit | Menü | M, P, F, B | X, LB, RB |

## Als App installieren

- **iPhone:** in Safari öffnen, „Teilen“, „Zum Home-Bildschirm“.
- **Android, Windows, Mac:** auf dem Startbild „Als App installieren“ antippen.

Beim ersten Start werden rund 45 MB für den Betrieb ohne Netz gespeichert (am PC rund 90 MB). Scharfe Uferbilder kommen dazu, sobald du an einem Ufer vorbeifährst. Nach einem Update wird nur geladen, was sich geändert hat.

## Entwickeln

Kein Bundler, keine Abhängigkeiten. `app/` ist die ganze Anwendung.

```
python tools/build.py
python tools/server.py
```

Dann `http://localhost:8124` öffnen. Nützliche Parameter: `?mobil` zeigt die Handy-Oberfläche am PC, `?sw` schaltet den Offline-Speicher lokal ein.

`tools/icon/icon.py` erzeugt alle Symbole aus `icon.svg`.

`tools/platz.py` packt den Badeplatz und die Badegäste (`app/data/platz.bin`, `app/data/leute.bin`) aus den Daten des PC-Spiels im Ordner `pc/`; gezeichnet werden sie von `app/platz.js`. Die Schwanenfamilie (`app/data/schwaene.bin`, `app/schwaene.js`) schreibt `pc/werkzeug/schwan.py` mit `LEICHT=<Datei>`.

## Veröffentlichen

Einmalig richtet `tools/azure-einrichten.sh` die Web-App, das Deployer-Konto und die GitHub-Secrets ein. Danach gilt: Jeder Push auf `main` baut das Spiel und lädt es über GitHub Actions in eine Azure Static Web App (siehe `.github/workflows/deploy.yml`). Änderungen, die nur `blood/` betreffen, lädt `deploy-blood.yml` in die zweite Web-App, `pc/` wird nicht veröffentlicht. Die Anmeldung läuft über OpenID Connect, es liegt kein Azure-Passwort im Repository.

## Quellen

- Gelände, Uferhöhen und Baumstandorte: © BEV, Bundesamt für Eich- und Vermessungswesen, ALS-Höhendaten (CC BY 4.0)
- Luftbild und Uferbilder: © [basemap.at](https://basemap.at) (CC BY 4.0)
- Ufer, Gebäude, Stege: © [OpenStreetMap](https://www.openstreetmap.org/copyright)-Mitwirkende (ODbL)
- Bäume, Sträucher und Oberflächen (Putz, Ziegel, Holz, Fels): [Poly Haven](https://polyhaven.com) (CC0)
- Grafik: [three.js](https://threejs.org) (MIT, siehe `app/lib/three-LICENSE.txt`)
- Spielfigur: [ICT-FaceKit](https://github.com/USC-ICT/ICT-FaceKit) (MIT, siehe `app/lib/ICT-FaceKit-LICENSE.txt`) für die Kopfform, Human Base Meshes von Blender Studio (CC0) für den Körper. Das Gesicht des Kapitäns ist mit Einverständnis nach einer echten Person gestaltet.

Ein privates Fanprojekt, ohne Verbindung zu einem Bootshersteller. Der GTA-Modus ist eine Parodie ohne Verbindung zu Rockstar Games.
