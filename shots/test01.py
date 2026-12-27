"""Test 01: flat character in a 3D field, blurry fence post near lens,
camera sliding sideways. 5s, 1080x1920, 30fps (150 frames)."""
import bpy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import cp25d as c

FRAMES = 150
c.clear_scene()
_pct = int(os.environ.get('CP25D_PCT', '100'))
c.setup_render(1080, 1920, fps=30, frames=FRAMES,
               samples=int(os.environ.get('CP25D_SAMPLES', '8')))
bpy.context.scene.render.resolution_percentage = _pct
if os.environ.get('CP25D_DENOISE') == '0':
    bpy.context.scene.cycles.use_denoising = False
c.sky()
c.sun_light()
c.depth_layers(near_y=-2.2, middle_y=0.0, far_y=7.0)
c.field_set()

char = c.flat_character('worker', loc=(0, 0, 0), scale=1.0)
char['root'].parent = c.LAYERS['middle']

# wave: right arm raises and waves, head tilts, gentle bob
for f, deg in ((1, -9), (30, -145), (50, -118), (70, -145), (90, -118),
               (110, -145), (135, -60), (150, -9)):
    c.key_rot(char['arm_r'], f, deg)
for f, deg in ((1, 0), (45, -6), (95, 5), (150, 0)):
    c.key_rot(char['head'], f, deg)
for f, z in ((1, 0.0), (38, 0.035), (75, 0.0), (113, 0.035), (150, 0.0)):
    c.key_loc(char['root'], f, (0, 0, z))
for f, deg in ((1, 9), (75, 14), (150, 9)):
    c.key_rot(char['arm_l'], f, deg)

c.camera_slide(start=(-0.65, -6.6, 1.55), end=(0.65, -6.6, 1.55),
               target=(0, 0, 1.05), frames=FRAMES, lens=34,
               fstop=1.6, focus_dist=6.6)

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root, 'shots', 'test01.blend'))
print('CP25D_TEST01_SCENE_OK')
