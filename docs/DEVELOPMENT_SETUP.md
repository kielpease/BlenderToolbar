# Continue development on another computer

The repository carries the approved 0.1.17 add-on and a snapshot of the current
**toolbar layout only**. No Blender `userpref.blend`, `startup.blend`, scene,
personal file path, or third-party add-on is included in the preset.

## Restore the current toolbar

1. Clone or pull this repository.
2. Install and enable the ZIP in [stable/](../stable/). Use Blender 5.2.5 LTS to
   match the version verified on the work laptop. The declared target remains
   5.2.4 LTS, whose exact runtime check is still outstanding.
3. Find Blender's user configuration directory. In Blender's Python Console,
   `bpy.utils.user_resource("CONFIG")` prints the location. For a standard
   Windows Blender 5.2 profile it is
   `%APPDATA%\Blender Foundation\Blender\5.2\config`.
4. Close Blender. Back up any existing `blender_toolbar/layout.json` in that
   directory. Create the `blender_toolbar` subfolder if necessary.
5. Copy [development-layout.json](../presets/development-layout.json) into that
   subfolder and name the copy **layout.json**.
6. Reopen Blender with BlenderToolbar enabled. Switch an empty area to Text
   Editor and use **Use as Toolbar**, or open an existing workspace that already
   contains a designated toolbar area. The saved JSON loads automatically.
7. Arrange the toolbar where you want it. Save the `.blend` workspace or use
   **File > Defaults > Save Startup File** for future normal launches. That
   command also saves the current scene as the startup scene.
8. With multiple viewports, click or navigate in your intended viewport before
   using a toolbar command. Install and enable your separate Spline Maker
   extension if you want Draw Spline; the toolbar does not bundle it.

The JSON restores commands, IDs, order, icons, labels, separators, Popup flags,
color, height and font size. It does not restore Blender themes, keymaps,
workspace geometry, actual materials, render settings, or other add-ons.
Those belong to Blender's profile or scene and were intentionally left out of Git.

## Update the shared preset

Use **Save Toolbar** in Setup, then copy the resulting `layout.json` from the
user configuration folder over `presets/development-layout.json`. Review the
JSON diff before committing it. Keep scene files and raw preferences out of Git.
The preset is a snapshot; editing it in the checkout does not update an already
running Blender session. Repeat the copy/restart steps to apply a newer snapshot.

Schema 3 requires build 0.1.17 or newer. Versions 1/2 migrate when loaded, but
older add-ons do not understand version 3; keep an older-layout backup before
downgrading. Full Import/Export buttons remain future work.

## Current validation and next builds

Stable 0.1.17 passed five pure layout tests and the isolated Blender
lifecycle/selection/targeting checks. Development 0.1.18 adds two icon-format
tests and a two-window GPU rendering/lifecycle check. Interactive 5.2.5 checks covered perspective viewport selection,
Spline Maker activation/cancellation, and lock Undo/Redo. Exhaustive multiple
window, scaling, overflow, and modal-history checks remain open.

The native icon pass in development 0.1.18 replaces the prototype artwork.
Further work should continue to improve icon-only usability: distinct command
shapes, native icon alignment where supported, clearer tooltips for icon-only
buttons, light/dark theme contrast, and high-DPI readability. Legacy vector strokes remain only as fallbacks when a native asset is unavailable.

## Development hover help: 0.1.19

Installed and checked in Blender 5.2.5 LTS (5f2fd03c4701). Repeated lifecycle
checks cover pending hover timer cancellation and handler cleanup. Interactive
Blender event tests verify the 0.65-second delay, Setup and Spline descriptions,
Edit Mesh requirements, movement/Escape dismissal, and preservation of the
remembered viewport. The help box was visually inspected below the top toolbar.
The installed archive matches the source package; the existing toolbar JSON
was verified byte-for-byte unchanged during installation.

Run `tests/blender_tooltips_gui.py` in a disposable GUI process with
`--factory-startup --enable-event-simulate --python-exit-code 1 --python`.
It copies the local development scene to dist, reports to
`dist/tooltip-verification.json`, and quits after successful checks.

The existing Blender session must restart to load the installed update.
Stable remains 0.1.17. Multi-window tooltip rendering and additional DPI
settings have not yet been runtime-verified for this development build.

## Tooltip placement correction: 0.1.20

Installed and verified on Blender 5.2.5 LTS. Four pure placement tests cover
overlapping top menus and sidebars, a floating redo panel, insufficient room,
and controls outside the content region. The interactive test checks actual
drawn tooltip rectangles against HEADER, TOOL_HEADER, TOOLS and UI region
bounds with region overlap enabled and viewport panels open. Setup, Spline
and Extrude boxes all cleared those controls; delay/dismissal and lifecycle
checks also passed. The current toolbar JSON was unchanged during install.
Multi-window and additional DPI checks remain open; stable remains 0.1.17.

## Close View3D hover help: 0.1.21

Verified on Blender 5.2.5 LTS (5f2fd03c4701). Interactive tests observe actual
WINDOW, HEADER, TOOL_HEADER, TOOLS and UI draw callbacks with panels open;
the measured tooltip-to-button gap was 11 physical pixels at the test scale.
Delay, movement/Escape dismissal, targeting preservation and pending-timer
cleanup passed. The Materials tooltip was visually inspected directly below
its button, above the viewport menu rows. Repeated registration/restoration
checks passed with the additional region hooks. The installed build preserves
the existing toolbar JSON. Non-View3D editors retain the 0.1.20 fallback.

Use `-- --keep-open` after the GUI test script arguments for visual review.
That option periodically simulates a Materials hover in the disposable preview;
close that preview when finished. Without it, the test exits automatically.
Restart the existing Blender session to load 0.1.21. Stable remains 0.1.17.

## Setup spacing: 0.1.22

Visually checked the wider Setup dialog in Blender 5.2.5 LTS with the current
17-entry development layout. Columns align with their headings, action labels
fit, rows and reorder/remove controls have gaps, and all entries plus Save and
Cancel fit the test window. This is a presentation change; schema 3, commands
and configuration persistence are unchanged. Source syntax and package contents
are checked by the existing builder/package verification. Stable remains 0.1.17.

## Customization build: 0.1.24

Verified on Blender 5.2.5 LTS (5f2fd03c4701), not on exact target 5.2.4.

- 17 pure tests: v1/v2/v3 migration, custom command/menu references, bounded
  nesting/cycles, malformed values, script/expression rejection, atomic-write
  failure preservation, icon decoding/rasterization and tooltip placement.
- Baseline Blender lifecycle, partial registration failure, keymaps, selection,
  mode and targeting checks, saved-host reload, pending tooltip/graph timer cleanup,
  and native node-header append/remove cleanup.
- Custom operator search, typed RNA errors, actual cube parameters, unavailable
  operator preservation and identical schema-4 restoration after re-enable.
- Both EEVEE and Cycles controls drew in the GUI. Scene material enumeration and
  unused filtering passed. The exact selected graph stayed pinned across redraw
  independently of the active material, without changing selection.
- Nested custom menus retained viewport context; dismissal ran no command.
  Custom action dialogs opened/canceled. Native Setup/parameter UI was inspected.
- Fresh top-toolbar setup after initial file load; full-window width; header/footer
  hidden; original workspace unchanged; idempotent reuse; failed clone removal;
  cleanup while a construction job was pending.
- 41 assets rendered at 16/28/48 pixels, dark/light, in two windows, repeated after
  re-enable. A neutral-edge assertion verifies Extrude geometry survives.
- Native inspection confirmed a standard Cube glyph, bounded Extrude dropdown
  preview, relevant render controls, and a named Shader Editor showing the selected
  material graph fully framed with no active object. Graph fitting waits for native
  node dimensions and owns a bounded, cancelable timer.

Run the factory/background tests in tests/blender_runtime.py and
 tests/blender_customization_runtime.py. GUI tests are tests/blender_icons_gpu.py,
 tests/blender_workspace_gui.py, and tests/blender_customization_gui.py (the latter
 needs --enable-event-simulate). These create ignored disposable scenes/reports.

Schema 4 is written by Save Toolbar. The 0.1.24 installer preserved the layout
byte-for-byte. The 0.1.25 install backs up layout/preferences, then appends only the
three newly requested creation buttons if absent; existing entries and settings
are verified unchanged.
Restart existing Blender sessions to load the new code. Save Startup File is
explicit; no startup scene is overwritten by installation. Stable and the approved
portable preset remain at 0.1.17. Arbitrary operator/context combinations, other
workspace tilings, linked-library editing, long lists, exact 5.2.4 and additional
DPI/platform/backend combinations still need broader acceptance testing.

## 0.1.25 window checks

Run tests/blender_floating_gui.py with --factory-startup --enable-event-simulate
--python-exit-code 1. It checks independent native windows, original viewport
creation of camera/light/curve, stale-scene rejection, native closure, cancellation,
disable/re-enable and load-handler cleanup. Use tests/blender_customization_gui.py
for both engines, material graphs and custom menus. Runtime version is 5.2.5 LTS;
exact 5.2.4, other platforms and actual multiple-monitor movement remain unverified.

## 0.1.26 verification

Blender 5.2.5 LTS (5f2fd03c4701) passed tests/blender_runtime.py with mixed initial
location/rotation/scale locks, multiple selected objects, quaternion 4D/W locks,
preserved rotation mode/options, and unchanged unselected-object lock flags.
Existing lifecycle, targeting, edit-mode rejection and restoration checks passed.
The 0.1.26 installer backs up preferences/layout and preserves the layout bytes.
Exact 5.2.4 remains unverified.

## 0.1.27 compact panel verification

Verified in Blender 5.2.5 LTS (5f2fd03c4701) on Windows: compact initial frame
sizes and no live-panel confirmation footer; source viewport creation/selection;
stale-scene rejection; native X-equivalent closure and Escape; disable/re-enable,
load handlers and disable while resize/invoke is pending; Rename through the
Apply dispatcher; Setup's single Save Toolbar action writes an isolated JSON file.
Both render engines, selected material graphs, custom menus and editor dismissal
passed the customization GUI suite. The baseline lifecycle/selection/restoration
runtime suite passed. A single Render window was visually inspected without
clipping. Non-Windows sizing, manual resize reflow, exact 5.2.4 and broader monitor/
DPI combinations remain unverified. Installer backups remain local in dist.
