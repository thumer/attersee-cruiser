<img src="app/icon-192.png" width="96" align="right" alt="">

# Attersee Real, die PC-Fassung

Dieser Ordner macht aus dem Browserspiel ein natives Windows-Spiel mit dem Ziel, dass man es von einem Foto kaum unterscheidet. Jedes Licht wird verfolgt wie in der Wirklichkeit: Direct3D 12, vollständiges Path Tracing und DLSS Ray Reconstruction. Der Spielablauf ist ein weiterentwickelter Stand des Blood-Kerns aus [`../blood`](../blood/README.md), er läuft hier in Wasmtime.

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
| `*.cs` | Fenster, Grafikkarte, Kern-Anbindung, Landschaft, Häuser, Bäume |
| `shader/` | Himmel und Wolken, Wellen, Path Tracer, Stoffe, Effekte, Kamera |
| `daten/` | Oberflächen, Kronenbilder, simuliertes T-Shirt |
| `ui/` | Bedienoberfläche über dem Bild |
| `werkzeug/` | Erzeugung der Daten |

**Modelle neu bauen** (Blender, je wenige Sekunden): `werkzeug/bar.py` (Sail-in-Bar), `gaeste.py` (Menschen auf Bar und Booten, Körper aus den Human Base Meshes, CC0) und `schwan.py` (Schwanenfamilie) schreiben je eine GLB, `tools/glb_tausch.py` setzt sie in `app/assets/orte.glb` ein. `haende.py` und danach `kragen.py` erneuern Haut und Hemdkragen der Spielfigur, `badegaeste.py` (mit `badeszene.py`) baut die Leute am Badeplatz samt Bewegungen, Griller und Liegen nach `daten/badegaeste.bin`, `tools/becher.py` die Chrombecher im Boot.

**Spielkern neu bauen** (nur nötig, wenn sich `spiel/` oder `klang/` ändern): `bash tools/bau.sh alles`, mit Blood 0.0.26 und LLVM 23 (`clang` und `wasm-ld`) im `PATH`. Die fertigen `.wasm`-Dateien liegen in `app/`.

Alle Befehle und Pfade gelten in diesem Ordner. [Steuerung und GTA-Modus](../README.md) sind in allen Fassungen gleich.

## Quellen

- Gelände, Uferhöhen und Baumstandorte: © BEV, Bundesamt für Eich- und Vermessungswesen, ALS-Höhendaten (CC BY 4.0)
- Luftbild und Uferbilder: © [basemap.at](https://basemap.at) (CC BY 4.0)
- Ufer, Gebäude, Stege, Straßen: © [OpenStreetMap](https://www.openstreetmap.org/copyright)-Mitwirkende (ODbL)
- Bäume, Sträucher und Oberflächen (Putz, Ziegel, Holz, Fels): [Poly Haven](https://polyhaven.com) (CC0)
- Grafik: eigener Renderer in Blood. Licht- und Materialformeln folgen [three.js](https://threejs.org) (MIT, siehe `app/lib/three-LICENSE.txt`)
- Spielfigur: [ICT-FaceKit](https://github.com/USC-ICT/ICT-FaceKit) (MIT, siehe `app/lib/ICT-FaceKit-LICENSE.txt`) für die Kopfform, Human Base Meshes von Blender Studio (CC0) für den Körper. Das Gesicht des Kapitäns ist mit Einverständnis nach einer echten Person gestaltet.

Ein privates Fanprojekt, ohne Verbindung zu einem Bootshersteller. Der GTA-Modus ist eine Parodie ohne Verbindung zu Rockstar Games.
