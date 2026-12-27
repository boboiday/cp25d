# cp25d - CP vertical 2.5D cartoon shorts (Blender Python CLI)

Style: flat 2D cut-out characters (flat shapes on planes) inside 3D sets
with real lighting, soft shadows and a moving camera. 1080x1920, 30fps.

## Folders
- story/      scripts & story notes
- audio/      voice, music, sfx
- sets/       set builders / .blend sets
- characters/ character definitions
- shots/      shot scripts (test01.py) + .blend
- stills/     PNG stills (frame0001.png = test frame 1)
- draft/      draft renders (test01.mp4)
- final/      final renders
- lib/        cp25d.py helper library (reused by every video)

## Tools check (this VM, 27 Dec 2026)
- Blender 5.3.0: ~/workspace/video-tools-14/blender/blender-5.3.0-linux-x64/blender
- Python 3.12.3: /usr/bin/python3
- ffmpeg 9.1: /usr/bin/ffmpeg
Nothing missing. Install commands if ever needed (Ubuntu/Debian):
  sudo apt install blender python3 ffmpeg
  # or official Blender tarball from blender.org (newer than apt)

## Helper library lib/cp25d.py
- flat_character()  cut-out character, separate head/body/arm_l/arm_r/leg_l/leg_r
                    with neck/shoulder/hip pivots, keyframe-ready
- field_set()       3D set: ground, dirt patch, fences, trees, hills, clouds
- sky() sun_light() gradient sky + sun with soft shadow edge
- depth_layers()    near / middle / far layer empties
- camera_slide()    camera on a path (sideways slide), tracking, soft DOF
- setup_render()    Cycles, 1080x1920, 30fps, denoise
- flat_poly/disc/rect, box/cyl/ball, mat, key_rot/key_loc

## Test 01
Flat worker waving in a field, fence post close to lens (DOF blur),
camera sliding sideways, 5s / 150 frames.
  blender -b --python shots/test01.py -o stills/frame -F PNG -f 1
  blender -b --python shots/test01.py -o draft/frames/f -F PNG -a
Quick QA: CP25D_PCT=25 CP25D_SAMPLES=4 CP25D_DENOISE=0
Full animation renders on GitHub Actions (VM CPU too slow, Eevee needs GPU):
.github/workflows/render.yml, 10 parallel frame chunks, $0 public repo.
