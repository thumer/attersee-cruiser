"""Lokaler Testserver ohne Zwischenspeicher: python tools/server.py [port] [ordner]"""
import sys, functools, http.server as h
class S(h.SimpleHTTPRequestHandler):
    extensions_map = {**h.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.webp': 'image/webp', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm'}
    def end_headers(self): self.send_header('Cache-Control', 'no-store'); super().end_headers()
    def log_message(self, *a): pass
h.ThreadingHTTPServer.request_queue_size = 128
h.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1]) if len(sys.argv) > 1 else 8124), functools.partial(S, directory=sys.argv[2] if len(sys.argv) > 2 else 'dist')).serve_forever()
