<img src="app/icon-192.png" width="96" align="right" alt="">

# Attersee Real, die PC-Fassung

Dieser Zweig (`hyperreal`) macht aus dem Browserspiel ein natives Windows-Spiel mit dem Ziel, dass man es von einem Foto kaum unterscheidet. Jedes Licht wird verfolgt wie in der Wirklichkeit: Direct3D 12, vollständiges Path Tracing und DLSS Ray Reconstruction. Der Spielablauf ist derselbe Blood-Kern wie auf `blood-wasm`, er läuft hier in Wasmtime.

![Boot vor Litzlberg](docs/pc_boot.jpg)
![Am Steuer](docs/pc_kapitaen.jpg)

**Starten:** `Attersee Real starten.cmd` doppelklicken. Beim ersten Mal wird das Spiel gebaut.

**Voraussetzungen:** Windows 11, NVIDIA GeForce RTX mit aktuellem Treiber (der Entrauscher steckt im Treiber und wird nicht mitgeliefert), rund 8 GB freier Grafikspeicher in 4K, WebView2 (in Windows 11 enthalten), zum Bauen das .NET SDK 11.

**Zusätzliche Tasten:** F11 oder Alt+Enter Vollbild, F3 Messwerte. „Bildqualität“ steht bei den Einstellungen, „Automatisch“ hält etwa 60 Bilder pro Sekunde.

**Gemessen** auf einer RTX 4090, Boot steht, Ausgabe in 4K, reine Rechenzeit der Grafikkarte in ms pro Bild:

| Stufe | gerechnet in | offener See | Badeplatz |
|---|---|---|---|
| 1, zwei Strahlen je Bildpunkt | 3840 × 2054 | 38,5 | 56,8 |
| 2 | 3840 × 2054 | 23,6 | 32,2 |
| 3 | 2560 × 1369 | 12,6 | 16,7 |
| 4 | 2259 × 1208 | 10,7 | 13,9 |
| 5 | 1920 × 1027 | 8,7 | 11,3 |
| 6 | 1280 × 685 | 5,8 | 7,1 |

Zu Fuß an Land sind es auf Stufe 4 auf der Wiese 10,3 und im Wald 11,9 ms. Gras, Blumen, Laub, Farne, Moos und Zweige stehen als echte Geometrie rund um die Kamera, höchstens 60 m weit; auf dem offenen See kosten sie nichts. Bäume in der Nähe sind voll belaubt, mit Blattform und Rinde je Art.

Am Badeplatz sind Leute: zwei Paare an den Tischen, einer am Griller, auf den Liegen, im Campingsessel, auf der Holzwand, am Holzpodest und im Wasser. Jeder hat eine eigene Bewegung (13 Leute, 19 Knochen, 12 Bilder je Sekunde, dazwischen weich gerechnet), wer nahe kommt, wird angeschaut. Das kostet dort rund 0,5 ms, weiter weg als 260 m nichts.

Gestreutes Licht rechnet Oberflächen nur mit ihrer mittleren Farbe, und schwache Strahlen enden zufällig früher, die übrigen zählen dafür mehr.

| Ordner | Inhalt |
|---|---|
| `pc/*.cs` | Fenster, Grafikkarte, Kern-Anbindung, Landschaft, Häuser, Bäume |
| `pc/shader/` | Himmel und Wolken, Wellen, Path Tracer, Stoffe, Effekte, Kamera |
| `pc/daten/` | Oberflächen, Kronenbilder, simuliertes T-Shirt |
| `pc/ui/` | Bedienoberfläche über dem Bild |
| `pc/werkzeug/` | Erzeugung der Daten |

**Modelle neu bauen** (Blender, je wenige Sekunden): `pc/werkzeug/bar.py` (Sail-in-Bar), `gaeste.py` (Menschen auf Bar und Booten, Körper aus den Human Base Meshes, CC0) und `schwan.py` (Schwanenfamilie) schreiben je eine GLB, `tools/glb_tausch.py` setzt sie in `app/assets/orte.glb` ein. `haende.py` und danach `kragen.py` erneuern Haut und Hemdkragen der Spielfigur, `badegaeste.py` (mit `badeszene.py`) baut die Leute am Badeplatz samt Bewegungen, Griller und Liegen nach `pc/daten/badegaeste.bin`, `tools/becher.py` die Chrombecher im Boot.

Alles Weitere zu Steuerung, GTA-Modus und Quellen gilt für beide Fassungen und steht unten.

---

# Attersee Cruiser, Blood-Fassung

**Leinen los. Der See gehört dir.**

Der Zweig `blood-wasm`, auf dem dieser hier aufbaut, ist das ganze Spiel noch einmal, neu geschrieben in [Blood](https://blood-lang.org) und nach WebAssembly übersetzt: Spielablauf, Fahrphysik, Verkehr, GTA-Modus, Grafik und Klang. Kein three.js, kein Bundler. JavaScript ist nur noch eine dünne Schicht zum Browser (`app/wirt.js`). Das Original mit three.js liegt auf `main`.

Mit dem Elektroboot über den echten Attersee, direkt im Browser. Gelände, Ufer, Orte und Wälder stammen aus amtlichen Geodaten, Wetter und Uhrzeit stellst du selbst ein. Den Startort wählst du im Hauptmenü, von der schwimmenden Bar vor Attersee über Schloss Litzlberg bis Unterach. Unterwegs sind 18 Bootsarten, vom Tretboot bis zum Ausflugsschiff. Wer sie rammt, sieht es am Rumpf. Auf dem Handy spielt es sich wie mit einem Controller, installiert läuft es auch ohne Netz.

![Fahrt am Westufer](app/vorschau.jpg)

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

Gebaut wird mit Blood 0.0.26 und LLVM 23 (`clang` und `wasm-ld`), beide müssen im `PATH` liegen:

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

Jeder Push auf `blood-wasm` lädt das Spiel in eine eigene Azure Static Web App (`.github/workflows/deploy-blood.yml`). Das Original auf `main` bleibt davon unberührt.

## Quellen

- Gelände, Uferhöhen und Baumstandorte: © BEV, Bundesamt für Eich- und Vermessungswesen, ALS-Höhendaten (CC BY 4.0)
- Luftbild und Uferbilder: © [basemap.at](https://basemap.at) (CC BY 4.0)
- Ufer, Gebäude, Stege, Straßen: © [OpenStreetMap](https://www.openstreetmap.org/copyright)-Mitwirkende (ODbL)
- Bäume, Sträucher und Oberflächen (Putz, Ziegel, Holz, Fels): [Poly Haven](https://polyhaven.com) (CC0)
- Grafik: eigener Renderer in Blood. Licht- und Materialformeln folgen [three.js](https://threejs.org) (MIT, siehe `app/lib/three-LICENSE.txt`)
- Spielfigur: [ICT-FaceKit](https://github.com/USC-ICT/ICT-FaceKit) (MIT, siehe `app/lib/ICT-FaceKit-LICENSE.txt`) für die Kopfform, Human Base Meshes von Blender Studio (CC0) für den Körper. Das Gesicht des Kapitäns ist mit Einverständnis nach einer echten Person gestaltet.

Ein privates Fanprojekt, ohne Verbindung zu einem Bootshersteller. Der GTA-Modus ist eine Parodie ohne Verbindung zu Rockstar Games.
