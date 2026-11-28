"""Prepara um modelo (ex.: gerado por IA a partir de foto) para virar acessório rígido do Roblox.
Uso:
  ugc.sh blender ugc_prep.py --in modelo.glb --out PASTA --type hat [--tris 3800] [--scale normal]
         [--fill 0.9] [--tex 1024] [--bake auto|yes|no] [--name Touca]
Faz: importa (glb/gltf/fbx/obj/stl) -> junta em 1 malha -> limpa (merge, soltos) -> aplica transformações
     -> reduz até --tris -> (bake da textura num UV novo, se preciso) -> centraliza e escala no limite do tipo
     -> exporta NOME.fbx + NOME_textura.png (+ NOME.blend para edição).
Convenção: 1 unidade do Blender = 1 stud. Confira o tamanho no Studio depois de importar."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from ugc_common import *

a = args(lambda p: (
    p.add_argument("--in", dest="inp", required=True),
    p.add_argument("--out", required=True),
    p.add_argument("--type", default="hat", choices=list(LIMITS["normal"])),
    p.add_argument("--scale", default="normal", choices=list(LIMITS)),
    p.add_argument("--tris", type=int, default=3800),
    p.add_argument("--fill", type=float, default=0.9, help="fração do limite do tipo a ocupar (0-1)"),
    p.add_argument("--tex", type=int, default=1024),
    p.add_argument("--bake", default="auto", choices=["auto", "yes", "no"]),
    p.add_argument("--name", default=None),
    p.add_argument("--no-fit", action="store_true", help="não reescalar/centralizar"),
    p.add_argument("--rot", default=None, help="girar antes de tudo, em graus X,Y,Z (use --rot=-45,0,0 com sinal de igual) se o modelo vier torto"),
    p.add_argument("--tex-in", default=None, help="textura a usar se o arquivo não trouxer (ex.: FBX sem textura embutida)"),
))
os.makedirs(a.out, exist_ok=True)
name = a.name or os.path.splitext(os.path.basename(a.inp))[0].replace(" ", "_")
reset()
objs = import_any(a.inp)
if not objs:
    raise SystemExit("Nenhuma malha encontrada.")
for o in objs:
    apply_transforms(o)
obj = join_meshes(objs)
obj.name = name
if a.rot:
    import math
    rx, ry, rz = [math.radians(float(v)) for v in a.rot.split(",")]
    obj.rotation_euler = (rx, ry, rz)
apply_transforms(obj)
for o in [o for o in bpy.data.objects if o.type == "EMPTY"]:
    bpy.data.objects.remove(o)

# limpeza
bm = bmesh.new(); bm.from_mesh(obj.data)
before_v = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5 * max(obj.dimensions))
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context="VERTS")
bm.to_mesh(obj.data); bm.free()
print(f"Limpeza: {before_v} -> {len(obj.data.vertices)} vértices")

if a.tex_in:
    set_texture(obj, a.tex_in)
src_img = base_color_image(obj)
if src_img is not None and not src_img.has_data and src_img.size[0] == 0:
    print(f"AVISO: textura '{src_img.name}' não encontrada no disco; use --tex-in")
    src_img = None
n_mats = len([m for m in obj.data.materials if m])
tris0 = tri_count(obj)
need_bake = a.bake == "yes" or (a.bake == "auto" and (n_mats > 1 or tris0 > a.tris * 3 or not obj.data.uv_layers))
print(f"Entrada: {tris0} tris, {n_mats} material(is), textura={src_img.name if src_img else None}, bake={'sim' if need_bake else 'não'}")

high = None
if need_bake:
    high = obj.copy(); high.data = obj.data.copy(); high.name = name + "_HIGH"
    bpy.context.collection.objects.link(high)

# reduzir triângulos
if tris0 > a.tris:
    select_only([obj])
    for _ in range(6):
        t = tri_count(obj)
        if t <= a.tris: break
        mod = obj.modifiers.new("dec", "DECIMATE")
        mod.ratio = max(0.01, (a.tris / t) * 0.98)
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
print(f"Triângulos: {tris0} -> {tri_count(obj)} (alvo {a.tris})")

tex_out = os.path.join(a.out, f"{name}_textura.png")
if high is not None:
    # UV novo + bake da cor do HIGH para o LOW
    select_only([obj])
    for l in list(obj.data.uv_layers): obj.data.uv_layers.remove(l)
    obj.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.004)
    bpy.ops.uv.pack_islands(margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")
    bake_img = bpy.data.images.new(name + "_bake", a.tex, a.tex)
    mat = bpy.data.materials.new("UGC_Bake"); mat.use_nodes = True
    tn = mat.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = bake_img
    mat.node_tree.nodes.active = tn
    obj.data.materials.clear(); obj.data.materials.append(mat)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 1
    sc.render.bake.use_selected_to_active = True
    sc.render.bake.cage_extrusion = 0.02 * max(obj.dimensions)
    sc.render.bake.max_ray_distance = 0.05 * max(obj.dimensions)
    sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False
    sc.render.bake.margin = 8
    bpy.ops.object.select_all(action="DESELECT")
    high.select_set(True); obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
    bake_img.filepath_raw = tex_out; bake_img.file_format = "PNG"; bake_img.save()
    bpy.data.objects.remove(high)
    set_texture(obj, tex_out)
    print(f"Bake feito: {tex_out} ({a.tex}px)")
elif src_img is not None:
    img = src_img
    if max(img.size) > a.tex:
        img.scale(a.tex, a.tex)
    img.filepath_raw = tex_out; img.file_format = "PNG"; img.save()
    set_texture(obj, tex_out)
    print(f"Textura copiada: {tex_out} {tuple(bpy.data.images.load(tex_out).size)}")
else:
    print("AVISO: modelo sem textura. Gere uma com a skill ugc-textura.")

# centralizar e escalar para o tipo
if not a.no_fit:
    lo, hi = world_bbox([obj]); d = hi - lo
    lim = LIMITS[a.scale][a.type]  # (L, A, P) -> Blender (x, z, y)
    target = (lim[0], lim[2], lim[1])
    s = a.fill * min(t / max(c, 1e-9) for t, c in zip(target, d))
    obj.scale = (s, s, s)
    select_only([obj]); bpy.ops.object.transform_apply(scale=True)
    lo, hi = world_bbox([obj]); c = (lo + hi) / 2
    obj.location -= c
    select_only([obj]); bpy.ops.object.transform_apply(location=True)
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    d = obj.dimensions
    print(f"Tamanho final (studs L×A×P): {d.x:.3f} × {d.z:.3f} × {d.y:.3f}  limite {a.type}: {lim}")

select_only([obj])
obj.data.name = name
fbx = os.path.join(a.out, f"{name}.fbx")
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={"MESH"},
                         apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                         mesh_smooth_type="FACE", path_mode="COPY", embed_textures=True,
                         use_mesh_modifiers=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, f"{name}.blend"))
print(f"\nPRONTO\n  FBX: {fbx}\n  Textura: {tex_out if os.path.exists(tex_out) else '-'}\n  Tris: {tri_count(obj)}")
print(f"Próximo: ugc.sh blender ugc_check.py --in \"{fbx}\" --type {a.type}")
