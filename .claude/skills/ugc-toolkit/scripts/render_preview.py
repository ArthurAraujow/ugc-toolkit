"""Renderiza uma folha de prévia (frente, trás, esquerda, direita, 3/4 e topo) como as de vitrine de UGC.
Uso: ugc.sh blender render_preview.py --in modelo.fbx [--tex textura.png] --out folha.png
        [--bg dark|light|#RRGGBB] [--size 512] [--samples 32] [--front -y|+y|-x|+x]
--front: de que lado do modelo fica a frente (padrão -y, a frente do Blender). Ajuste se a frente sair atrás.
Também salva cada vista separada (folha_front.png etc.)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
from ugc_common import *

a = args(lambda p: (
    p.add_argument("--in", dest="inp", required=True), p.add_argument("--tex", default=None),
    p.add_argument("--out", required=True), p.add_argument("--bg", default="dark"),
    p.add_argument("--size", type=int, default=512), p.add_argument("--samples", type=int, default=32),
    p.add_argument("--front", default="-y", choices=["-y", "+y", "-x", "+x"]),
))
reset()
objs = import_any(a.inp)
if a.tex:
    for o in objs: set_texture(o, a.tex)
lo, hi = world_bbox(objs); ctr = (lo + hi) / 2; rad = (hi - lo).length / 2

bg = {"dark": (0.035, 0.035, 0.04), "light": (0.85, 0.86, 0.88)}.get(a.bg)
if bg is None:
    hx = a.bg.lstrip("#"); bg = tuple(int(hx[i:i+2], 16) / 255 for i in (0, 2, 4))
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = a.samples
sc.render.resolution_x = sc.render.resolution_y = a.size
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.62, 0.66, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
def light(rot, e):
    ld = bpy.data.lights.new("L", "SUN"); ld.energy = e
    lo_ = bpy.data.objects.new("L", ld); sc.collection.objects.link(lo_); lo_.rotation_euler = rot
light((0.9, 0.0, -0.6), 3.0); light((1.2, 0.0, 2.6), 1.2); light((-2.4, 0.0, 0.3), 1.5)
cd = bpy.data.cameras.new("C"); cd.clip_start = rad * 0.01; cd.clip_end = rad * 100; cd.lens = 70
cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam

base = {"-y": 0, "+x": 90, "+y": 180, "-x": 270}[a.front]
views = [("FRENTE", 0, 8), ("TRÁS", 180, 8), ("ESQUERDA", 90, 8), ("DIREITA", 270, 8), ("3/4", 35, 22), ("TOPO", 0, 80)]
dist = rad / math.tan(math.atan(18 / cd.lens)) * 0.85
tiles = []
stem = os.path.splitext(a.out)[0]
for label, az, el in views:
    ang = math.radians(az + base); e = math.radians(el)
    d = Vector((math.sin(ang) * math.cos(e), -math.cos(ang) * math.cos(e), math.sin(e)))
    cam.location = ctr + d * dist
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
    path = f"{stem}_{label.replace('/', '-').replace('Á', 'A').lower()}.png"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    _, px = load_pixels(path)
    tiles.append(px)

# monta a folha 3x2 sobre o fundo
S = a.size; pad = S // 16
H = 2 * S + 3 * pad; W = 3 * S + 4 * pad
sheet = np.zeros((H, W, 4), np.float32); sheet[..., :3] = bg; sheet[..., 3] = 1
for i, px in enumerate(tiles):
    rr, cc = divmod(i, 3)
    y0 = H - (pad + (rr + 1) * S + rr * pad); x0 = pad + cc * (S + pad)
    al = px[..., 3:4]
    sheet[y0:y0 + S, x0:x0 + S, :3] = px[..., :3] * al + sheet[y0:y0 + S, x0:x0 + S, :3] * (1 - al)
save_pixels(sheet, a.out)
print(f"Folha salva: {a.out}  (ordem: {', '.join(v[0] for v in views)})")
