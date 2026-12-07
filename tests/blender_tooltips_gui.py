"""Interactive hover/dismiss verification using Blender's test event API."""
from pathlib import Path
from time import monotonic
import json
import sys
import bpy
import addon_utils

bpy.context.preferences.use_preferences_save = False
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
module = addon_utils.enable('blender_toolbar',default_set=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'BlenderToolbar-dev.blend'))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'dist/Tooltip-preview-0.1.21.blend'))
from blender_toolbar.ui import text_host,tooltips
from blender_toolbar.actions import viewports
window=bpy.context.window_manager.windows[0]
host=next(a for a in window.screen.areas if text_host.is_toolbar(a.spaces.active))
region=next(r for r in host.regions if r.type=='WINDOW')
phase=-1
report={'blender':bpy.app.version_string,'addon_version':list(module.bl_info['version']),
        'checks':[], 'passed':False}
(ROOT/'dist/tooltip-verification.json').write_text(json.dumps(report,indent=2))
last_box = None
seen_regions = set()
original_box = tooltips._rounded_box

def capture_box(shader, left, bottom, width, height, radius, color):
    global last_box
    original_box(shader, left, bottom, width, height, radius, color)
    if color[0] == 0.055:
        region = bpy.context.region
        last_box = (region.as_pointer(), (left, bottom, left+width, bottom+height),
                    bpy.context.area.as_pointer(), region.type)
        seen_regions.add(region.type)

tooltips._rounded_box = capture_box

def verify_clearance():
    assert last_box is not None
    target_area = next(a for a in window.screen.areas if a.as_pointer() == last_box[2])
    target_region = next(r for r in target_area.regions if r.as_pointer() == last_box[0])
    assert target_area.type == 'VIEW_3D'
    x1,y1,x2,y2 = last_box[1]
    # All region callbacks paint the same box in window coordinates.
    window_top = y2 + target_region.y
    gap = tooltips._pending.bounds[1] - window_top
    # The editor boundary and host button padding may add a few pixels.
    assert 0 <= gap <= 12 * bpy.context.preferences.system.ui_scale, (gap, last_box)
    assert {'HEADER', 'TOOL_HEADER', 'WINDOW'} <= seen_regions, seen_regions
    report.setdefault('anchor_checks',[]).append({'gap':gap,'regions':sorted(seen_regions)})


def move(action):
    with bpy.context.temp_override(window=window,area=host,region=region):
        bounds=next(b for a,_,_,_,b in text_host._toolbar_layout(bpy.context)[0] if a==action)
    x=int(region.x+(bounds[0]+bounds[2])/2)
    y=int(region.y+(bounds[1]+bounds[3])/2)
    window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
def tick():
    global phase
    try:
        if phase==-1:
            # Visibility updates require a live window context after file load.
            with bpy.context.temp_override(window=window):
                bpy.context.preferences.system.use_region_overlap = True
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    with bpy.context.temp_override(window=window,area=area):
                        area.spaces.active.show_region_ui = True
                        area.spaces.active.show_region_toolbar = True
                        area.spaces.active.show_region_tool_header = True
        elif phase==0:
            assert tooltips._pending is None
            move(None)
        elif phase==1:
            assert tooltips._visible and tooltips._pending.lines[0]=='BlenderToolbar Setup'
            verify_clearance()
            report['checks'].append('delayed setup hover from actual mouse event')
            remembered=dict(viewports._targets)
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=region.x+20,y=region.y-100)
            report['remembered']=remembered
        elif phase==2:
            assert tooltips._pending is None
            assert viewports._targets==report.pop('remembered')
            report['checks'].append('leave dismisses without changing viewport target')
            move('ADD_SPLINE')
        elif phase==3:
            assert tooltips._visible and tooltips._pending.lines[0]=='Draw Spline'
            verify_clearance()
            report['checks'].append('spline command description')
            window.event_simulate(type='ESC',value='PRESS')
            window.event_simulate(type='ESC',value='RELEASE')
        elif phase==4:
            assert tooltips._pending is None
            report['checks'].append('Escape dismisses')
            move('EXTRUDE')
        elif phase==5:
            assert tooltips._visible and 'Requires: Edit Mesh' in tooltips._pending.lines, repr((tooltips._visible,tooltips._pending))
            verify_clearance()
            report['checks'].append('edit-mode requirement')
            tooltips.clear()
            assert not bpy.app.timers.is_registered(tooltips._reveal)
            report['checks'].append('timer cleanup')
            move('ADD_SPLINE')
        elif phase==6:
            assert tooltips._visible
            report['passed']=True
            (ROOT/'dist/tooltip-verification.json').write_text(json.dumps(report,indent=2))
            print('TOOLTIPS_VERIFIED',report,flush=True)
        elif phase>6:
            if '--keep-open' in sys.argv:
                move('MATERIALS')
                return 2.0
            tooltips.clear()
            bpy.ops.wm.quit_blender()
            return None
        phase+=1
        return 2.5 if phase<=6 else 2.0
    except Exception as error:
        report['error']=repr(error)
        (ROOT/'dist/tooltip-verification.json').write_text(json.dumps(report,indent=2))
        import traceback
        traceback.print_exc()
        return None
bpy.app.timers.register(tick,first_interval=3)
