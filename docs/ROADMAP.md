# Development roadmap

The Text Editor host prototype is underway. Remaining behavior requires
architecture approval. Versions below are milestones, not released software.

## Stable update checks 1.0.12 (2026-12-22)

The user authorized and promoted 1.0.12's opt-in startup notification and manual
catalog review/download feature. Published schema 1 validation, numeric versions,
compatibility, disabled/missing inventory, deduplicated reminders, and bounded
offline-safe transport are implemented. See [UPDATE_CHECKS.md](UPDATE_CHECKS.md)
for tests and remaining manual acceptance checks. Stable toolbar/startup snapshots
are unchanged. BlenderStudioSetup catalog publication remains a separate release
step because #STABLE does not authorize publishing a GitHub Release. See [repository handoff](agents/repository-handoff.md).

## Phase 0 — Architecture and scaffold

- Inspect the repository and investigate the official Blender 5.2 Python API.
- Establish documentation, module boundaries, and inert package entry points.
- Review the UI host, configuration contract, persistence, context, and packaging.

Exit: architecture explicitly approved. Scaffold creation alone does not close
this gate. No toolbar behavior belongs in this phase.

## Phase 1 — v0.1: Toolbar Foundation

- [x] Choose a designated Text Editor area as the toolbar host in stock Blender.
- [ ] Approve the remaining architecture decisions for v0.1, including
  operator context across editors and configuration and storage.
- [ ] Prototype opt-in toolbar mode in stock Blender 5.2.4 LTS. Check area
  resizing, overflow, UI scaling, and multiple windows. Verify other Text Editor
  areas continue to work normally. Record the exact build and findings before
  expanding UI work.

  Background verification on Blender 5.2.4 LTS (cd5dc428cce1) passed opt-in,
  preservation of another editor's text, saved UI reload, exit, and a repeat
  registration cycle. A user test also confirmed that Blender restored the
  toolbar in the top area automatically after saving the startup workspace and
  relaunching. Input, resizing, overflow, scaling, and multi-window checks remain.
  The user also confirmed that clicking Add Cube in prototype 0.1.1 creates a
  cube in Blender.
  The user confirmed 0.1.3 works after 0.1.2 crashed at startup. Version 0.1.3
  restores position-based viewport targeting. Last-interacted targeting remains
  open and needs an interactive startup check before another prototype build.
- [ ] Define the canonical ordered layout, stable button IDs, built-in icon
  defaults, and validation rules. Check model and validation behavior outside Blender.
- [ ] Implement ordered registration and reverse cleanup for classes and UI hooks.
  Verify that repeated enable/disable and a partial registration failure leave
  no classes or callbacks behind.
- [ ] Implement built-in operator resolution, RNA property validation, and
  availability feedback. Check poll in the intended viewport context, recheck
  on click, and preserve invoke versus execute behavior.
- [ ] Render buttons in layout order and add controls to add, delete, edit, and
  reorder them. Validate edits before applying them and preserve button IDs
  across label changes and reordering.
- [ ] Add simple popup menus and operator property dialogs using the approved
  action descriptors. Verify confirmation and cancellation in Blender.
- [ ] Save and load the user layout using the approved storage and autosave
  policy. Verify that toolbar mode, button edits, and order survive a restart
  with the workspace saved via Save Startup File.
- [ ] Run the v0.1 acceptance checks in stock Blender 5.2.4 LTS across
  representative modes, narrow viewports, and multiple windows. Record the
  exact build, results, and any known limitations.

Acceptance: a designated Text Editor area displays a resizable horizontal
toolbar. Toolbar mode, button edits, and order survive restart. Valid actions run in the
intended context; unavailable
actions explain why; menus/dialogs behave correctly, including cancellation.
Repeated enable/disable leaves no callbacks/classes behind. Validate narrow
viewports, multiple windows, and representative modes on Blender 5.2.4.
Record the host prototype outcome before expanding UI work.

## Phase 2 — v0.2: Portable layouts

- Finalize/version the public JSON contract and export/import user layouts.
- Add transactional validation, atomic writes, and clear import errors.
- Define migrations, unsupported-version rejection, and replacement semantics.

Acceptance: export/import round trips preserve IDs, order, and action properties;
invalid files leave the active layout intact. Missing providers retain their
definitions. Shared files contain no arbitrary Python execution mechanism.

## Phase 3 — v0.3: Custom icons and usability

- Add portable custom icon references and managed preview resources.
- Improve overflow, labeling, tooltips, and layout editing based on usage.

Acceptance: missing assets fall back safely; previews are released on disable;
layout sharing and UI scaling remain usable. No generated preview IDs are saved.

## Phase 4 — v0.4: Optional integrations

- Formalize adapter capabilities and document integration registration.
- Add specific integrations only when their APIs and user requirements are known.

Acceptance: clean startup in stock Blender and working toolbar functionality with
every external add-on absent. Providers can disappear without losing layouts.
V-Ray and BlenderSpline remain optional; no specific adapter is promised.

## Phase 5 — Release hardening

- Complete distribution format, license, manifest/metadata, and installation docs.
- Exercise upgrades, storage failures, lifecycle recovery, and compatibility.
- Publish a validation record naming the exact Blender build and known limits.

Acceptance: a reproducible package installs and passes the documented manual
matrix on Blender 5.2.4 LTS. Broader Blender support requires separate evidence.


## Local 0.1.16 development verification (2026-11-27)

Scoped approval covers the requested Popup control, Spline Maker drawing,
Convert to Mesh, and full floating Materials / Render Settings editors.
The work-laptop build was installed and checked in Blender 5.2.5 LTS
(5f2fd03c4701); this does not close the broader 5.2.4 acceptance matrix.

Passed: syntax; four pure Python migration/validation/atomic-write regression
tests outside Blender; three enable/disable cycles; saved host restoration;
version-1 layout migration preserving IDs; Popup flag round-trip; selected
curve conversion to mesh; missing Spline Maker operator feedback; installed
source matching the build; isolated interactive Spline Maker invocation and
cleanup; command popup invocation without immediate action execution. Full Material and Render Properties windows were
also observed interactively from their toolbar buttons.

Still open: full multi-window/mode/scaling/overflow coverage, interactive
confirmation and dismissal of every action, lifecycle while a command popup
is open, and exact target Blender 5.2.4 verification. Transient command popups
are launchers; they do not expose every target operator's parameters.


## Local 0.1.17 verification (2026-11-27)

Scoped work: movable separators with optional group labels; Undo/Redo; transform
gizmos; selected editable-object rename and location lock/unlock; last-interacted
viewport targeting; selected-object conversion checks. Tested on Blender 5.2.5
LTS (5f2fd03c4701), preserving the user's current top-toolbar workspace.

Passed: five pure layout regression tests (v1/v2 migration, separator and Popup
round trips, invalid candidate rejection, atomic-write failure preservation);
background lifecycle repetition, simulated partial-registration cleanup, owned
keymap/handler removal, two-view targeting and stale target rejection, selected
multi-object locks/rename, curve and mesh conversion with an unselected curve
unchanged, Object/Edit Mode checks, and saved host restoration/cache reset.
Interactive input verified actual pass-through selection, perspective-view
Spline Maker targeting and cancellation, and one-step lock Undo/Redo. The installed
source matches the built ZIP. Tests are in tests/test_layout.py and
tests/blender_runtime.py; generated scenes and local install ZIPs remain ignored.

Still open: exact 5.2.4 testing; exhaustive multi-window/keyboard-only targeting;
all modal-action/undo combinations; overflow and scaling coverage. Group headers
are separators with labels, not collapsible or nested containers.


## Approved stable promotion and next-build priority (2026-11-27)

The user approved 0.1.17 as the single stable prototype and requested a portable
snapshot of the current toolbar layout for another development computer.
`presets/development-layout.json` is the approved JSON snapshot. Raw preferences,
startup workspaces and scenes remain outside Git. See DEVELOPMENT_SETUP.md.

**Priority for the next builds: better icons.** Improve distinctness and visual
consistency across undo/redo, transform, spline, mesh, material/render and lock
commands. Check icon-only tooltips, light/dark contrast and high-DPI scaling.
Investigate supported native icon rendering before expanding custom assets.
This icon work is planned, not implemented or runtime-verified.

Stable promotion does not close the remaining architecture, packaging/license,
5.2.4, multi-window, scaling/overflow or modal-history acceptance items above.


## Development 0.1.18 - native icon pass (2026-11-28)

Implemented: exact Spline Maker pen artwork; installed Blender tool assets for
transform and modeling commands; official SVG glyphs for history, locks,
materials/render, rename, viewport and Setup; larger icon rendering and native
chooser previews. Existing schema-3 layouts remain unchanged. Source and license
notices accompany the fixed native SVG subset; stable 0.1.17 is unchanged.

Passed on Blender 5.2.5 LTS (5f2fd03c4701): seven pure tests; repeated resource
load/unload; missing/unrecognized tool-icon fallback; partial registration
cleanup; prior selection/context/conversion/restoration checks; all 21 assets
rendering at 16/28/48 pixels with dark/light foregrounds in two windows, repeated
after disable/enable; visible toolbar and chooser inspection.

Still open: exact 5.2.4 and other graphics backends, actual high-DPI/theme matrix,
more icon-only tooltip improvements, optional wider library browsing, and approval
before stable promotion. The GPU host remains; native UI buttons are not claimed.

### Hover help development follow-up (0.1.19)

Implemented delayed Blender-style help for GPU toolbar buttons, using action
descriptions and mode requirements. Native engine integration and automatic
keymap shortcut lookup are not implemented. Very small editor regions and
platform-specific DPI scaling remain limits to review.

### Tooltip placement correction (0.1.20)

Implemented avoidance of overlapping headers, tools, sidebar and HUD regions.
A clear-space placement policy replaces the prior WINDOW-only clamp. Extremely
small unobstructed regions may suppress a tooltip. Native tooltip engine and
keymap shortcut lookup remain deferred.

### Close tooltip anchoring (0.1.21)

The View3D path paints a button-anchored help box through the supported region
draw hooks, including headers and sidebars. The previous distant clear-space
placement remains as the fallback for other editor types. Further multi-window,
DPI and region-border seam checks remain open. Stable remains 0.1.17.

### Setup spacing (0.1.22)

Widened the settings dialog and added consistent column widths, row spacing and
gaps around list editing controls. Checked the current 17-entry layout in
Blender 5.2.5. Longer layouts and additional screen/DPI sizes remain to review.

## Development 0.1.24 - approved customization

Implemented the user-approved customization design: registered operator search,
parameter rows/advanced JSON, reusable commands, ordered custom menus and submenus,
schema-4 migration/validation, compact Cycles/EEVEE controls, scene materials and
pinned node graphs, automatic full-width toolbar creation in a workspace copy.
Repaired tool-art rasterization and dropdown previews; expanded selectable artwork.

Verified on Blender 5.2.5: pure regression suite; baseline lifecycle/restoration;
custom command lookup/execution/type errors; missing operator preservation; menus
and nested submenu context/dismissal; both engine panels; material discovery and
exact pinned graph independent of active material; fresh workspace creation,
idempotent reuse, failure rollback and timer cleanup; 41 assets at 16/28/48 pixels
in two windows before/after re-enable. Exact 5.2.4, exhaustive operator contexts,
other workspace tilings, long-list UI and DPI/platform combinations remain open.
Stable remains 0.1.17; no automatic startup-file overwrite or new stable promotion.

## 0.1.25 development follow-up

Implemented native floating hosts for Setup/settings/custom menus, tighter toolbar
icon/text layout, and Camera/rectangular Area Light/closed rectangle curve actions.
Native titles remain Text Editor and panel window placement is session-only.
Acceptance checks include source viewport dispatch and native closure/resource
cleanup. Exact 5.2.4, multi-monitor/DPI coverage and stable promotion remain open.

0.1.25 runtime checks passed on Blender 5.2.5 LTS (5f2fd03c4701): three independent
native panel windows; creation of camera, rectangular Area Light and closed poly
curve in the original viewport at the cursor; source scene mismatch rejection;
native closure preserving other windows; Escape, disable/re-enable and load
handler cleanup. Temporary screen text references require public datablock removal
with do_unlink=True after the owned window closes. Both engine panels, material
pinning/framing, nested menus, cancellation and all 43 icon assets also passed.
The 17 pure tests and baseline lifecycle/context/restoration checks passed.
Actual multiple-monitor movement and exact 5.2.4 remain unverified.

## 0.1.26 transform locks

The existing lock/unlock buttons now set all location, rotation and scale axis
locks for selected editable objects in Object Mode, including rotation W. Labels
and tooltips say Lock/Unlock All Transforms. Stored action and operator IDs stay
unchanged so existing layouts and menus continue working. Rotation mode and the
4D rotation display option are preserved; unselected objects are unaffected.
Stable remains 0.1.17.

## 0.1.27 compact panel follow-up

Implemented compact Windows frame sizing and native keep-open panels without
redundant Close/Cancel controls. Pending resize/invoke is bounded and canceled on
disable. Non-Windows sizing, manual resize reflow, exact 5.2.4 and wider DPI/monitor
coverage remain open; stable remains 0.1.17.

## 0.1.28 independent tools

Separated Material Browser, Render Controls and Object Renamer into independent
source folders and build targets, with privately bundled common window support.
Toolbar has optional lazy dispatch and retains compatibility fallbacks. No layout
migration, new startup workspace or stable promotion is part of this change.
Private independent repositories and local checkouts were created after the
standalone verification; public release remains a subsequent decision. Current build
and verification details are in tools/README.md and DEVELOPMENT_SETUP.md.

## 0.1.29 scene-load regression

Scene window launchers no longer consult modeling viewport history. Regression
coverage reloads an actual saved fixture, checks cleared target history, opens
standalone/fallback scene panels and full editors, and verifies modeling still
requires explicit viewport selection. Stable remains 0.1.17.

## 0.1.30 object creation regression

All built-in Add commands now operate without remembered viewport history.
Regression coverage checks actual file reload, multiple/no viewport layouts,
cursor placement, Edit Mode mesh additions and the optional creation popup.
Viewport-dependent gizmos and interactive tools retain their targeting policy.
Stable remains 0.1.17.

## 0.1.31 popup window polish

Implemented owned Windows captions and clean popup editor chrome with public
APIs. Verification covers title reset repair, hidden regions, source workspace
preservation and save/reload cleanup. Other-platform captions, wider DPI/monitor
coverage and exact 5.2.4 remain open. Stable remains 0.1.17.

## Render Controls 0.1.2

Implemented a prominent Render launcher, Single/Custom/All frame selection,
bounded frame parsing, scene-stored camera choice and camera-locked sequential
native still renders. Custom/All save image sequences. V-Ray support is a future
optional adapter requiring installed-version API research and separate runtime
verification on the work machines. Viewport-capture rendering, movie assembly and
render-farm/distributed queues remain outside this change. Docked toolbar arrows
are retained at the user's choice. Stable remains 0.1.17.

## Object Renamer 0.1.2

Implemented prefix/suffix/start-number controls and a vertical scrollable preview
for the editable selection. Source selection changes require Refresh before Apply.
Exact 5.2.4, exhaustive naming-collision/DPI coverage and distribution/licensing
remain open. Stable remains 0.1.17.

## Object Renamer 0.1.3

Implemented configurable number placement and separator, defaulting to the user's
suffix-before-dot-number example. No stable promotion or remote push is included.

## Independent tool scene controls follow-up

Implemented underscore defaults in Renamer/render sequences, render scene-format
persistence with explicit Use PNG, and the approved live material-list sidebar.
All-graphs-on-one-canvas visualization and V-Ray remain future work. Toolbar
version/stable are unchanged; this is not a stable promotion or remote push.

## Scene Materials 0.1.3 / Render Settings 0.1.4

Implemented direct graph launch, left scene list and a measured 35% node-scale
reduction. Render presentation uses the simpler name and no PNG shortcut; PNG for
factory scenes and per-scene format persistence follow native Blender behavior.
The earlier standalone material-list popup is removed from the default workflow.
Renamer and stable remain unchanged.

## Approved stable promotion ? 2026-11-30

The user approved committing/pushing and stable promotion of Toolbar 0.1.31,
Scene Materials 0.1.3, Render Settings 0.1.4 and Object Renamer 0.1.4. The public
stable folder contains only toolbar archives, with 0.1.17 retained for rollback.
Each private tool repo owns its implementation and approved stable ZIP/checksum.
Public integration build tooling reads authorized local private checkouts; it
does not publish extraction copies. No raw preferences, startup blend files or
new personal layouts are included. Actual tested Blender remains 5.2.5 LTS;
exact 5.2.4 verification is open. See stable/manifest.json for the snapshot.

## Future light properties panel

Show ray visibility and light linking controls for the selected light object
in the same Light Data Properties panel.

## Temporary-window continuation — 2026-12-17

Resume the RenderViewPRO handoff before the future light panel. Development
1.0.10 uses independent panel frames, preserves the source View Layer, and
defers deletion of a focus workspace while a viewer still uses it. Cleanup
verifies the real workspace before deletion and excludes unrelated temporary
viewers from modeling-window restoration.

Private companion continuations: Object Renamer 0.1.17, Scene Materials 0.1.8,
Render Settings 0.1.15, including pass/output-size menus. Actual Spacebar cycles,
nested panel ordering, and source-context preservation passed on Blender 5.2.5
LTS. See [verification](WINDOW_FIX_VERIFICATION.md). Icon integration, stable
promotion, exact 5.2.4, wider DPI/multi-monitor coverage, and repository
publication remain separate steps.

The owner subsequently approved stable promotion and pushes on 2026-12-17.
Toolbar 1.0.11 and the three companion builds are the accepted stable snapshots.
The requested saved startup scene/workspace and current toolbar layout are
allowlisted under config/ with restoration instructions and checksums.
