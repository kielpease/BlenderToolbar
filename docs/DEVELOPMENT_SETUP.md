Current development checkout policy: one primary checkout per tool. Use `scripts/dev_paths.py` and tools/README.md. Nested projects/ cloning and standalone Render Controls instructions below are historical, not active dependencies.

# Continue development on another computer

The repository carries the approved stable beta and a snapshot of the
**toolbar layout only**. No Blender `userpref.blend`, `startup.blend`, scene,
personal file path, or third-party add-on is included in the preset.

## Restore the current toolbar

1. Clone or pull this repository.
2. Install and enable the ZIP in [stable/](../stable/). Targeted beta checks
   ran in Blender 5.2.4 LTS. Use the version listed in the release manifest
   when reproducing a test.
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

## 0.1.28 independent-tool verification

Actual runtime: Blender 5.2.5 LTS (5f2fd03c4701), Windows. Built ZIPs were extracted
into ignored test directories and imported before BlenderToolbar. Each tool passed
three register/unregister cycles with no toolbar import, leaked host handlers,
timers or canvases. Combined registration passed; material use counts and selected
rename semantics passed independently. Toolbar routing preferred enabled tools,
returned to built-in operators after disable, and preserved its layout snapshot.

The standalone GUI suite passed all three windows with BlenderToolbar absent;
scene material filtering and selected pinned graph with selection unchanged;
Cycles and EEVEE drawing and actual scene engine update; Rename Apply; disabling
Material Browser while Render and the native graph remain usable; Escape and
pending-disable cleanup. The existing toolbar runtime suite also passed at 0.1.28.
The installer verified all four installed package payloads against their ZIPs,
enabled each add-on, verified optional routing, backed up preferences locally and
preserved the current saved layout bytes.

Source/build instructions are in tools/README.md. The independent packages are
0.1.0 development builds. Exact 5.2.4, other platforms, broader DPI/monitor coverage,
all operator/mode combinations, new stable promotion and public packaging/license
acceptance remain open. Three private GitHub repositories were created after package verification, with
independent local checkouts under ignored projects/. Each exported project passed
its own build, factory/background runtime test and disposable GUI smoke test.

The separate tests/blender_renamer_undo_gui.py exercises the built Renamer package's
Apply action and a single Undo/Redo pair, plus temporary canvas cleanup. This check
covers explicit nested data-edit recording rather than relying on UNDO metadata
alone. It uses a disposable GUI scene and needs no event-simulation flag.

Initial separate repository commits:

- BlenderMaterialBrowser: 08ebcb1
- BlenderRenderControls: 35c3626
- BlenderObjectRenamer: ceabfb1

All three main branches were pushed and their remote hashes checked. The original
public BlenderToolbar remote remains at the previously published 0.1.27 commit;
the local optional integration is installed as 0.1.28. Independent packages are
installed/enabled as 0.1.0. Public release/licensing and sharing remain separate.

## 0.1.29 new-scene popup regression

Blender 5.2.5 LTS (5f2fd03c4701) passed tests/blender_scene_popups_gui.py. The test
saves/reloads a disposable scene with two 3D Viewports and a toolbar, verifies that
load cleared viewport history, then opens the three enabled standalone panels
without a viewport click. With those packages disabled, fallback panels open even
with no 3D Viewport; the selected material graph opens from a Node Editor source.
Full Material/Render Properties and a new 3D Viewport window also open without
recording a modeling target. Add Cube remains blocked until an explicit viewport
is remembered, then succeeds. Baseline lifecycle, targeting, selection, mode and
workspace restoration checks passed at 0.1.29. Independent tool packages are
unchanged; only the toolbar needs upgrading. Exact 5.2.4 remains unverified.

## 0.1.30 object creation regression

Blender 5.2.5 LTS (5f2fd03c4701) passed the expanded actual-file-reload GUI test.
All seven built-in creation actions create the expected object type at (3,4,5)
without viewport history, both with two viewports and with none. Rectangular
Area Light and closed rectangle-curve shape checks pass. Mesh Plane addition in
Mesh Edit Mode adds geometry to the active mesh without another object; Camera
still rejects that mode. The separate tests/blender_create_popup_gui.py confirms
opening a Camera launcher creates nothing until Run, then creates the camera in
the source scene without viewport history. Baseline lifecycle/selection/mode/
restoration checks pass at 0.1.30. Existing scene-panel regressions remain covered.
The saved layout is preserved; standalone packages require no changes. Exact
5.2.4 remains unverified.

## 0.1.31 named, clean floating windows

Toolbar 0.1.31 and the three standalone tools 0.1.1 were built and installed on
Windows with Blender 5.2.5 LTS (5f2fd03c4701). Native titles follow the panel or
custom menu, and owned canvas editors use the supported fullscreen-area mode
inside their normal OS frames to suppress header/sidebar reveal arrows. The
source workspace and global region-visibility preference remain unchanged.

Disposable GUI checks passed for all three standalone tools and toolbar fallback
windows, including title repair after Blender resets a caption, native close,
Escape, repeated registration, pending cleanup, source context and Rename
Undo/Redo. Visual inspection of Render Controls confirmed the named OS frame,
normal close button and absence of editor reveal arrows. Save/reload checks passed
for standalone and fallback panels; a fresh process enabling the add-on after
loading a file with a saved panel also cleaned up that temporary window.

The baseline toolbar and independent-tools runtime suites passed. Installation
verified each installed payload against its ZIP and preserved the saved layout
bytes. Existing open Blender processes need a restart to load these changes.
Exact Blender 5.2.4 and other platforms remain unverified; native caption naming
currently uses Windows APIs. Stable remains 0.1.17. This update was not pushed.

## Render Controls 0.1.2 verification

Actual runtime: Blender 5.2.5 LTS (5f2fd03c4701), Windows. Three pure frame-policy
tests passed. Factory background checks passed repeated registration/cleanup,
RNA availability and actual save/reload of mode, custom list and camera choice.
The existing built-package runtime and standalone GUI suites passed with Render
Controls 0.1.2 and the unchanged Material Browser/Renamer 0.1.1. The independent
window GUI suite passed source preservation, titles, native close and cleanup.

The disposable render queue test rendered actual tiny images in EEVEE and Cycles.
It verified custom frames 1,2,4; current frame 6; all frames 1,3,5 using step 2;
fixed camera despite a marker at frame 2; launch through the floating panel and
closing that panel while queued; stop after frame 10; rejection of malformed
ranges, video sequence output and a scene without cameras; and restoration of
frame/subframe, camera, camera-marker bindings and output path. A separate run
with --manual-cancel and normal native input verified Escape in the native render
window cancels frame 20, skips frames 21/22 and completes cleanup. The default
automated run checks the cancellation handler signal without native input.

Visual inspection confirmed the large top Render button, compact frame-mode row,
frame text, camera picker and image/video media-type controls. The saved toolbar
layout and application reveal-arrow preference are preserved. Exact 5.2.4,
other platforms, broad DPI/monitor coverage and V-Ray remain unverified. No new
stable promotion or remote push is included.

## Object Renamer 0.1.2 verification

Actual runtime: Blender 5.2.5 LTS (5f2fd03c4701), Windows. Three pure naming tests
passed affixes, spacing, counter zero, rollover beyond 999, optional single-object
numbering and invalid input. Factory runtime passed independent registration,
batch naming, unaffected unselected names and single numbering. The built-tools
runtime passed independence and optional toolbar routing with versions Material
Browser 0.1.1, Render Controls 0.1.2 and Renamer 0.1.2.

The independent GUI lifecycle check passed. The built Renamer Apply test passed
a 20-object affixed batch starting at 10, a rejected stale selection, refresh
without losing fields, an empty refreshed selection and one-step Undo/Redo of
the entire batch. Visual inspection confirmed Current/Proposed columns and native
scrolling beyond the first eight rows. No user scene was modified by these tests.
Exact Blender 5.2.4 and broader DPI/monitor coverage remain unverified.

## Object Renamer 0.1.3 verification

Blender 5.2.5 LTS (5f2fd03c4701), Windows: four pure naming tests passed including
LeroyBadBrown.001/.002, legacy underscore-before-suffix output, no separator,
counter rollover and invalid format rejection. Independent runtime passed exact
example execution and the legacy choice; built-package registration/routing passed.
The GUI lifecycle and 20-object Apply/Refresh/empty-selection/Undo/Redo checks passed
with LeroyBadBrown.001 through .020. Preview and execution share the same formatter.
The window grows by 50 pixels to accommodate the two new selectors. Exact 5.2.4
and broader DPI coverage remain unverified.

## Scene separators and live material browser verification

Blender 5.2.5 LTS (5f2fd03c4701), Windows. Object Renamer 0.1.4 defaults to
underscore; the 20-object batch/Refresh/empty-selection/one-step Undo/Redo GUI
check passed. Four pure naming tests and the independent runtime checks passed.
Render Controls 0.1.3 passed three pure output-template tests, native frame_path
expansion with extensions and explicit padding, PNG selection, and saved/reloaded
EXR format plus separator preservation. Actual tiny EEVEE/Cycles queue renders
passed underscore custom frames, dot-separated scene-range frames and no-separator
output, while preserving camera-lock/restoration and stop/cancel-handler checks.

Material Browser 0.1.2 passed original-tree editing, switching without source
selection or active-slot changes, visible sidebar category, scene/unused lists,
Refresh, separate windows, deferred Undo/Redo identity repair and disable preserving
native editors. Visual inspection with 16 materials confirmed readable list names
beside the original live graph. The combined built-package registration/routing
and GUI suites passed; per-tool caches, timers and handlers remain isolated.
Only disposable scenes were used. Exact 5.2.4 and broader DPI/platform coverage
remain unverified. Stable and the approved portable layout snapshot are unchanged.

## Direct Scene Materials 0.1.3 / Render Settings 0.1.4 verification

Actual runtime: Blender 5.2.5 LTS (5f2fd03c4701), Windows. Direct material launch,
left UI-region alignment and measured fit-scale ratio 0.65 passed in a disposable
GUI. Live original-tree switching/edits, source selection preservation, separate
windows, Refresh and Undo/Redo recovery also passed. An explicitly empty-material
scene opened its native graph and empty left list, and native close preserved the
source workspace. No intermediate floating material-list canvas is created.

The combined built-package GUI and background registration/routing suites passed.
The Render Settings native caption/lifecycle check passed, and background tests
confirmed its RNA label, factory PNG format and preserved saved EXR format. The
Use PNG button is removed from draw; its old operator remains internal for existing
custom action compatibility. Renamer 0.1.4 is unchanged. Exact 5.2.4 and wider DPI/
platform coverage remain unverified. Stable and portable layout are unchanged.

Installation readback confirmed Scene Materials 0.1.3 and Render Settings 0.1.4
load enabled in a fresh normal-preferences Blender process. Installed payloads
match their archives and independent builds, and saved toolbar layout bytes are
unchanged. The actual-file-reload scene launcher/object-creation regression also
passed with the direct material editor workflow.

## Approved stable promotion ? 2026-11-30

The user approved committing/pushing and stable promotion of Toolbar 0.1.31,
Scene Materials 0.1.3, Render Settings 0.1.4 and Object Renamer 0.1.4. The public
stable folder contains only toolbar archives, with 0.1.17 retained for rollback.
Each private tool repo owns its implementation and approved stable ZIP/checksum.
Public integration build tooling reads authorized local private checkouts; it
does not publish extraction copies. No raw preferences, startup blend files or
new personal layouts are included. Actual tested Blender remains 5.2.5 LTS;
exact 5.2.4 verification is open. See stable/manifest.json for the snapshot.

## Shared home/laptop configuration ? 2026-12-02

The user copied the home desktop config to the laptop and requested a tracked
sync folder. config/ captures that supplied schema-4 layout (37 entries,
36-pixel buttons) and the original 501x250 SSI_Splash PNG. Both files were copied
byte-for-byte. Layout validation and an in-memory Import Layout/snapshot roundtrip
passed in installed BlenderToolbar 0.1.52 on Blender 5.2.5 LTS. The existing
profile JSON was unchanged by verification. No startup or full-preference file
was saved by this check.

The shared folder is explicitly allowlisted and excludes raw preferences,
startup scenes and histories. The README documents source Export Layout, Git
push/pull and destination Import Layout/Save Toolbar. The per-user Windows splash
path still needs Choose Startup Splash on each destination computer. The old
presets/development-layout.json snapshot is retained for historical reference.
