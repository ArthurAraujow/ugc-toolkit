"""Funções compartilhadas dos scripts Blender do UGC Toolkit (rodam dentro do Blender)."""
import bpy, bmesh, sys, os, argparse
import numpy as np
from mathutils import Vector

# Bounding box máximo de acessório rígido (studs, X largura, Y altura, Z profundidade)
# Fonte: create.roblox.com/docs/art/accessories/specifications (lido em 2026-11-21)
LIMITS = {
    "normal": {
        "hat": (1.87, 2.5, 1.87), "hair": (1.87, 3.12, 2.18), "face": (1.87, 1.25, 1.25),
        "eyebrow": (1.5, 0.5, 0.5), "neck": (2.95, 3.68, 2.16), "shoulder": (2.67, 4.40, 3.09),
        "front": (2.95, 3.68, 3.24), "back": (9.86, 8.59, 4.87), "waist": (3.94, 4.29, 7.57),
    },
    "slender": {
        "hat": (1.78, 2.5, 1.78), "hair": (1.78, 3.12, 2.08), "face": (1.78, 1.25, 1.18),
        "eyebrow": (1.5, 0.5, 0.5), "neck": (2.59, 3.39, 1.92), "shoulder": (2.37, 3.96, 2.75),
        "front": (2.59, 3.39, 2.88), "back": (8.64, 7.91, 4.32), "waist": (3.76, 3.29, 6.73),
    },
    "classic": {
        "hat": (3, 4, 3), "hair": (3, 5, 3.5), "face": (3, 2, 2), "eyebrow": (1.5, 0.5, 0.5),
        "neck": (3, 3, 2), "shoulder": (3, 3, 3), "front": (3, 3, 3), "back": (10, 7, 4.5), "waist": (4, 3.5, 7),
    },
}
ATTACH = {
    "hat": "HatAttachment", "hair": "HairAttachment", "face": "FaceFrontAttachment",
    "eyebrow": "FaceFrontAttachment", "neck": "NeckAttachment",
    "shoulder": "LeftShoulderAttachment / RightShoulderAttachment",
    "front": "BodyFrontAttachment", "back": "BodyBackAttachment", "waist": "WaistBackAttachment (ou Front/Center)",
}
MAX_TRIS = 4000
MAX_TEX = 2048


def args(spec):
    """spec: função que recebe um ArgumentParser e adiciona argumentos."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    spec(p)
    return p.parse_args(argv)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_any(path):
    ext = os.path.splitext(path)[1].lower()
    before = set(bpy.data.objects)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".stl":
        bpy.ops.wm.stl_import(filepath=path)
    elif ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=path)
        return [o for o in bpy.data.objects if o.type == "MESH"]
    else:
        raise SystemExit(f"Formato não suportado: {ext}")
    return [o for o in bpy.data.objects if o not in before and o.type == "MESH"]


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def world_bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p[i] for p in pts) for i in range(3)))
    hi = Vector((max(p[i] for p in pts) for i in range(3)))
    return lo, hi


def select_only(objs, active=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


def join_meshes(objs):
    if len(objs) == 1:
        return objs[0]
    select_only(objs)
    bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def apply_transforms(obj):
    # tira de parents (glTF cria empties) mantendo a transformação
    select_only([obj])
    if obj.parent:
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def images_of(obj):
    imgs = []
    for m in obj.data.materials:
        if m and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image and n.image not in imgs:
                    imgs.append(n.image)
    return imgs


def base_color_image(obj):
    """Imagem ligada ao Base Color do primeiro material que tiver uma."""
    for m in obj.data.materials:
        if not (m and m.node_tree):
            continue
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                inp = n.inputs["Base Color"]
                if inp.is_linked:
                    src = inp.links[0].from_node
                    if src.type == "TEX_IMAGE" and src.image:
                        return src.image
    imgs = images_of(obj)
    return imgs[0] if imgs else None


def load_pixels(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    arr = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)  # linhas de baixo p/ cima
    return img, arr


def save_pixels(arr, path):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    im.pixels = np.ascontiguousarray(arr, dtype=np.float32).ravel()
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    return path


def set_texture(obj, image_path, name="UGC_Material"):
    """Troca todos os materiais por um só, com a textura no Base Color."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(image_path)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.8
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return mat
