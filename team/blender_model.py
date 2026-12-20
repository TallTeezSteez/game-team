"""Runs inside Blender for model_book.py. Opens copies only and never saves a model."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

TURNS = (0, 45, 90, 180)


def load(path):
    """The mesh objects of a model file, brought into this empty scene, and the size of its units in metres."""
    before, unit = set(bpy.data.objects), 1.0
    kind = Path(path).suffix.lower()
    if kind == ".blend":
        with bpy.data.libraries.load(path, link=False) as (there, here):
            here.objects, here.scenes = there.objects, there.scenes[:1]
        if here.scenes:  # some files count in centimetres
            unit = here.scenes[0].unit_settings.scale_length
        for item in here.objects:
            if item and item.name not in bpy.context.scene.collection.objects:
                bpy.context.scene.collection.objects.link(item)
    elif kind == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif kind in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        raise SystemExit(f"Can't open {kind} files")
    meshes = [item for item in bpy.data.objects if item not in before and item.type == "MESH"]
    for item in meshes:
        item.hide_viewport = item.hide_render = False
        item.hide_set(False)
    bpy.context.view_layer.update()
    return meshes, unit


def part_name(item):
    """The name without the .001 that Blender adds when it's already taken."""
    stem, _, number = item.name.rpartition(".")
    return stem if stem and number.isdigit() and len(number) == 3 else item.name


def images(tree, seen=None):
    seen = set() if seen is None else seen
    if not tree or tree in seen:
        return
    seen.add(tree)
    for node in tree.nodes:
        if getattr(node, "image", None):
            yield max(node.image.size)
        if getattr(node, "node_tree", None):
            yield from images(node.node_tree, seen)


def box(items):
    corners = [item.matrix_world @ Vector(corner) for item in items for corner in item.bound_box]
    return [min(c[i] for c in corners) for i in range(3)], [max(c[i] for c in corners) for i in range(3)]


def measure(path):
    meshes, unit = load(path)
    unit *= 100  # to centimetres
    graph, found = bpy.context.evaluated_depsgraph_get(), {}
    for item in meshes:
        graph.update()
        ready = item.evaluated_get(graph)
        mesh = ready.to_mesh()
        mesh.transform(item.matrix_world)
        mesh.calc_loop_triangles()
        area = sum(triangle.area for triangle in mesh.loop_triangles) * unit * unit
        low, high = box([item])
        found[part_name(item)] = {
            "triangles": len(mesh.loop_triangles),
            "detail": round(len(mesh.loop_triangles) / area * 100, 1) if area else 0,
            "materials": len({slot.material.name for slot in item.material_slots if slot.material}),
            "texture": max((size for slot in item.material_slots if slot.material for size in images(slot.material.node_tree)), default=0),
            "uv": bool(mesh.uv_layers),
            "size_cm": [round((b - a) * unit, 2) for a, b in zip(low, high)]}
        ready.to_mesh_clear()
    return found


def emission(name, colour):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.node_tree.nodes.clear()
    glow, out = (material.node_tree.nodes.new(kind) for kind in ("ShaderNodeEmission", "ShaderNodeOutputMaterial"))
    glow.inputs[0].default_value = colour
    material.node_tree.links.new(glow.outputs[0], out.inputs[0])
    return material


def sheet(order):
    """The models in one picture: same camera, same light, seen from four sides."""
    scene, groups = bpy.context.scene, []
    for row in order["rows"]:
        meshes, unit = load(row["file"])
        items = [item for item in meshes if part_name(item) in row["parts"]]
        if len({part_name(item) for item in items}) != len(set(row["parts"])):
            raise SystemExit(f"{row['file']} doesn't have all of: {', '.join(row['parts'])}")
        low, high = box(items)
        group = bpy.data.collections.new(row["label"])
        for item in items:
            group.objects.link(item)
        group.instance_offset = [(a + b) / 2 for a, b in zip(low, high)]
        groups.append((row["label"], group, [(b - a) * unit for a, b in zip(low, high)], unit))
    for item in list(scene.collection.objects):
        scene.collection.objects.unlink(item)
    reach = max(math.hypot(size[0], size[1]) for _, _, size, _ in groups) * 1.15
    tall = max(size[2] for _, _, size, _ in groups) * 1.35
    white = emission("Label", (1, 1, 1, 1))
    for line, (label, group, _, unit) in enumerate(groups):
        for place, turn in enumerate(TURNS):
            stand = bpy.data.objects.new(label, None)
            stand.instance_type, stand.instance_collection = "COLLECTION", group
            stand.matrix_world = Matrix.Translation((place * reach, 0, -line * tall)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(unit, 4)
            scene.collection.objects.link(stand)
        words = bpy.data.curves.new(label, "FONT")
        words.body, words.size = label, tall * 0.08
        words.materials.append(white)
        text = bpy.data.objects.new(label, words)
        text.location, text.rotation_euler = (-reach / 2, -reach, -line * tall + tall * 0.42), (math.pi / 2, 0, 0)
        scene.collection.objects.link(text)
    wide, high = reach * len(TURNS), tall * len(groups)
    lens = bpy.data.cameras.new("Same view")
    lens.type, lens.ortho_scale, lens.clip_end = "ORTHO", max(wide, high), reach * 50
    camera = bpy.data.objects.new("Same view", lens)
    camera.location, camera.rotation_euler = ((wide - reach) / 2, -reach * 10, -(high - tall) / 2), (math.pi / 2, 0, 0)
    scene.collection.objects.link(camera)
    scene.camera = camera
    for name, power, angles in (("Key", 2.4, (50, 0, -35)), ("Fill", 0.8, (65, 0, 50))):
        light = bpy.data.lights.new(name, "SUN")
        light.energy, light.angle = power, 0.15
        lamp = bpy.data.objects.new(name, light)
        lamp.rotation_euler = [math.radians(angle) for angle in angles]
        scene.collection.objects.link(lamp)
    scene.world = bpy.data.worlds.new("Grey")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.16, 0.16, 0.17, 1)
    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 48
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = 2400 if wide >= high else round(2400 * wide / high)
    scene.render.resolution_y = 2400 if high > wide else round(2400 * high / wide)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = order["out"]
    bpy.ops.render.render(write_still=True)
    return order["out"]


def main():
    order = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
    answers = []
    for job in order["jobs"]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        answers.append(measure(job["file"]) if job["do"] == "measure" else sheet(job))
    Path(order["answer"]).write_text(json.dumps(answers), encoding="utf-8")


main()
