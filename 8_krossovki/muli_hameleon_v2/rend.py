import bpy, sys, math, numpy as np
from mathutils import Vector
d = np.load('/tmp/claude-0/s/129253375569/scratchpad/mul/v2.npz'); V, F, C = d['V'], d['F'], d['C']; OUT = sys.argv[1]; smp = int(sys.argv[2]); W = int(sys.argv[3])
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
tri = F[:, 2] == F[:, 3]; L = np.where(tri, 3, 4); lv = np.concatenate([F.reshape(-1)[np.tile([1, 1, 1, 0], len(F)).astype(bool) | np.repeat(~tri, 4)]])
me = bpy.data.meshes.new('m'); me.vertices.add(len(V)); me.vertices.foreach_set('co', (V * .01).astype(np.float32).ravel()); me.loops.add(len(lv)); me.loops.foreach_set('vertex_index', lv.astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(L)[:-1]].astype(np.int32))
me.polygons.foreach_set('material_index', C.astype(np.int32)); me.update(calc_edges=True); me.validate()
#       зелёный            красный            светлый            золотой           шов              чёрный TPU     стелька
M = [((.006,.10,.035),.32,.40), ((.22,.004,.008),.33,.35), ((.55,.58,.57),.34,.35), ((.55,.30,.075),.30,.70), ((.011,.011,.013),.38,0), ((.012,.012,.014),.55,0), ((.02,.02,.022),.75,0)]
for i, (c, r, mt) in enumerate(M):
    m = bpy.data.materials.new('m%d' % i); m.use_nodes = True; b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = mt; me.materials.append(m)
o = bpy.data.objects.new('m', me); sc.collection.objects.link(o)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); g = bpy.context.object; m = bpy.data.materials.new('g'); m.use_nodes = True; b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Base Color'].default_value = (.05, .055, .065, 1); b.inputs['Roughness'].default_value = .6; g.data.materials.append(m)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .4, .5, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .35
def area(loc, e, s, c=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = s; l.color = c; q = bpy.data.objects.new('l', l); q.location = loc; q.rotation_euler = (Vector((0, .5, .3)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(q)
area((0, 3, 5), 260, 3); area((-5, 3, 2.5), 150, 2.5); area((5, 3, 2.5), 150, 2.5); area((0, -4, 4), 120, 3, (.7, .8, 1))
cam = bpy.data.cameras.new('c'); cam.lens = 85; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = 'CYCLES'; sc.cycles.samples = smp; sc.cycles.use_denoising = True; sc.render.resolution_x = W; sc.render.resolution_y = int(W * .8); sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print(e)
VW = {'l': (-.60, .70, .36), 'r': (.60, .70, .36), 'f': (0, .86, .5), 's': (-.98, .1, .22)}
for k in sys.argv[4]:
    v = Vector(VW[k]).normalized(); t = Vector((0, .5, .42)) if k != 's' else Vector((0, 0, .3)); co.location = t + v * 9.0; co.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler(); cam.lens = 135 if k != 's' else 105; sc.render.filepath = OUT + k + '.png'; bpy.ops.render.render(write_still=True)
