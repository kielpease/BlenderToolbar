Current test path policy: set BLENDER_TOOLS_DEV_ROOT; no nested clones or standalone Render Controls install is needed. Earlier results below are historical. See tools/README.md.

# Temporary-window continuation verification

Date: 2026-12-17. Windows; Blender 5.2.5 LTS, build `5f2fd03c4701`.
These are development builds, not a stable promotion. Target 5.2.4 and additional
DPI/multi-monitor combinations remain unverified.

Subsequent owner approval on 2026-12-17 promotes Toolbar 1.0.11 and the three
tested companion builds to stable. The development-only statements below record
the earlier testing stage. The stable manifest and per-project stable folders
identify the exact accepted archives. The saved toolbar/startup snapshot has its
own hashes in config/snapshot.json and is checked by tests/blender_shared_snapshot.py.

## Approved icon integration — 1.0.11

Following the window-fix build, the user approved adding the teapot/frame/cyan
opening-arrow icon. OPEN_RENDERVIEW now invokes the optional renderview_pro.open
operator and is placed after Render Settings in the shared layout. An existing
frame buffer is reused; this action does not start a render. Missing add-ons
produce an availability message without importing or enabling them.

The integration GUI check passed with the actual local RenderViewPRO source:
opening from a Text Editor with no selected object or remembered viewport,
reusing the existing window, and handling absent/disabled RenderView PRO.
All 61 icon assets passed GPU checks at 16, 28 and 48 pixels in two windows,
including the cyan accent and a disable/enable cycle. Existing toolbar runtime
checks and all 17 pure tests passed. Logs/reports are under dist/:
renderview-integration.json and native-icon-gpu-verification.json.

Install the 1.0.11 ZIP, then import the updated shared layout and Save Toolbar,
or add Open RenderView Frame Buffer to your existing layout through Setup.
The following sections retain the 1.0.10 window-fix verification record.

## Implementation

- Toolbar dialogs and private companion hosts use `wm.window_new_main` and
  retain the source scene and View Layer, with distinct per-tool ownership.
- Nested toolbar dialogs are raised without always-on-top.
- Focus restoration defers cleanup while another window uses the workspace.
  Deletion verifies the real active marked workspace and checks queued deletion.
  Ordinary workspaces and temporary external viewers are preserved.
- Known new panels are excluded from stale saved-window recovery after enabling.
- Scene Materials keeps a single pinned graph. First-open size comes from the
  source area; existing half-height and saved-size policies are retained.
- Render Settings exposes engine-specific native pass flags and six output-size
  presets. Presets change X/Y only and preserve resolution percentage.

See [ADR 0001](adr/0001-independent-tool-windows.md) for cleanup tradeoffs. A focus
tab can remain while another window uses it. Disable cancels pending cleanup.

## Checks

Blender launches use the disposable-profile runner, working directory `dist/`,
absolute script paths, event simulation, disabled preference saving, captured
logs, and bounded runtime. The runner disables the startup splash; the focus
test also dismisses any existing splash with Escape. Earlier raw-key tests were
intercepted by that splash. The final actual-key check passed.

| Check | Evidence |
| --- | --- |
| Pure tests | Toolbar 17; Renamer 4; Render Settings 6 passed |
| Toolbar background runtime | Lifecycle, partial cleanup, source targeting, modes, commands and restoration passed |
| Companion background runtime | All three independent registration/runtime scripts passed |
| Focus/coexistence | Setup, Action, Menu Designer, Renamer, Materials, Render Settings and RenderViewPRO coexist; actual Space cycles preserve screen/editor identities |
| Nested ordering | Win32 z-order confirms Action and Menu Designer above Setup |
| Source context | Non-default source View Layer retained; ordinary workspaces preserved |
| Load/disable during retirement | Cancels timers without changing the unrelated viewer or ordinary workspaces |
| Actual save/reload | Toolbar fallback and independent Render Settings preserve the normal source workspace and clean up owned panels |
| Toolbar floating lifecycle | Native close, Escape, source commands/rename, load handlers, repeated enable/disable and pending-invoke disable passed |
| Renamer | Current archive passes source selection checks and one-step Undo/Redo |
| Materials | Single pinned graph, half-height first open, resized dimensions survive close/reopen; cleanup passed |
| Render Settings | Both menus opened in Cycles and EEVEE; source-layer pass edits; every preset preserves percentage and unrelated scene |

The original focus test used the local RenderViewPRO working tree declaring
0.0.69, which initially had an unfinished merge. The owner resolved that merge
before publication. Its implementation was unchanged by this window-fix task;
the later publishing step retains the accepted ZIP and adds docs/cache cleanup.

## Reproducing

Set `$checkBlender` to the installed Blender executable and `$checkPython` to its
bundled Python executable. Supply your local RenderViewPRO repository path.

```powershell
& $checkPython scripts/run_blender_check.py tests/blender_window_focus_gui.py --blender $checkBlender --companions --simulate-space --renderview-root <local-RenderViewPRO-repository>
& $checkPython scripts/run_blender_check.py tests/blender_floating_gui.py --blender $checkBlender
& $checkPython scripts/run_blender_check.py tests/blender_runtime.py --blender $checkBlender --background
& $checkPython scripts/run_blender_check.py <development-root>/RenderViewPRO/tests/ui_output_controls.py --blender $checkBlender
& $checkPython scripts/run_blender_check.py <development-root>/BlenderMaterialBrowser/tests/blender_window_size_gui.py --blender $checkBlender
```

Omit `--companions` for the bundled compatibility dialogs. Omit
`--renderview-root` for Blender's native temporary Render window. Omit
`--simulate-space` to exercise deferred focus operator invocation directly;
`--direct` additionally bypasses the invocation queue for diagnosis.

Scripts record JSON reports and logs under ignored `dist/` folders. The runner
treats Python tracebacks as failures even when Blender exits with code 0.

## Delivery and private sources

Local archives: Toolbar 1.0.10, Object Renamer 0.1.17, Scene Materials 0.1.8,
Render Settings 0.1.15. No stable archive changed. The SVG icon concept is
review-only; it has no action-provider integration.

Private continuation sources are in ignored `projects/` clones, not the
pre-existing sibling checkouts. `dist/window-fix-companion-patches.zip` preserves
their diffs, new test files, base commit IDs and restoration instructions.
Keep the bundle private; do not add it or companion ZIPs to this public repo.
Before switching machines, publish the private changes in their repositories
or transfer the private bundle. A public toolbar push does not transfer ignored
companion edits. No commit, push, or stable promotion was performed here.
