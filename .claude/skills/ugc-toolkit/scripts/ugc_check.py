"""Valida um modelo contra as regras de acessório rígido do Roblox.
Uso: ugc.sh blender ugc_check.py --in modelo.fbx [--type hat] [--scale normal] [--tex textura.png]
Saída: relatório com OK / AVISO / ERRO. Código de saída 1 se houver ERRO.
Tamanho: assume 1 unidade do Blender = 1 stud (convenção do ugc_prep.py)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from ugc_common import *

a = args(lambda p: (
    p.add_argument("--in", dest="inp", required=True),
    p.add_argument("--type", default=None, choices=list(LIMITS["normal"])),
    p.add_argument("--scale", default="normal", choices=list(LIMITS)),
    p.add_argument("--tex", default=None),
))
reset()
objs = import_any(a.inp)
res = []
def rep(level, msg): res.append((level, msg))

if not objs:
    rep("ERRO", "Nenhuma malha encontrada no arquivo")
else:
    rep("OK" if len(objs) == 1 else "ERRO", f"Malhas no arquivo: {len(objs)} (Roblox exige 1 malha única)")
    tris = sum(tri_count(o) for o in objs)
    rep("OK" if tris <= MAX_TRIS else "ERRO", f"Triângulos: {tris} / {MAX_TRIS}")
    if MAX_TRIS - 200 < tris <= MAX_TRIS:
        rep("AVISO", f"Sobram só {MAX_TRIS - tris} triângulos de folga")
    ngons = sum(1 for o in objs for p in o.data.polygons if len(p.vertices) > 4)
    rep("OK" if ngons == 0 else "AVISO", f"N-gons (5+ lados): {ngons}")
    nonman = loose = 0; zero_uv = oob = 0; nouv = 0
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data)
        nonman += sum(1 for e in bm.edges if not e.is_manifold)
        loose += sum(1 for v in bm.verts if not v.link_faces)
        uvl = bm.loops.layers.uv.active
        if uvl is None:
            nouv += 1
        else:
            for f in bm.faces:
                uvs = [l[uvl].uv for l in f.loops]
                area = abs(sum(uvs[i].x * uvs[i-1].y - uvs[i-1].x * uvs[i].y for i in range(len(uvs)))) / 2
                if area < 1e-9: zero_uv += 1
                if any(not (-0.001 <= u.x <= 1.001 and -0.001 <= u.y <= 1.001) for u in uvs): oob += 1
        bm.free()
    rep("OK" if nonman == 0 else "AVISO", f"Arestas abertas/não-manifold: {nonman} (Roblox pede malha fechada, sem buracos)")
    if loose: rep("AVISO", f"Vértices soltos: {loose}")
    rep("OK" if nouv == 0 else "ERRO", "UV map presente" if nouv == 0 else "Malha sem UV map")
    rep("OK" if zero_uv == 0 else "AVISO", f"Faces com UV de área zero: {zero_uv} (pegam cor de 1 linha só da textura)")
    rep("OK" if oob == 0 else "AVISO", f"Faces com UV fora de 0–1: {oob}")
    mats = {m.name for o in objs for m in o.data.materials if m}
    rep("OK" if len(mats) <= 1 else "AVISO", f"Materiais: {len(mats)} (Roblox usa 1 textura por malha; asse em 1 se houver mais)")
    lo, hi = world_bbox(objs); d = hi - lo
    # Roblox: X largura, Y altura, Z profundidade. Blender: X largura, Z altura, Y profundidade.
    size = (d.x, d.z, d.y)
    rep("INFO", f"Tamanho (studs, L×A×P): {size[0]:.3f} × {size[1]:.3f} × {size[2]:.3f}")
    if a.type:
        lim = LIMITS[a.scale][a.type]
        over = [n for n, s, l in zip("LAP", size, lim) if s > l + 1e-3]
        rep("OK" if not over else "ERRO", f"Cabe no limite de {a.type}/{a.scale} {lim}" if not over
            else f"Passa do limite de {a.type}/{a.scale} {lim} em: {', '.join(over)}")
        rep("INFO", f"Attachment esperado: {ATTACH[a.type]}")
        if max(s / l for s, l in zip(size, lim)) < 0.15:
            rep("AVISO", "Modelo muito pequeno em studs (escala de outro programa?). Rode ugc_prep.py para escalar.")

texpath = a.tex
if not texpath and objs:
    img = base_color_image(objs[0])
    if img: rep("INFO", f"Textura do material: {img.name} {tuple(img.size)}")
    if img and max(img.size) > MAX_TEX: rep("ERRO", f"Textura {tuple(img.size)} passa de {MAX_TEX}px")
if texpath:
    im = bpy.data.images.load(texpath)
    w, h = im.size
    rep("OK" if max(w, h) <= MAX_TEX else "ERRO", f"Textura {os.path.basename(texpath)}: {w}×{h} (máx {MAX_TEX})")
    if w != h or (w & (w - 1)): rep("AVISO", "Textura não é quadrada potência de 2 (ideal 512/1024/2048)")

print("\n===== RELATÓRIO UGC =====")
print(f"Arquivo: {a.inp}")
for level, msg in res:
    print(f"[{level:5}] {msg}")
errs = sum(1 for l, _ in res if l == "ERRO")
print(f"Resultado: {'REPROVADO (' + str(errs) + ' erro(s))' if errs else 'APROVADO nas checagens automáticas'}")
print("Lembrete: a validação final é a do Studio (Save to Roblox roda a validação antes de cobrar).")
sys.exit(1 if errs else 0)
