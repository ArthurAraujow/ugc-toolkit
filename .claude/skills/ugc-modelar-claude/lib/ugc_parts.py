"""Peças 3D paramétricas para UGC do Roblox (rodam dentro do Blender).

Convenções:
- Unidades livres (o montador escala para o tipo de acessório no final). Pense em 1 = raio de uma cabeça.
- Z para cima, FRENTE = -Y. A costura do UV fica atrás (+Y), então o centro do UV (u=0.5) fica na frente.
- Toda peça sai com UV próprio em 0–1: u = em volta / largura, v = de baixo p/ cima / ao longo do caminho.
- Peças fechadas (sem buracos), como o Roblox pede. Exceção: peças com solidify (aba, alça) têm borda fina.
- Cada função devolve um objeto do Blender. Posicione com place(obj, loc, rot, scale).
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler

TAU = math.pi * 2


# ----------------------------------------------------------------- núcleo
def _link(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def _cum(lengths):
    out = [0.0]
    for l in lengths:
        out.append(out[-1] + l)
    return out


def grid_mesh(name, rows, wrap_u=True, wrap_v=False, pole_start=None, pole_end=None, pole_start_weight=1.0):
    """rows: lista de anéis/linhas (cada um lista de Vector, mesmo tamanho).
    Faces: row j -> j+1, coluna i -> i+1 (com volta se wrap). Polos fecham o começo/fim.
    UV proporcional ao comprimento real (texel uniforme dentro da peça)."""
    rows = [[Vector(p) for p in r] for r in rows]
    nr, nc = len(rows), len(rows[0])
    ps = Vector(pole_start) if pole_start is not None else None
    pe = Vector(pole_end) if pole_end is not None else None
    # comprimentos em u (média das linhas)
    cols = nc if wrap_u else nc - 1
    du = [sum((r[(i + 1) % nc] - r[i]).length for r in rows) / nr for i in range(cols)]
    U = _cum(du); Ulen = U[-1] or 1.0
    U = [x / Ulen for x in U]
    # comprimentos em v (média das colunas), incluindo polos e fechamento
    seq_d = []
    if ps is not None:
        seq_d.append(pole_start_weight * sum((p - ps).length for p in rows[0]) / nc)
    for j in range(nr - 1):
        seq_d.append(sum((rows[j + 1][i] - rows[j][i]).length for i in range(nc)) / nc)
    if wrap_v:
        seq_d.append(sum((rows[0][i] - rows[-1][i]).length for i in range(nc)) / nc)
    if pe is not None:
        seq_d.append(sum((pe - p).length for p in rows[-1]) / nc)
    Vc = _cum(seq_d); Vlen = Vc[-1] or 1.0
    Vc = [x / Vlen for x in Vc]
    off = 1 if ps is not None else 0
    vrow = [Vc[off + j] for j in range(nr)]
    v_close = Vc[off + nr] if wrap_v else None

    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    V = [[bm.verts.new(p) for p in r] for r in rows]
    def face(vs, uvs):
        try:
            f = bm.faces.new(vs)
        except ValueError:
            return
        for l, uv in zip(f.loops, uvs):
            l[uvl].uv = uv
    pairs = [(j, j + 1, vrow[j], vrow[j + 1]) for j in range(nr - 1)]
    if wrap_v:
        pairs.append((nr - 1, 0, vrow[-1], v_close))
    for j, jn, va, vb in pairs:
        for i in range(cols):
            i1 = (i + 1) % nc
            ua, ub = U[i], U[i + 1]
            face([V[j][i], V[j][i1], V[jn][i1], V[jn][i]], [(ua, va), (ub, va), (ub, vb), (ua, vb)])
    if ps is not None:
        pv = bm.verts.new(ps)
        for i in range(cols):
            i1 = (i + 1) % nc
            face([pv, V[0][i1], V[0][i]], [((U[i] + U[i + 1]) / 2, 0.0), (U[i + 1], vrow[0]), (U[i], vrow[0])])
    if pe is not None:
        pv = bm.verts.new(pe)
        for i in range(cols):
            i1 = (i + 1) % nc
            face([V[-1][i], V[-1][i1], pv], [(U[i], vrow[-1]), (U[i + 1], vrow[-1]), ((U[i] + U[i + 1]) / 2, 1.0)])
    if all(e.is_manifold for e in bm.edges):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _link(name, bm)
    ob["aspect"] = Ulen / Vlen
    return ob


def _ring_angle(i, nu):
    # i=0 atrás (+Y), sentido anti-horário visto de cima -> u=0.5 na frente (-Y)
    return TAU * i / nu + math.pi / 2


def lathe(name, profile, nu=32, cap_bottom=True, cap_top=True, wrap_profile=False, hidden_bottom=False):
    """profile: lista de (raio, z) de baixo para cima. cap_*: fecha com polo no centro."""
    rows = [[Vector((r * math.cos(_ring_angle(i, nu)), r * math.sin(_ring_angle(i, nu)), z)) for i in range(nu)]
            for r, z in profile]
    ps = Vector((0, 0, profile[0][1])) if cap_bottom and not wrap_profile else None
    pe = Vector((0, 0, profile[-1][1])) if cap_top and not wrap_profile else None
    return grid_mesh(name, rows, wrap_u=True, wrap_v=wrap_profile, pole_start=ps, pole_end=pe,
                     pole_start_weight=0.03 if hidden_bottom else 1.0)


def place(ob, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Move/gira (graus)/escala a malha da peça. scale pode ser número ou (x,y,z)."""
    s = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
    M = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() \
        @ Matrix.Diagonal((s[0], s[1], s[2], 1))
    ob.data.transform(M)
    if s[0] * s[1] * s[2] < 0:
        ob.data.flip_normals()
    ob.data.update()
    return ob


def bake_modifiers(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    return ob


def solidify(ob, thickness, offset=0.0):
    keep = {k: ob[k] for k in ob.keys()}
    m = ob.modifiers.new("solid", "SOLIDIFY")
    m.thickness = thickness; m.offset = offset; m.use_rim = True; m.use_even_offset = True
    bake_modifiers(ob)
    for k, v in keep.items():
        ob[k] = v
    ob["uv_area_factor"] = 0.5  # frente e verso dividem o mesmo UV
    return ob


def with_mirror(ob, axis="x"):
    """Acrescenta uma cópia espelhada (ex.: chifre esquerdo + direito). As duas dividem o mesmo UV."""
    s = {"x": (-1, 1, 1), "y": (1, -1, 1), "z": (1, 1, -1)}[axis]
    bm = bmesh.new(); bm.from_mesh(ob.data)
    me2 = ob.data.copy(); me2.transform(Matrix.Diagonal((*s, 1))); me2.flip_normals()
    bm.from_mesh(me2); bpy.data.meshes.remove(me2)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    ob["uv_area_factor"] = ob.get("uv_area_factor", 1.0) * 0.5
    return ob


# ----------------------------------------------------------------- formas básicas
def superellipsoid(name, size=(1, 1, 1), e1=1.0, e2=1.0, nu=24, nv=12):
    """Forma genérica: e1=e2=1 esfera; ~0.2 caixa arredondada; e1~0.2,e2=1 cilindro arredondado.
    size = semi-eixos (x, y, z)."""
    def C(w, e): c = math.cos(w); return math.copysign(abs(c) ** e, c)
    def S(w, e): s = math.sin(w); return math.copysign(abs(s) ** e, s)
    rows = []
    for j in range(1, nv):
        phi = -math.pi / 2 + math.pi * j / nv
        rows.append([Vector((size[0] * C(phi, e1) * C(_ring_angle(i, nu), e2),
                             size[1] * C(phi, e1) * S(_ring_angle(i, nu), e2),
                             size[2] * S(phi, e1))) for i in range(nu)])
    return grid_mesh(name, rows, pole_start=(0, 0, -size[2]), pole_end=(0, 0, size[2]))


def sphere(name, radius=1.0, nu=24, nv=12):
    return superellipsoid(name, (radius, radius, radius), 1, 1, nu, nv)


def rounded_box(name, size=(1, 1, 1), roundness=0.25, nu=24, nv=12):
    return superellipsoid(name, size, roundness, roundness, nu, nv)


def cylinder(name, radius=1.0, height=1.0, nu=24, bevel=0.1, nv_bevel=2):
    """Cilindro fechado com borda arredondada (base em z=0)."""
    b = min(bevel, radius * 0.5, height * 0.5)
    prof = []
    for k in range(nv_bevel + 1):
        a = -math.pi / 2 + (math.pi / 2) * k / nv_bevel
        prof.append((radius - b + b * math.cos(a), b + b * math.sin(a)))
    for k in range(nv_bevel + 1):
        a = (math.pi / 2) * k / nv_bevel
        prof.append((radius - b + b * math.cos(a), height - b + b * math.sin(a)))
    return lathe(name, prof, nu)


def cone(name, radius=0.3, height=1.0, nu=12, nv=4, bend=0.0):
    """Cone/espinho com ponta (base em z=0). bend curva a ponta para +Y."""
    rows = []
    for k in range(nv):
        t = k / nv
        r = radius * (1 - t)
        rows.append([Vector((r * math.cos(_ring_angle(i, nu)), r * math.sin(_ring_angle(i, nu)) + bend * t * t, height * t))
                     for i in range(nu)])
    return grid_mesh(name, rows, pole_start=(0, 0, 0), pole_end=(0, bend, height))


def torus(name, major=1.0, minor=0.2, nu=32, nv=10):
    path = [Vector((major * math.cos(_ring_angle(i, nu)), major * math.sin(_ring_angle(i, nu)), 0)) for i in range(nu)]
    return tube(name, path, minor, nu=nv, closed=True)


# ----------------------------------------------------------------- tubos / caminhos
def _frames(path, closed):
    n = len(path)
    T = []
    for i in range(n):
        a = path[(i - 1) % n] if (closed or i > 0) else path[i]
        b = path[(i + 1) % n] if (closed or i < n - 1) else path[i]
        T.append((b - a).normalized())
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    N = [(ref - T[0] * ref.dot(T[0])).normalized()]
    for i in range(1, n):
        v = N[-1] - T[i] * N[-1].dot(T[i])
        N.append(v.normalized() if v.length > 1e-8 else N[-1])
    B = [t.cross(nn) for t, nn in zip(T, N)]
    return T, N, B


def tube(name, path, radius=0.1, nu=8, closed=False, cap=True, tip=False):
    """Varre um círculo ao longo de 'path' (lista de pontos). radius: número ou função r(t), t de 0 a 1.
    closed: caminho fechado (anel). tip: termina em ponta (chifre, espinho)."""
    path = [Vector(p) for p in path]
    T, N, B = _frames(path, closed)
    n = len(path)
    rf = radius if callable(radius) else (lambda t, r=radius: r)
    last = n - 1 if tip and not closed else n
    rows = []
    for k in range(last):
        t = k / max(n - 1, 1)
        r = rf(t)
        rows.append([path[k] + (N[k] * math.cos(TAU * i / nu) + B[k] * math.sin(TAU * i / nu)) * r for i in range(nu)])
    ps = path[0] if (cap and not closed) else None
    pe = path[-1] if (not closed and (cap or tip)) else None
    return grid_mesh(name, rows, wrap_u=True, wrap_v=closed, pole_start=ps, pole_end=pe)


def arc_path(radius=1.0, start_deg=0, end_deg=180, n=16, plane="xz", center=(0, 0, 0)):
    """Pontos num arco. plane xz: arco de frente; xy: deitado."""
    c = Vector(center); pts = []
    for k in range(n):
        a = math.radians(start_deg + (end_deg - start_deg) * k / (n - 1))
        if plane == "xz":
            pts.append(c + Vector((radius * math.cos(a), 0, radius * math.sin(a))))
        elif plane == "xy":
            pts.append(c + Vector((radius * math.cos(a), radius * math.sin(a), 0)))
        else:
            pts.append(c + Vector((0, radius * math.cos(a), radius * math.sin(a))))
    return pts


def bezier_path(p0, p1, p2, p3, n=16):
    P = [Vector(p) for p in (p0, p1, p2, p3)]
    out = []
    for k in range(n):
        t = k / (n - 1); s = 1 - t
        out.append(P[0] * s**3 + P[1] * 3 * s * s * t + P[2] * 3 * s * t * t + P[3] * t**3)
    return out


def ribbon(name, path, width=0.2, thickness=0.03, up=(0, 0, 1), nw=2):
    """Faixa/alça ao longo de um caminho (alça de mochila, laço, fita). Largura perpendicular a 'up'."""
    path = [Vector(p) for p in path]
    upv = Vector(up)
    rows = []
    for k, p in enumerate(path):
        a = path[max(k - 1, 0)]; b = path[min(k + 1, len(path) - 1)]
        t = (b - a).normalized()
        side = t.cross(upv)
        side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
        rows.append([p + side * width * (i / nw - 0.5) for i in range(nw + 1)])
    # rows ao longo do caminho; colunas na largura
    ob = grid_mesh(name, rows, wrap_u=False)
    return solidify(ob, thickness)


# ----------------------------------------------------------------- peças de UGC
def beanie_body(name="corpo", radius=1.0, height=1.05, nu=32, nv=10, boxy=2.4, slouch=0.0):
    """Copa de touca/gorro: base aberta em z=0 fechada por um disco (fica dentro da cabeça).
    boxy: 2 = cúpula redonda; 3+ = mais quadrada. slouch: caída para trás (0-0.4)."""
    prof = []
    for k in range(nv):
        a = (math.pi / 2) * k / nv
        r = radius * math.cos(a) ** (2 / boxy)
        z = height * math.sin(a) ** (2 / boxy)
        prof.append((r, z))
    ob = lathe(name, prof, nu, cap_bottom=True, cap_top=True, hidden_bottom=True)
    if slouch:
        for v in ob.data.vertices:
            t = max(v.co.z, 0) / height
            v.co.y += slouch * radius * t * t
    ob.data.update()
    return ob


def folded_cuff(name="barra", radius=1.04, height=0.38, thickness=0.12, nu=32, nv=12, z=0.0, roundness=4.0):
    """Barra dobrada (touca) ou faixa de chapéu: anel com seção de retângulo arredondado.
    A costura do UV (v=0) fica do lado de dentro; a face de fora é v≈0.25-0.75."""
    prof = []
    a, b, c = thickness / 2, height / 2, radius + thickness / 2
    for j in range(nv):
        phi = math.pi + TAU * j / nv
        co, si = math.cos(phi), math.sin(phi)
        prof.append((c + a * math.copysign(abs(co) ** (2 / roundness), co), z + b + b * math.copysign(abs(si) ** (2 / roundness), si)))
    return lathe(name, prof, nu, wrap_profile=True)


def pompom(name="pompom", radius=0.32, nu=20, nv=12, spikes=0.0, fluff=0.12, seed=3):
    """Pompom: fluff = irregularidade macia; spikes = espinhos (0.3-0.6 dá o visual 'espetado')."""
    import random
    rnd = random.Random(seed)
    ob = sphere(name, radius, nu, nv)
    for v in ob.data.vertices:
        k = 1 + fluff * (rnd.random() - 0.5) * 2
        if spikes and rnd.random() < 0.5:
            k += spikes
        v.co *= k
    ob.data.update()
    return ob


def cap_crown(name="copa", radius=1.0, height=0.85, nu=32, nv=10, front_lift=0.08):
    """Copa de boné (6 gomos ficam na textura). front_lift levanta um pouco a frente."""
    ob = beanie_body(name, radius, height, nu, nv, boxy=2.2)
    for v in ob.data.vertices:
        if v.co.y < 0:
            v.co.z += front_lift * (-v.co.y / radius) * (v.co.z / height)
    ob.data.update()
    return ob


def cap_brim(name="aba", radius=1.0, length=0.75, spread_deg=150, droop=0.12, thickness=0.05, nu=16, nv=6, z=0.02):
    """Aba de boné na frente (-Y). spread_deg: largura em graus; droop: curvatura para baixo nas laterais."""
    rows = []
    for j in range(nv + 1):
        t = j / nv
        row = []
        for i in range(nu + 1):
            s = i / nu * 2 - 1  # -1..1
            ang = -math.pi / 2 + math.radians(spread_deg / 2) * s
            shape = 0.1 + 0.9 * max(1 - s * s, 0) ** 0.4   # nunca zero: evita faces degeneradas nos cantos
            te = t * shape                                   # distância real do encaixe (0..1)
            d = radius + te * length
            row.append(Vector((d * math.cos(ang), d * math.sin(ang), z - droop * s * s * te - 0.06 * te * te)))
        rows.append(row)
    # colunas = largura (u), linhas = do encaixe até a ponta (v)
    ob = grid_mesh(name, [list(r) for r in rows], wrap_u=False)
    return solidify(ob, thickness)


def chain(name="corrente", path=None, link_length=0.28, link_width=0.17, wire=0.035, closed=True, nu=5, nv=6):
    """Corrente de elos alternados ao longo de 'path' (ex.: arc_path ou um círculo para colar)."""
    path = [Vector(p) for p in path]
    # elo base: estádio no plano XY, eixo longo em X
    L, W = link_length / 2 - wire, link_width / 2 - wire
    loop = []
    for k in range(nv * 2):
        a = TAU * k / (nv * 2)
        x = math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)) * L
        y = math.copysign(abs(math.sin(a)) ** 0.5, math.sin(a)) * W
        loop.append(Vector((x, y, 0)))
    base = tube(name + "_elo", loop, wire, nu=nu, closed=True)
    base_area = sum(p.area for p in base.data.polygons)
    # distribui por comprimento de arco
    segs = list(zip(path, path[1:] + ([path[0]] if closed else [])))
    lens = [(b - a).length for a, b in segs]
    total = sum(lens); pitch = link_length - 2 * wire
    count = max(2, int(total / pitch))
    bm = bmesh.new()
    T, N, B = _frames(path, closed)
    for c in range(count):
        d = c * total / count
        acc = 0
        for k, l in enumerate(lens):
            if acc + l >= d or k == len(lens) - 1:
                f = (d - acc) / l if l else 0
                p = segs[k][0].lerp(segs[k][1], f)
                t, n = T[k].lerp(T[(k + 1) % len(T)], f).normalized(), N[k]
                break
            acc += l
        b = t.cross(n).normalized(); n = b.cross(t).normalized()
        if c % 2:
            n, b = b, -n
        M = Matrix((
            (t.x, n.x, b.x, p.x), (t.y, n.y, b.y, p.y), (t.z, n.z, b.z, p.z), (0, 0, 0, 1)))
        me = base.data.copy(); me.transform(M)
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    aspect = base["aspect"]
    bpy.data.meshes.remove(base.data)
    ob = _link(name, bm)
    ob["aspect"] = aspect
    ob["uv_area_abs"] = base_area  # todos os elos dividem o mesmo pedaço de textura
    return ob


def horn(name="chifre", length=1.0, base_radius=0.18, curve_deg=70, n=10, nu=10):
    """Chifre curvo saindo para cima (+Z), curvando para trás (+Y)."""
    R = length / max(math.radians(curve_deg), 1e-3)
    path = []
    for k in range(n):
        a = math.radians(curve_deg) * k / (n - 1)
        path.append(Vector((0, R - R * math.cos(a), R * math.sin(a))))
    return tube(name, path, lambda t: base_radius * (1 - 0.92 * t) ** 0.9, nu=nu, tip=True)


def ring_band(name="faixa", radius=1.02, height=0.15, thickness=0.04, z=0.0, nu=32):
    """Faixa fina em volta (fita de chapéu, tiara, coroa base)."""
    return folded_cuff(name, radius, height, thickness, nu, nv=8, z=z, roundness=6)


def crown_points(name="pontas", radius=1.02, count=6, height=0.45, width_deg=None, thickness=0.05, z=0.15, nu_pt=3):
    """Pontas de coroa em volta (triângulos com espessura)."""
    width = math.radians(width_deg or 360 / count * 0.8)
    bm = bmesh.new()
    for c in range(count):
        a0 = _ring_angle(c, count)
        rows = []
        for j in range(3):
            t = j / 2
            w = width * (1 - t) / 2
            row = []
            for i in range(nu_pt + 1):
                a = a0 - w + 2 * w * i / nu_pt
                row.append(Vector((radius * math.cos(a), radius * math.sin(a), z + height * t)))
            rows.append(row)
        tmp = grid_mesh("tmp", rows, wrap_u=False)
        solidify(tmp, thickness, offset=0)
        bm.from_mesh(tmp.data)
        asp = tmp["aspect"]
        area1 = sum(p.area for p in tmp.data.polygons) * 0.5
        bpy.data.meshes.remove(tmp.data)
    ob = _link(name, bm)
    ob["aspect"] = asp
    ob["uv_area_abs"] = area1
    return ob


def lens_frame(name="armacao", width=0.42, height=0.3, gap=0.18, wire=0.035, roundness=0.6, n=20, nu=6, z=0.0, y=-1.05):
    """Armação de óculos (2 aros + ponte) na frente do rosto (-Y)."""
    bm = bmesh.new()
    asp = 1
    for sx in (-1, 1):
        cx = sx * (gap / 2 + width / 2)
        loop = []
        for k in range(n):
            a = TAU * k / n
            x = math.copysign(abs(math.cos(a)) ** roundness, math.cos(a)) * width / 2
            zz = math.copysign(abs(math.sin(a)) ** roundness, math.sin(a)) * height / 2
            loop.append(Vector((cx + x, y, z + zz)))
        t = tube("tmp", loop, wire, nu=nu, closed=True)
        asp = t["aspect"]; bm.from_mesh(t.data); bpy.data.meshes.remove(t.data)
    bridge = tube("tmp", bezier_path((-gap / 2, y, z + height * 0.15), (-gap / 4, y - 0.03, z + height * 0.35),
                                     (gap / 4, y - 0.03, z + height * 0.35), (gap / 2, y, z + height * 0.15), 6), wire * 0.8, nu=nu)
    bm.from_mesh(bridge.data); bpy.data.meshes.remove(bridge.data)
    ob = _link(name, bm)
    ob["aspect"] = asp
    ob["uv_area_factor"] = 0.4
    return ob


def lens(name="lente", width=0.42, height=0.3, gap=0.18, depth=0.02, roundness=0.6, z=0.0, y=-1.05, nu=24):
    """Lentes (2 discos achatados). Pinte escuro/brilhante."""
    bm = bmesh.new(); asp = 1
    for sx in (-1, 1):
        s = superellipsoid("tmp", (width / 2 - 0.01, depth, height / 2 - 0.01), roundness * 0.8, roundness * 0.8, nu, 8)
        place(s, (sx * (gap / 2 + width / 2), y, z))
        asp = s["aspect"]; bm.from_mesh(s.data); bpy.data.meshes.remove(s.data)
    ob = _link(name, bm)
    ob["aspect"] = asp
    ob["uv_area_factor"] = 0.5
    return ob


PARTS = [
    "beanie_body", "folded_cuff", "pompom", "cap_crown", "cap_brim", "ring_band", "crown_points",
    "chain", "horn", "lens_frame", "lens", "ribbon", "tube", "torus", "sphere", "rounded_box",
    "superellipsoid", "cylinder", "cone", "lathe", "grid_mesh",
]
