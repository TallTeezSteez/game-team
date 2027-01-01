"""Render a studio study of a single FBX export in a disposable Blender session."""
import sys

import bpy
from mathutils import Matrix, Vector

source, target = sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.fbx_import(filepath=source, use_anim=False, use_custom_props=False)
scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == 'MESH' and len(o.data.polygons)]
if not meshes:
    raise ValueError("No mesh to preview")
# Show geometry only. Ignore imported lights, materials, images and cameras.
for obj in list(scene.objects):
    if obj not in meshes:
        obj.hide_render = True
    else:
        obj.data.materials.clear()
        obj.color = (.61, .64, .67, 1)
bpy.context.view_layer.update()
corners = [o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box]
def bounds(points):
    lo, hi = (Vector(f(axis) for axis in zip(*points)) for f in (min, max))
    return (lo + hi) / 2, hi - lo

center, size = bounds(corners)
direction = Vector((-.37, -1, .32) if size.x >= size.y else (-1, -.37, .32))
if size.z < max(size.x, size.y) * .35:
    direction.z = .85
rotation = direction.to_track_quat('Z', 'Y')
_, span = bounds([rotation.inverted() @ p for p in corners])
# A second angle uses the space beside a tall or square model.
pair = span.x < span.y * 1.18
scale = max(span.y * 1.78, span.x * (2 if pair else 1)) * 1.15
if scale <= 0:
    raise ValueError("Empty bounds")
bpy.ops.object.camera_add(location=center + direction.normalized() * scale * 3)
camera = scene.camera = bpy.context.object
camera.rotation_euler = rotation.to_euler()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = scale
camera.data.clip_start, camera.data.clip_end = scale * .01, scale * 6
right = rotation @ Vector((1, 0, 0))
if pair:
    shift = right * scale * .24
    camera.location += shift
    for obj in meshes:
        back = bpy.data.objects.new('Reverse', obj.data)
        scene.collection.objects.link(back)
        back.color = obj.color
        back.matrix_world = Matrix.Translation(center + 2 * shift) @ Matrix.Rotation(3.141593, 4, 'Z') @ Matrix.Translation(-center) @ obj.matrix_world

scene.render.engine = 'BLENDER_WORKBENCH'
scene.world = bpy.data.worlds.new("Studio")
scene.world.color = (.018, .026, .043)
shade = scene.display.shading
shade.light, shade.color_type = 'STUDIO', 'OBJECT'
shade.show_cavity, shade.cavity_type = True, 'BOTH'
shade.show_shadows = True
scene.display.render_aa = '8'
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1440, 810, 100
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 91
# Leave volatile metadata out so an identical re-export has the same gallery ID.
scene.render.use_stamp_date = scene.render.use_stamp_render_time = False
scene.render.filepath = target
bpy.ops.render.render(write_still=True)
