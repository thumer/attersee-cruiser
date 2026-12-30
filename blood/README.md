<img src="app/icon-192.png" width="96" align="right" alt="">

# Attersee Cruiser, Blood-Fassung

**Leinen los. Der See gehört dir.**

Dieser Ordner ist das ganze Spiel noch einmal, neu geschrieben in [Blood](https://blood-lang.org) und nach WebAssembly übersetzt: Spielablauf, Fahrphysik, Verkehr, GTA-Modus, Grafik und Klang. Kein three.js, kein Bundler. JavaScript ist nur noch eine dünne Schicht zum Browser (`app/wirt.js`). Das Original mit three.js liegt in [`../app`](../README.md).

Mit dem Elektroboot über den echten Attersee, direkt im Browser. Gelände, Ufer, Orte und Wälder stammen aus amtlichen Geodaten, Wetter und Uhrzeit stellst du selbst ein. Den Startort wählst du im Hauptmenü, von der schwimmenden Bar vor Attersee über Schloss Litzlberg bis Unterach. Unterwegs sind 18 Bootsarten, vom Tretboot bis zum Ausflugsschiff. Wer sie rammt, sieht es am Rumpf. Auf dem Handy spielt es sich wie mit einem Controller, installiert läuft es auch ohne Netz.

![Fahrt am Westufer](app/vorschau.jpg)

## Badeplatz

Gelände, Holzwand, Steinkorb, Stiegen und Hecke sind genau vermessen und begehbar. 13 Badegäste bewegen sich, am Griller raucht es, davor zieht eine Schwanenfamilie ihre Runde. Die Daten (`app/data/platz.bin`, `leute.bin`, `schwaene.bin`) sind dieselben wie in der JavaScript-Fassung, gezeichnet werden sie von `spiel/platz.blood`, `gaeste.blood` und `schwaene.blood`.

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

| Ordner | Inhalt |
|---|---|
| `spiel/` | das Spiel in Blood, wird zu `app/cruiser.wasm` |
| `klang/` | Geräusche und Radio in Blood, laufen im Audio-Faden, werden zu `app/klang.wasm` |
| `app/` | die fertige Anwendung. `wirt.js` reicht WebGL, Laden, Eingabe und Ton durch, `klang-werk.js` ist der Audio-Faden |
| `tools/` | Bauen, Server, Prüfstand |

Gebaut wird mit Blood 0.0.26 und LLVM 23 (`clang` und `wasm-ld`), beide müssen im `PATH` liegen. Alle Befehle gelten in diesem Ordner:

```
bash tools/bau.sh alles
python tools/build.py
python tools/server.py
```

Die gebauten `.wasm`-Dateien liegen im Repository, darum reicht zum Ausprobieren der Server. Dann `http://localhost:8124` öffnen. Nützliche Parameter: `?mobil` zeigt die Handy-Oberfläche am PC, `?sw` schaltet den Offline-Speicher lokal ein, `?fest` hält die Auflösung fest.

## Messen

`tools/mess.py` startet ein eigenes Edge und misst beide Fassungen mit derselben Methode:

```
python tools/mess.py http://localhost:8124/ blood takt
python tools/mess.py http://localhost:8124/ blood mobil drossel takt
```

## Veröffentlichen

Jeder Push auf `main`, der diesen Ordner ändert, lädt das Spiel in eine eigene Azure Static Web App (`.github/workflows/deploy-blood.yml`). Das Original bleibt davon unberührt.

## Quellen

- Gelände, Uferhöhen und Baumstandorte: © BEV, Bundesamt für Eich- und Vermessungswesen, ALS-Höhendaten (CC BY 4.0)
- Luftbild und Uferbilder: © [basemap.at](https://basemap.at) (CC BY 4.0)
- Ufer, Gebäude, Stege: © [OpenStreetMap](https://www.openstreetmap.org/copyright)-Mitwirkende (ODbL)
- Bäume, Sträucher und Oberflächen (Putz, Ziegel, Holz, Fels): [Poly Haven](https://polyhaven.com) (CC0)
- Grafik: eigener Renderer in Blood. Licht- und Materialformeln folgen [three.js](https://threejs.org) (MIT, siehe `app/lib/three-LICENSE.txt`)
- Spielfigur: [ICT-FaceKit](https://github.com/USC-ICT/ICT-FaceKit) (MIT, siehe `app/lib/ICT-FaceKit-LICENSE.txt`) für die Kopfform, Human Base Meshes von Blender Studio (CC0) für den Körper. Das Gesicht des Kapitäns ist mit Einverständnis nach einer echten Person gestaltet.

Ein privates Fanprojekt, ohne Verbindung zu einem Bootshersteller. Der GTA-Modus ist eine Parodie ohne Verbindung zu Rockstar Games.
