"""app/ nach dist/ kopieren und die Dateiliste mit Pruefsummen in den Service Worker schreiben. Aufruf: python tools/build.py"""
import hashlib, json, pathlib, shutil, sys
W = pathlib.Path(__file__).resolve().parent.parent; A, D = W/'app', W/'dist'
NUR_PC = {'assets/boat.glb', 'data/height10.png', 'data/ortho_8k.jpg'}      # grosse PC-Dateien nicht aufs Handy vorladen
OHNE = {'sw.js', 'staticwebapp.config.json', 'vorschau.jpg'}
if D.exists(): shutil.rmtree(D)
shutil.copytree(A, D); liste = {}
for f in sorted(D.rglob('*')):
    p = f.relative_to(D).as_posix()
    if f.is_file() and p not in OHNE | NUR_PC and not p.endswith('.txt'): liste[p] = hashlib.sha256(f.read_bytes()).hexdigest()[:12]
s = (D/'sw.js').read_text(encoding='utf-8'); assert '{/*DATEIEN*/}' in s; (D/'sw.js').write_text(s.replace('{/*DATEIEN*/}', json.dumps(liste)), encoding='utf-8')
gross = sum((D/p).stat().st_size for p in liste)/1e6; ges = sum(f.stat().st_size for f in D.rglob('*') if f.is_file())/1e6
print(f'{len(liste)} Dateien, {gross:.1f} MB fuers Handy, {ges:.1f} MB gesamt')
if ges > 240: sys.exit('Zu gross fuer Azure Static Web Apps (250 MB)')
