<img src="app/icon-192.png" width="96" align="right" alt="">

# Attersee Cruiser

**Leinen los. Der See gehört dir.**

Mit dem Elektroboot über den echten Attersee, direkt im Browser. Gelände, Ufer, Orte und Wälder stammen aus amtlichen Geodaten, Wetter und Uhrzeit stellst du selbst ein. Los geht es rund 100 Meter neben der schwimmenden Bar vor Attersee am Attersee. Unterwegs sind Segelboote, Motorboote und Ruderboote. Auf dem Handy spielt es sich wie mit einem Controller, installiert läuft es auch ohne Netz.

![Fahrt am Westufer](app/vorschau.jpg)

## Steuerung

| | Handy (quer oder hoch) | PC | Gamepad |
|---|---|---|---|
| Lenken | linker Daumen, Stick entsteht dort, wo du tippst | A / D | linker Stick |
| Gas, Bremse | Tasten rechts | W / S | RT / LT |
| Tempomat | Gas doppelt antippen | | |
| Turbo | Blitz-Taste, lädt sich wieder auf | Leertaste | A |
| Umschauen | über das Bild wischen | Maus ziehen | rechter Stick |
| Ego- oder Verfolgersicht | Kamera | V | Y |
| Aus dem Getränkehalter trinken | Prost | C | Steuerkreuz oben |
| Aussteigen, einsteigen | Raus / Boot | E | B |
| Motor, Plane, Fender, Sonnenschutz, Wetter, Zeit | Menü | M, P, F, B | X, LB, RB |

## Als App installieren

- **iPhone:** in Safari öffnen, „Teilen“, „Zum Home-Bildschirm“.
- **Android, Windows, Mac:** auf dem Startbild „Als App installieren“ antippen.

Beim ersten Start werden rund 35 MB für den Betrieb ohne Netz gespeichert (am PC knapp 90 MB). Scharfe Uferbilder kommen dazu, sobald du an einem Ufer vorbeifährst. Nach einem Update wird nur geladen, was sich geändert hat.

## Entwickeln

Kein Bundler, keine Abhängigkeiten. `app/` ist die ganze Anwendung.

```
python tools/build.py
python tools/server.py
```

Dann `http://localhost:8124` öffnen. Nützliche Parameter: `?mobil` zeigt die Handy-Oberfläche am PC, `?sw` schaltet den Offline-Speicher lokal ein.

`tools/icon/icon.py` erzeugt alle Symbole aus `icon.svg`.

## Veröffentlichen

Einmalig richtet `tools/azure-einrichten.sh` die Web-App, das Deployer-Konto und die GitHub-Secrets ein. Danach gilt: Jeder Push auf `main` baut das Spiel und lädt es über GitHub Actions in eine Azure Static Web App (siehe `.github/workflows/deploy.yml`). Die Anmeldung läuft über OpenID Connect, es liegt kein Azure-Passwort im Repository.

## Quellen

- Gelände, Uferhöhen und Baumstandorte: © BEV, Bundesamt für Eich- und Vermessungswesen, ALS-Höhendaten (CC BY 4.0)
- Luftbild und Uferbilder: © [basemap.at](https://basemap.at) (CC BY 4.0)
- Ufer, Gebäude, Stege: © [OpenStreetMap](https://www.openstreetmap.org/copyright)-Mitwirkende (ODbL)
- Bäume und Sträucher: Modelle von [Poly Haven](https://polyhaven.com) (CC0)
- Grafik: [three.js](https://threejs.org) (MIT, siehe `app/lib/three-LICENSE.txt`)
- Spielfigur: [ICT-FaceKit](https://github.com/USC-ICT/ICT-FaceKit) (MIT, siehe `app/lib/ICT-FaceKit-LICENSE.txt`) für die Kopfform, Human Base Meshes von Blender Studio (CC0) für den Körper. Das Gesicht des Kapitäns ist mit Einverständnis nach einer echten Person gestaltet.

Ein privates Fanprojekt, ohne Verbindung zu einem Bootshersteller.
