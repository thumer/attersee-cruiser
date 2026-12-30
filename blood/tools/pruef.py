"""Pruefstand: steuert ein eigenes Edge ueber das DevTools-Protokoll. Braucht websocket-client."""
import json, subprocess, tempfile, time, urllib.request, base64, sys, os, shutil
import websocket
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
class Seite:
    def __init__(s, w=1600, h=900, dpr=1, port=9333, mobil=False):
        s.prof = tempfile.mkdtemp(prefix='pruef'); s.port = port
        s.p = subprocess.Popen([EDGE, '--headless=new', f'--remote-debugging-port={port}', f'--user-data-dir={s.prof}', '--no-first-run', '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio', '--autoplay-policy=no-user-gesture-required', '--remote-allow-origins=*', f'--window-size={w},{h}', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            try: t = json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json')); u = [q for q in t if q['type'] == 'page'][0]; break
            except Exception: time.sleep(.25)
        s.ws = websocket.create_connection(u['webSocketDebuggerUrl'], timeout=180); s.i = 0; s.log = []
        s.ruf('Runtime.enable'); s.ruf('Page.enable'); s.ruf('Log.enable')
        s.ruf('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=dpr, mobile=mobil)
    def ruf(s, m, **p):
        s.i += 1; s.ws.send(json.dumps({'id': s.i, 'method': m, 'params': p}))
        while True:
            a = json.loads(s.ws.recv())
            if a.get('id') == s.i:
                if 'error' in a: raise RuntimeError(a['error'])
                return a['result']
            if a.get('method') == 'Runtime.consoleAPICalled': s.log.append(' '.join(str(q.get('value', q.get('description', ''))) for q in a['params']['args']))
            if a.get('method') == 'Runtime.exceptionThrown': d = a['params']['exceptionDetails']; s.log.append('AUSNAHME '+d.get('exception', {}).get('description', d['text']))
            if a.get('method') == 'Log.entryAdded': s.log.append('LOG '+a['params']['entry']['text'][:400])
    def js(s, t):
        r = s.ruf('Runtime.evaluate', expression=t, awaitPromise=True, returnByValue=True)
        if 'exceptionDetails' in r: raise RuntimeError(r['exceptionDetails'].get('exception', {}).get('description', r['exceptionDetails']['text']))
        return r['result'].get('value')
    def auf(s, url, sek=90):
        s.log = []; s.ruf('Page.navigate', url=url); t = time.time()
        while time.time()-t < sek:
            time.sleep(.3)
            try:
                if s.js('!!window.bereit || !!window.absturz'): break
            except RuntimeError: pass
        s.lade = time.time()-t; return s.lade
    def foto(s, name, q=88):
        r = s.ruf('Page.captureScreenshot', format='jpeg', quality=q); open(name, 'wb').write(base64.b64decode(r['data'])); return name
    def zu(s):
        try: s.ruf('Browser.close')
        except Exception: pass
        time.sleep(.6); s.p.poll() is None and s.p.terminate(); time.sleep(.4); shutil.rmtree(s.prof, ignore_errors=True)
