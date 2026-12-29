"""Netze aus einer zweiten GLB in ein Modellpaket uebernehmen: gleichnamige werden ersetzt, neue angehaengt, nicht mehr benutzte Daten fallen weg.
python tools/glb_tausch.py app/assets/orte.glb neu.glb"""
import json, struct, sys
def lies(p): d = open(p, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; return json.loads(d[20:20+n]), d[28+n:], len(d)
A, a, alt = lies(sys.argv[1]); B, b, _ = lies(sys.argv[2]); namen = [m['name'] for m in A['materials']]; ma = []
for m in B['materials']:
    n = m['name']
    if n in namen: A['materials'][namen.index(n)] = m
    else: A['materials'].append(m); namen.append(n)
    ma.append(namen.index(n))
va, aa = len(A['bufferViews']), len(A['accessors']); a += b'\0'*(-len(a) % 4)
for v in B['bufferViews']: A['bufferViews'].append(v | {'byteOffset': v.get('byteOffset', 0)+len(a), 'buffer': 0})
for x in B['accessors']: A['accessors'].append(x | {'bufferView': x['bufferView']+va})
a += b; knoten = {n['name']: n for n in A['nodes']}
for n in B['nodes']:
    if 'mesh' not in n: continue
    m = B['meshes'][n['mesh']]; m = {'name': n['name'], 'primitives': [{'attributes': {k: v+aa for k, v in p['attributes'].items()}, 'indices': p['indices']+aa, 'material': ma[p['material']]} for p in m['primitives']]}
    if n['name'] in knoten: A['meshes'][knoten[n['name']]['mesh']] = m; print('ersetzt', n['name'])
    else: A['meshes'].append(m); A['nodes'].append({'mesh': len(A['meshes'])-1, 'name': n['name']}); A['scenes'][A.get('scene', 0)]['nodes'].append(len(A['nodes'])-1); print('neu', n['name'])
# aufraeumen: nur benutzte Zugriffe, Puffer und Stoffe behalten
za = sorted({i for m in A['meshes'] for p in m['primitives'] for i in [*p['attributes'].values(), p['indices']]}); na = {x: i for i, x in enumerate(za)}; zv = sorted({A['accessors'][i]['bufferView'] for i in za}); nv = {x: i for i, x in enumerate(zv)}; zm = sorted({p['material'] for m in A['meshes'] for p in m['primitives']}); nm = {x: i for i, x in enumerate(zm)}
for m in A['meshes']:
    for p in m['primitives']: p['attributes'] = {k: na[v] for k, v in p['attributes'].items()}; p['indices'] = na[p['indices']]; p['material'] = nm[p['material']]
A['accessors'] = [A['accessors'][i] | {'bufferView': nv[A['accessors'][i]['bufferView']]} for i in za]; A['materials'] = [A['materials'][i] for i in zm]; teile, pos, V = [], 0, []
for i in zv: v = A['bufferViews'][i]; r = a[v.get('byteOffset', 0):v.get('byteOffset', 0)+v['byteLength']]; V.append(v | {'byteOffset': pos}); r += b'\0'*(-len(r) % 4); teile.append(r); pos += len(r)
A['bufferViews'] = V; q = b''.join(teile); A['buffers'] = [{'byteLength': len(q)}]; j = json.dumps(A, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4)
open(sys.argv[1], 'wb').write(struct.pack('<4sII', b'glTF', 2, 28+len(j)+len(q))+struct.pack('<I4s', len(j), b'JSON')+j+struct.pack('<I4s', len(q), b'BIN\0')+q); print('geschrieben', alt, '->', 28+len(j)+len(q), 'Stoffe', len(zm))
