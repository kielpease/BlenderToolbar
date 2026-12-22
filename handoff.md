Current development checkout policy: one primary checkout per tool. Use `scripts/dev_paths.py` and tools/README.md. Nested projects/ cloning and standalone Render Controls instructions below are historical, not active dependencies.

# BlenderToolbar handoff

## Resumed on 2026-12-17

Release follow-up: the owner approved stable promotion and pushes for the project
updates, plus the latest saved toolbar configuration and saved startup scene/
workspace. The stable manifest now names Toolbar 1.0.11, Renamer 0.1.17,
Scene Materials 0.1.8 and Render Settings 0.1.15. RenderView PRO 0.0.69 and
Parametric Primitives 0.1.18 retain their existing stable versions. config/ holds
the 49-entry saved toolbar and the December 9 startup.blend, with integrity hashes.
This authorization supersedes the earlier no-publication notes below.

Follow-up: the user approved the teapot/frame/cyan-arrow concept and requested
integration. Development 1.0.11 adds OPEN_RENDERVIEW and the shared layout button.
RenderView PRO stays optional. See config/README.md for applying the new layout;
existing installed personal layouts are not automatically replaced.

The home handoff was recovered in commit 74a8013. This continuation uses ignored
local clones under `projects/BlenderObjectRenamer`, `projects/BlenderMaterialBrowser`,
and `projects/BlenderRenderControls`. Their private edits are not part of a
public toolbar commit. Existing sibling checkouts and RenderViewPRO's unfinished
merge were left untouched.

Independent-window hosting and actual simulated Spacebar focus cycles passed
in Blender 5.2.5 LTS (`5f2fd03c4701`), alongside the local RenderViewPRO working
tree declaring 0.0.69. Both panels-open-before-focus and panels-open-inside-focus
were exercised. Fresh-profile tests must dismiss the startup splash, which
otherwise consumes shortcuts before editor keymaps see them.

The proposed deferred cleanup initially deleted the wrong workspace. It now
activates and verifies the marked cleanup workspace before invoking delete,
waits for queued deletion, and preserves ordinary workspaces. Temporary external
viewers are excluded from modeling-window restoration on disable. See
[ADR 0001](docs/adr/0001-independent-tool-windows.md).

Source View Layer preservation, new-panel recovery protection, companion host
edits and Render Settings pass/preset menus are implemented for development.
Build versions: Toolbar 1.0.10, Object Renamer 0.1.17, Scene Materials 0.1.8,
Render Settings 0.1.15. Stable archives remain unchanged.

Iteration ZIPs, reports/logs, the original icon concept, and the private
companion patch bundle are under ignored `dist/`. Icon integration was added
in the 1.0.11 follow-up above. No commit, push, or stable promotion is included.
Before switching machines, publish the
private changes in their repositories or transfer the private patch bundle;
pushing only this public repo will not transfer ignored companion edits.

See [verification](docs/WINDOW_FIX_VERIFICATION.md) for evidence and commands.

## Original home-machine handoff (historical)

Workspace: D:/Work/BlenderFiles/BlenderToolbar/BlenderToolbar. Read AGENTS.md
and docs/TEMPORARY_WINDOW_HANDOFF.md first. The Windows runtime used for this
work is Blender 5.2.5 LTS, build 5f2fd03c4701.

## Requested work

- Toolbar: keep floating panels intact through the Spacebar Viewport Focus
  cycle. Bring Custom Action and other nested panels in front of Toolbar
  Preferences. Provide a RenderView PRO icon mockup for review.
- Renamer, Materials Browser, Render Settings: test the same Spacebar cycle.
- Render Settings: add a render passes dropdown and common output size presets.

## Reproduced

A disposable GUI probe reproduced the window ownership issue with Toolbar
Preferences, Custom Action, Renamer, Materials Browser, and Render Settings
open alongside RenderView PRO. The five tool windows were children of the main
window. Entering Viewport Focus replaced their editors with viewport editors.
On restoring after opening the tools in the focused workspace, their original
screens were lost. RenderView PRO retained its Image Editor. It uses a
parentless temporary render window and rebinds compatible replacement screens.

The probe and its baseline logs are under the system temp directory in
toolbar-window-handoff-9c30d2b7-a4a0-4ffd-bc76-b6bec02b7332. The probe calls
viewport_focus.toggle directly. A final test should also send Space through
Blender's event simulation and verify the shortcut itself.

## Work in progress

- Toolbar actions/floating.py, Renamer and Render Settings _shared/floating.py,
  and Materials Browser actions.py now try wm.window_new_main instead of area
  duplication. The new frames are intended to be parentless. Their selected
  editor is maximized inside the new frame. This change has not been run in
  Blender yet. Verify that Blender retains the existing source scene, view
  layer, editor state, window size and close behavior. Verify that opening any
  tool leaves the main window and the RenderView PRO window intact.
- Toolbar actions/viewport_focus.py now defers deletion of a focus workspace
  while any other window still uses it. It restores the main window to its
  source workspace immediately and queues cleanup once the secondary windows
  close. Verify that the workspace context override deletes the intended
  workspace, that no ordinary workspace is removed, and that load and disable
  clean up timer state. An outstanding concern is a visible focus tab remaining
  while a secondary window is open. Check whether a safer supported API can
  avoid this if the probe shows that it matters.
- Toolbar actions/native_windows.py and actions/floating.py now raise an owned
  child panel once its UI has opened, using Win32 z-order without always-on-top.
  Verify real z-order with Toolbar Preferences and Custom Action, and exercise
  another nested panel if practical.
- Materials Browser window_size.py keeps the prior half-height and remembered
  dimensions behavior. It uses the source area dimensions for the first-open
  size because the independent window starts as a copy of the main window.
  Verify half-height, resize and persistence again.
- Render Settings ui.py has a provisional Render Passes menu and Size Presets
  menu. The presets set resolution X and Y and retain resolution percentage.
  The passes menu uses the active View Layer. Verify the property names, test
  Cycles and EEVEE, and omit controls the current engine cannot use. Check that
  the popup updates the original scene and view layer.
- dist/renderview-pro-icon-mockup.svg is an SVG concept with a viewport frame,
  eye, and sparkle. Share it as a mockup for review. Toolbar integration is
  pending approval.

## Finish and verify

1. Inspect git status in the Toolbar repo and each independent project.
   Preserve the existing AGENTS.md and docs/agents edits in the Toolbar repo.
   The current task's edits are local. No commit, push, stable promotion, or
   updated install ZIP was completed for this batch.
2. Run the revised GUI probe in a disposable Blender profile. Test panels open
   before entering focus and panels opened inside focus, with RenderView PRO
   open in both cases. Verify frame identity, content, source selection or
   scene, close and reopen, and cleanup. Change the probe from printing state to
   asserting behavior. Run the relevant existing GUI and runtime scripts as well.
3. Exercise Render Settings dropdowns and the actual preset operator. Confirm
   that changing a pass affects only the source View Layer.
4. Produce test ZIPs in dist after verification. Toolbar starts at 1.0.10,
   Renamer at 0.1.16 and Materials Browser at 0.1.7. Render Settings was bumped
   from 0.1.14 to 0.1.15 in the local edits. Check version assertions before
   building. Each project has scripts/build_addon.py. Use the bundled Python
   under C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin.
   Copy companion test ZIPs into the Toolbar dist folder as appropriate.

The independent projects are in projects/BlenderObjectRenamer,
projects/BlenderMaterialBrowser and projects/BlenderRenderControls. The
RenderView PRO source was read from D:/Work/BlenderFiles/RenderViewPRO for the
probe. Use a disposable profile and working directory for Blender runs.
