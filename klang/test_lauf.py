"""Fuehrt Messungen aus klang/test.js ohne Fenster aus: python klang/test_lauf.py "await effekte(8)" [weitere Ausdruecke]"""
import asyncio, functools, http.server, json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.request
import websockets
WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'

class Still(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.wasm': 'application/wasm'}
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store'); super().end_headers()

async def lauf(port, dp, ausdruecke):
    for _ in range(100):
        try:
            seiten = json.load(urllib.request.urlopen(f'http://127.0.0.1:{dp}/json')); break
        except OSError: time.sleep(.1)
    ws = next(s for s in seiten if s['type'] == 'page')['webSocketDebuggerUrl']
    async with websockets.connect(ws, max_size=None, ping_interval=None) as w:
        nr = 0
        async def ruf(m, **p):
            nonlocal nr
            nr += 1; meine = nr; await w.send(json.dumps({'id': meine, 'method': m, 'params': p}))
            while True:
                a = json.loads(await w.recv())
                if a.get('id') == meine: return a.get('result', a)
                if a.get('method') == 'Runtime.exceptionThrown': print('FEHLER', a['params']['exceptionDetails'].get('exception', {}).get('description'), file=sys.stderr)
        await ruf('Runtime.enable')
        await ruf('Page.navigate', url=f'http://127.0.0.1:{port}/klang/test.html')
        for _ in range(100):
            if (await ruf('Runtime.evaluate', expression='window.bereit === true'))['result'].get('value'): break
            await asyncio.sleep(.1)
        for a in ausdruecke:
            e = await ruf('Runtime.evaluate', expression=f'(async () => ({a}))()', awaitPromise=True, returnByValue=True, userGesture=True)
            if 'exceptionDetails' in e: print('FEHLER', e['exceptionDetails'].get('exception', {}).get('description'))
            else:
                v = e['result'].get('value')
                if isinstance(v, list) and v and isinstance(v[0], (dict, list)): print('\n'.join(json.dumps(x, ensure_ascii=False) for x in v))
                else: print(json.dumps(v, ensure_ascii=False))
            sys.stdout.flush()
        await ruf('Browser.close')

if __name__ == '__main__':
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Still, directory=WURZEL)); threading.Thread(target=s.serve_forever, daemon=True).start()
    tmp = tempfile.mkdtemp(prefix='klangtest-'); dp = 9300+os.getpid() % 600
    p = subprocess.Popen([EDGE, '--headless=new', f'--user-data-dir={tmp}', f'--remote-debugging-port={dp}', '--autoplay-policy=no-user-gesture-required', '--no-first-run', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try: asyncio.run(lauf(s.server_address[1], dp, sys.argv[1:]))
    finally:
        try: p.wait(5)
        except subprocess.TimeoutExpired: p.kill()
        time.sleep(.5); shutil.rmtree(tmp, ignore_errors=True)
