"""Montador: junta as peças numa malha só, organiza o UV num atlas, pinta a textura e exporta para o Roblox.

Uso numa receita (rodada com: ugc.sh blender receita.py --out PASTA):
    import os, sys; sys.path.insert(0, os.environ["UGC_MODEL_LIB"])
    from ugc_build import *
    m = Model("Touca", type="hat")
    m.add(beanie_body(), knit("black"))
    m.add(place(folded_cuff(), (0, 0, -0.05)), rib("black"), name="barra")
    m.build()
"""
import os, sys, math
import bpy, bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.environ.get("UGC_SCRIPTS", os.path.join(os.path.dirname(__file__), "..", "..", "ugc-toolkit", "scripts")))
from ugc_common import LIMITS, ATTACH, MAX_TRIS, args, save_pixels, set_texture  # noqa: E402
from ugc_parts import *   # noqa: F401,F403
from ugc_paint import *   # noqa: F401,F403

bpy.ops.wm.read_factory_settings(use_empty=True)


def _area(ob):
    return sum(p.area for p in ob.data.polygons)


def _pack(rects, margin):
    """Empacota retângulos (w,h) em prateleiras dentro de 1x1. Devolve escala e posições."""
    order = sorted(range(len(rects)), key=lambda i: -rects[i][1])
    def fit(k):
        x = y = shelf = 0.0; pos = {}
        for i in order:
            w, h = rects[i][0] * k + margin, rects[i][1] * k + margin
            if w > 1:
                return None
            if x + w > 1:
                x = 0; y += shelf; shelf = 0
            if y + h > 1:
                return None
            pos[i] = (x, y); x += w; shelf = max(shelf, h)
        return pos
    lo, hi = 0.01, 10.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if fit(mid): lo = mid
        else: hi = mid
    pos = fit(lo)
    # estica na vertical para ocupar o espaço que sobrou
    top = max(pos[i][1] + rects[i][1] * lo + margin for i in pos)
    sy = 1.0 / top if top > 0 else 1.0
    return lo, {i: (x, y * sy) for i, (x, y) in pos.items()}, sy


class Model:
    def __init__(self, name, type="hat", scale="normal", tex=1024, fill=0.9, seed=7, background="#202020"):
        self.name, self.type, self.scale, self.tex, self.fill = name, type, scale, tex, fill
        self.parts = []
        self.rng = np.random.default_rng(seed)
        self.bg = background

    def add(self, ob, painter, name=None, detail=1.0):
        """Acrescenta uma peça. painter: pintor do ugc_paint. detail: >1 dá mais pixels de textura a essa peça."""
        if name:
            ob.name = name
        self.parts.append((ob, painter, detail))
        return ob

    def tris(self):
        return sum(len(p.vertices) - 2 for ob, _, _ in self.parts for p in ob.data.polygons)

    def build(self, out=None, export=True):
        a = args(lambda p: (p.add_argument("--out", default=None),
                            p.add_argument("--tex", type=int, default=None),
                            p.add_argument("--no-fit", action="store_true")))
        out = out or a.out or os.path.join(os.getcwd(), self.name)
        T = a.tex or self.tex
        os.makedirs(out, exist_ok=True)
        # 1) tamanho de cada peça no atlas (texel uniforme, ajustado por 'detail')
        rects = []
        for ob, _, det in self.parts:
            area = ob.get("uv_area_abs") or _area(ob) * ob.get("uv_area_factor", 1.0)
            asp = max(min(float(ob.get("aspect", 1.0)), 12), 1 / 12)
            s = math.sqrt(max(area, 1e-6) * det)
            rects.append((s * math.sqrt(asp), s / math.sqrt(asp)))
        margin = 6 / T
        k, pos, sy = _pack(rects, margin)
        # 2) remapeia UV e pinta
        atlas = np.zeros((T, T, 4), np.float32); atlas[..., :3] = C(self.bg); atlas[..., 3] = 1
        report = []
        for idx, (ob, painter, _) in enumerate(self.parts):
            x0, y0 = pos[idx]
            w, h = rects[idx][0] * k, (rects[idx][1] * k + margin) * sy - margin
            px0, py0 = int(round(x0 * T)), int(round(y0 * T))
            pw, ph = max(int(round(w * T)), 4), max(int(round(h * T)), 4)
            inset = 2 / T
            uv = ob.data.uv_layers.active.data
            for l in uv:
                u, v = l.uv
                l.uv = (x0 + inset + u * (w - 2 * inset), y0 + inset + v * (h - 2 * inset))
            import ugc_paint
            ugc_paint.STRETCH[0] = sy
            img = painter(pw, ph, self.rng)
            # pinta com 2px de sobra em volta (evita linha na costura)
            atlas[py0:py0 + ph, px0:px0 + pw, :3] = img[: T - py0, : T - px0]
            report.append((ob.name, pw, ph, px0, T - py0 - ph))
        # 3) junta tudo numa malha
        bm = bmesh.new()
        for ob, _, _ in self.parts:
            bm.from_mesh(ob.data)
        for ob, _, _ in self.parts:
            bpy.data.objects.remove(ob)
        me = bpy.data.meshes.new(self.name); bm.to_mesh(me); bm.free()
        for p in me.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(self.name, me); bpy.context.collection.objects.link(obj)
        # 4) escala/centro do tipo
        lim = LIMITS[self.scale][self.type]
        if not a.no_fit:
            co = np.array([v.co[:] for v in me.vertices]); lo, hi = co.min(0), co.max(0); d = hi - lo
            target = (lim[0], lim[2], lim[1])
            s = self.fill * min(t / max(c, 1e-9) for t, c in zip(target, d))
            from mathutils import Matrix
            me.transform(Matrix.Translation(Vector(-(lo + hi) / 2 * s)) @ Matrix.Diagonal((s, s, s, 1)))
        # 5) salva textura, material, export
        tex_path = os.path.join(out, f"{self.name}_textura.png")
        save_pixels(atlas, tex_path)
        set_texture(obj, tex_path)
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        dims = obj.dimensions
        print(f"\n===== {self.name} =====")
        print(f"Triângulos: {tris} / {MAX_TRIS}" + ("   <-- PASSOU DO LIMITE, reduza nu/nv das peças" if tris > MAX_TRIS else ""))
        print(f"Tamanho (studs L×A×P): {dims.x:.2f} × {dims.z:.2f} × {dims.y:.2f}   limite {self.type}/{self.scale}: {lim}")
        print(f"Attachment: {ATTACH[self.type]}")
        print("Atlas (nome, px L×A, x,y do canto sup. esquerdo):")
        for n, pw, ph, px, py in report:
            print(f"  {n:12s} {pw}×{ph} @ ({px},{py})")
        if export:
            bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            fbx = os.path.join(out, f"{self.name}.fbx")
            bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={"MESH"},
                                     apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                                     mesh_smooth_type="FACE", path_mode="COPY", embed_textures=True)
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f"{self.name}.blend"))
            print(f"FBX: {fbx}\nTextura: {tex_path}")
        return obj
