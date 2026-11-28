"""Desenha o UV do modelo por cima da textura e lista as regiões (ilhas grandes) em pixels.
Uso: ugc.sh blender uv_map.py --in modelo.fbx --tex textura.png --out mapa.png [--color 00ff4c]
Coordenadas impressas: pixels com origem no canto SUPERIOR esquerdo (igual a editores de imagem)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from ugc_common import *

a = args(lambda p: (
    p.add_argument("--in", dest="inp", required=True),
    p.add_argument("--tex", default=None, help="sem textura usa fundo cinza 2048"),
    p.add_argument("--out", required=True),
    p.add_argument("--color", default="00ff4c"),
))
reset()
objs = import_any(a.inp)
if a.tex:
    _, t = load_pixels(a.tex)
else:
    t = np.full((2048, 2048, 4), 0.18, np.float32); t[..., 3] = 1
h, w = t.shape[:2]
col = np.array([int(a.color[i:i+2], 16) / 255 for i in (0, 2, 4)] + [1], np.float32)

for o in objs:
    me = o.data
    if not me.uv_layers:
        print(f"{o.name}: sem UV"); continue
    uv = me.uv_layers.active.data
    for p in me.polygons:
        idx = list(p.loop_indices)
        for i, j in zip(idx, idx[1:] + idx[:1]):
            u0, v0 = uv[i].uv; u1, v1 = uv[j].uv
            n = int(max(abs(u1 - u0) * w, abs(v1 - v0) * h)) + 2
            xs = np.clip((np.linspace(u0, u1, n) * (w - 1)).astype(int), 0, w - 1)
            ys = np.clip((np.linspace(v0, v1, n) * (h - 1)).astype(int), 0, h - 1)
            t[ys, xs] = col

    # ilhas (faces conectadas no UV)
    bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active
    parent = list(range(len(bm.faces)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for e in bm.edges:
        ls = e.link_loops
        if len(ls) == 2:
            l1, l2 = ls
            if (l1[uvl].uv - l2.link_loop_next[uvl].uv).length < 1e-5 and (l1.link_loop_next[uvl].uv - l2[uvl].uv).length < 1e-5:
                parent[find(l1.face.index)] = find(l2.face.index)
    groups = {}
    for f in bm.faces:
        groups.setdefault(find(f.index), []).append(f)
    lo3, hi3 = world_bbox([o]); size3 = hi3 - lo3
    info = []
    for fs in groups.values():
        us = [l[uvl].uv.x for f in fs for l in f.loops]; vs = [l[uvl].uv.y for f in fs for l in f.loops]
        c = sum((o.matrix_world @ f.calc_center_median() for f in fs), Vector()) / len(fs)
        rel = [(c[i] - lo3[i]) / max(size3[i], 1e-9) for i in range(3)]
        info.append((len(fs), int(min(us) * w), int((1 - max(vs)) * h), int(max(us) * w), int((1 - min(vs)) * h), rel))
    info.sort(key=lambda x: -x[0])
    tot = len(bm.faces)
    print(f"\n{o.name}: {tot} faces, {len(groups)} ilhas UV. Maiores ilhas (px x0,y0,x1,y1 | posição 3D relativa 0-1 x,y,z; z=altura):")
    for n, x0, y0, x1, y1, rel in info[:15]:
        print(f"  {n:5d} faces ({100*n/tot:4.1f}%)  px=({x0},{y0},{x1},{y1})  3D=({rel[0]:.2f},{rel[1]:.2f},{rel[2]:.2f})")
    small = sum(1 for x in info if x[0] <= 2)
    if small: print(f"  + {small} ilhas minúsculas (1-2 faces): costuras viram linhas, pinte passando da borda")
    bm.free()

save_pixels(t, a.out)
print(f"\nMapa salvo: {a.out}")
