"""Leistungsvergleich zweier Fassungen, gleiche Methode fuer beide.
   python tools/mess.py <url> <name> [mobil] [drossel] [takt]
Misst Ladezeit, uebertragene Bytes, freie Bildrate, Rechenzeit je Bild (rAF-Rueckruf) und Bildzeit samt GPU (readPixels)."""
import sys, time, json, tempfile, subprocess, statistics as st
import pruef
url, name = sys.argv[1:3]; mobil = 'mobil' in sys.argv; drossel = 6 if 'drossel' in sys.argv else 1
W, H = (844, 390) if mobil else (1920, 1080)
MESS = """(()=>{const o=requestAnimationFrame.bind(window);window.M={c:[],t:[],l:0,an:0};window.requestAnimationFrame=f=>o(t=>{const a=performance.now();f(t);const b=performance.now();if(M.an){M.c.push(b-a);if(M.l)M.t.push(a-M.l);}M.l=a;});})()"""
q = lambda a, p: sorted(a)[min(len(a)-1, int(len(a)*p))]
takt = 'takt' in sys.argv   # mit Bildtakt des Schirms statt entfesselt: zeigt echte Ruckler
FREI = [] if takt else ['--disable-gpu-vsync', '--disable-frame-rate-limit']
echt = subprocess.Popen
class Frei(echt):
    def __init__(s, a, **k): super().__init__(a[:1]+FREI+a[1:], **k)
pruef.subprocess.Popen = Frei
s = pruef.Seite(W, H, dpr=2 if mobil else 1, port=9400, mobil=mobil); s.ruf('Page.addScriptToEvaluateOnNewDocument', source=MESS)
arg = '?fest'+('&mobil' if mobil else ''); erg = {'name': name, 'lade': [], 'mb': 0}
for _ in range(1 if takt else 2): s.ruf('Network.clearBrowserCache'); erg['lade'].append(round(s.auf(url+arg), 2))
s.js("localStorage.setItem('gta-hilfe','1');localStorage.setItem('gta-gekapert','1');0"); s.auf(url+arg); time.sleep(4)
r = s.js("(()=>{const e=performance.getEntriesByType('resource');return [e.length,e.reduce((a,x)=>a+(x.encodedBodySize||0),0)]})()"); erg['dateien'], erg['mb'] = r[0], round(r[1]/1e6, 1)
if drossel > 1: s.ruf('Emulation.setCPUThrottlingRate', rate=drossel)
def lauf(szene, sek=5):
    s.js('M.c=[];M.t=[];M.l=0;M.an=1;0'); time.sleep(sek); s.js('M.an=0;0'); c, t = s.js('[M.c,M.t]')
    e = {'fps': round(1000/st.mean(t)), 'bild_p99': round(q(t, .99), 1), 'cpu_p50': round(q(c, .5), 2), 'cpu_p95': round(q(c, .95), 2), 'cpu_max': round(max(c), 1), 'ruckler': sum(x > 2.2*st.median(t) for x in t), 'bilder': len(t)}
    if drossel == 1 and not takt: e['mit_gpu'] = round(min(s.js('messen(60)') for _ in range(4)), 2)
    erg[szene] = e
ev = lambda k, a: s.ruf('Input.dispatchKeyEvent', type='keyDown' if a else 'keyUp', code=k, key=k)
s.js("document.getElementById('los').click();0"); time.sleep(2.5); lauf('bar'); ev('KeyW', 1); time.sleep(3); lauf('fahrt'); ev('KeyW', 0)
s.auf(url+arg); time.sleep(2); s.js("document.getElementById('m_gta').click();document.getElementById('los').click();0"); time.sleep(5); lauf('gta')
erg['groesse'] = s.js("[document.querySelector('canvas').width,document.querySelector('canvas').height]"); erg['mem_mb'] = s.js("Math.round(performance.memory.usedJSHeapSize/1e6)"); erg['wasm_mb'] = s.js("window.spiel&&spiel.W?Math.round(spiel.W.memory.buffer.byteLength/1e6):0")
erg['fehler'] = s.js('String(window.absturz||"")'); s.zu(); print(json.dumps(erg, ensure_ascii=False))
