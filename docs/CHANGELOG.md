## Unreleased development consolidation

- Resolve primary source checkouts and retire standalone Render Controls build/test dependencies; preserve relevant rendering coverage in RenderView PRO. No software release or version change.

# Changelog

## 1.0.12 - Stable - 2026-12-22

- Add a shared bottom gap, divider, and Blender Output Properties heading in full-width toolbar popups to separate tool inputs/actions from Blender's default Format and output panels.
- Prefer enabled package versions when duplicate installations exist. A disabled legacy Spline copy no longer reports an update when the active Spline extension is current; disabled copies remain visible for review.
- Use Toolbar Setup's full-width host for Stable Add-on Updates, independent of the Clean Sidebar preference. Show package/version summaries, put compatible updates first, and emphasize outdated installed versions with theme alert color.
- Add opt-in startup checks and manual stable catalog checks in preferences and Toolbar Setup.
- Show installed traditional add-ons and extensions, enabled/disabled state, available versions, Blender compatibility, and manual download links.
- Validate published schema 1 catalogs and HTTPS links; compare numeric versions, never checksum changes.
- Keep networking outside Blender in a bounded helper process; poll on the main thread and stop owned timers/processes on disable.
- Suppress repeated startup notices using an atomic local reminder file. Missing packages remain available for manual installation without startup alerts.
- Add offline fixtures and focused catalog, metadata, compatibility, notification, failure, helper-process, and Blender adapter checks.
- Promote after 39 pure tests, the background lifecycle check, and the offline update UI/helper-process test passed on Windows Blender 5.2.5 LTS (5f2fd03c4701). Exact 5.2.4 and live catalog/download checks remain outstanding. Shared layout and startup snapshots are unchanged.

## 1.0.11 - Stable - 2026-12-17

- Add Open RenderView Frame Buffer with the approved teapot-in-a-frame icon and cyan opening arrow.
- Launch the optional RenderView PRO add-on lazily; show a clear message when it is not enabled.
- Place the new button after Render Settings in the shared home/laptop layout, preserving existing button identities and render commands.
- Refresh the shared configuration from the owner's saved 49-entry layout and include the explicitly requested saved startup scene/workspace, with checksums and restoration instructions.
- Promote the tested window-fix companion builds in their own repositories: Scene Materials 0.1.8, Render Settings 0.1.15, Object Renamer 0.1.17.

## 1.0.10 - Development

- Open floating toolbar panels in independent main windows and retain their source View Layer.
- Restore Viewport Focus without replacing tool windows; defer focus-workspace deletion while another window uses it, and verify the real deletion target before cleanup.
- Preserve newly opened panels during stale-window recovery immediately after enabling the add-on.
- Pass Alt mouse input through during placement and show live dimensions for Rectangle Curve and Plane. Ctrl anchors the drag at the center.
- Start Parametric Rectangle Curve in drag mode with Parametric Primitives 0.1.7.

## 1.0.9 - Stable

- Show the current scene World above object materials in the built-in Materials browser and open its shader graph in World mode.

## 1.0.8 - Development

- Show a right-edge overflow menu for toolbar actions that do not fit. Hidden actions keep their configured order and popup behavior.

## 1.0.7 - Development

- Register the Tube icon and use it for Add Parametric Tube.

## 1.0.6 - Development

- Preserve custom operator parameters when applying row or JSON edits.
- Use full-width Properties windows for custom action and menu editors.
- Add Origin to Center of Mass with the Pivot Cursor icon.

## 1.0.5 - Development

- Add a toolbar action for the standalone Parametric Tube.

## 1.0.4 - Development

- Give the Add Parametric Cone action its own icon.

## 1.0.3 - Development

- Move parametric primitive generation and drag placement into the optional standalone Parametric Primitives add-on.
- Preserve existing toolbar action IDs and launch the add-on lazily.

## 1.0.2 - Development

- Add an optional Beveled Edges section to parametric boxes, cylinders, and cones, with Width, Segments, and Profile.
- Label cylinder and cone dimensions and segments explicitly in the modifier.

## 1.0.1 - Development

- Use the main 3D Viewport when no valid recent viewport is available after loading a file.
- Drag parametric Box, Plane, UV Sphere, Cylinder and Cone on world X/Y and edit the generated modifier.
- Add length, width and segment controls for planes and boxes. Smooth curved faces on spheres, cones and cylinders.

## 1.0.0 - Stable - 2026-12-06

- First stable BlenderToolbar release. Drops the prototype label and warning while retaining the existing add-on identity and layout format.
- Includes native Open and Save, isolation and edit controls, modifier shortcuts, world-aligned drag placement, parametric primitives, and the updated icons from 0.1.53 through 0.1.59.

## 0.1.59 - Development

- Use a classic two-reel movie camera icon for Add Camera.

## 0.1.58 - Development

- Align Plane and Rectangle drag placement to world X/Y at the 3D cursor height.

## 0.1.57 - Development

- Add parametric mesh and curve primitives with persistent Geometry Nodes modifier controls.
- Open Toolbar Setup in the full-width Properties host.

## 0.1.56 - Development

- Add a native Save File action and make existing plain Save commands work without a remembered viewport. Unsaved files open the native Save As dialog.

## 0.1.55 - Development

- Show the Modifiers tab and activate the newly added modifier.
- Drag to size Add Plane and Add Rectangle Curve. Keep separate at-cursor actions.

## 0.1.54 - Development

- Add Isolate Selection, Add Mirror Modifier, Toggle Edit Mode, Vertex/Edge/Face Select, and Open File actions.
- Add the approved isolation and pen-nib spline icons, sort the icon picker, and hide duplicate render and material actions from new button searches.

## 0.1.53 - Development

- Activate Add Box Tool at startup in the largest non-camera viewport when no viewport has been used.
- Expose Render Tile Size for Cycles in Render Settings.

## 0.1.52 - Development - 2026-12-01

- Open Blender?s active config folder from Toolbar Setup and choose or reset the Windows startup splash PNG.

## 0.1.51 - Development - 2026-12-01

- Cap the initial Toolbar Setup height and enlarge the Rename Objects button.

## 0.1.50 - Development - 2026-12-01

- Restore the compact floating editor host to avoid opening a duplicate main Blender window.

## 0.1.49 - Development - 2026-12-01

- Open floating panels in independent Blender windows so Viewport Focus can switch or restore the main workspace while panels stay open.
- Preserve the original viewport layout when opening a panel from a focused workspace.

## 0.1.24 - Development - 2026-11-28

- Repair Extrude edge rasterization and native dropdown preview sizing; use a standard cube icon.
- Expand the icon catalog with 20 additional general-purpose Blender glyphs.
- Add registered-operator search, validated parameter rows/JSON, custom actions and menu designer.
- Add ordered commands/separators/submenus and schema-4 persistence with v1/v2/v3 migration.
- Open Materials as a scene browser with selected pinned node graph; preserve full Properties access.
- Open Render as engine-aware Cycles/EEVEE controls with shared output settings.
- Automatically build a full-width top toolbar in a workspace copy with header/footer hidden.
- Preserve existing JSON during install; Save Toolbar writes v4. Stable remains 0.1.17.

## 0.1.23 - Development - 2026-11-28

- Restore three vertical dots for the toolbar Setup button.
- Preserve the expanded Setup dialog, tooltip behavior and toolbar settings.

## 0.1.22 - Development - 2026-11-28

- Widen Setup to 960 UI pixels and align headings with proportioned columns.
- Add row/column spacing and separate reorder/remove controls.
- Simplify Popup checkboxes and separate list controls from appearance settings.
- Preserve current toolbar layout and schema 3; stable remains 0.1.17.

## 0.1.21 - Development - 2026-11-28

- Anchor View3D tooltips directly below toolbar buttons.
- Paint above native viewport controls using supported region draw hooks.
- Retain clear-space fallback for other editors and preserve toolbar layouts.

## 0.1.20 - Development - 2026-11-28

- Avoid tooltip occlusion by overlapping viewport menus, tools, sidebars and HUD panels.
- Fit and wrap help within unobstructed editor space; hide boxes that cannot fit.
- Preserve toolbar layouts and schema 3; stable remains 0.1.17.

## 0.1.18 - Development - 2026-11-28

- Use Blender's installed tool artwork, including the exact Spline Maker pen icon.
- Bundle a pinned subset of native UI SVGs with upstream source/license notices.
- Increase icon size and show native previews in the existing icon chooser.
- Own and clean up CPU previews and shared GPU caches; retain fallbacks for missing assets.
- Preserve existing layouts and schema 3; add named icon choices for remaining modeling actions.
- Verify 21 native assets at three sizes, two foregrounds, and two windows across disable/enable.

Installed/tested on Blender 5.2.5 LTS; stable remains 0.1.17.

## 0.1.17 - Approved stable prototype - 2026-11-27

- Configurable actions, searchable action picker, icon-only buttons and per-button command popups.
- Full floating Materials, Render Settings and 3D Viewport editors.
- Lazy optional Spline Maker drawing integration with missing-provider feedback.
- Selected-object mesh conversion, Undo/Redo, transform gizmos, rename and translation locks.
- Movable separators and optional group labels; up to 32 entries.
- Last-interacted same-window viewport targeting without a modal startup watcher.
- Explicit ordered registration and reverse/partial cleanup.
- Layout schema 3 with v1/v2 migration, validation and atomic writes.
- Portable development toolbar JSON snapshot and cross-computer setup instructions.
- Reproducible standard-library ZIP builder.

Verified runtime: Blender 5.2.5 LTS, build `5f2fd03c4701`. Syntax, five pure
layout tests, isolated background lifecycle/selection/targeting checks, and
selected interactive checks passed. Exact target 5.2.4, exhaustive multi-window,
scaling/overflow and modal/undo coverage remain open. This is a traditional
add-on prototype; broader distribution/license decisions remain pending.

The user approved replacing the single stable 0.1.14 ZIP with 0.1.17. Improved
icons and icon-only usability are priorities for the next builds.

## 0.1.19 development â€” Hover help

- Add delayed dark hover boxes with command names, descriptions, mode
  requirements and popup behavior; include Setup and skip separators.
- Keep help non-interactive, respect Show Tooltips, dismiss on leave/click/Escape,
  and release timers and drawing hooks on load/disable.
- Preserve schema 3, layouts and stable 0.1.17.

## 0.1.25 development

- Open Setup, render/material panels, command launchers and custom editors/menus
  in independent native windows with an OS close X and original viewport targeting.
- Tighten icon-to-label spacing and center the pair; shorten long labels to fit.
- Add Camera, rectangular Area Light and closed rectangle curve commands, with
  pinned native light and rectangle icons. Schema 4 and stable 0.1.17 remain unchanged.

## 0.1.26 transform locks

The existing lock/unlock buttons now set all location, rotation and scale axis
locks for selected editable objects in Object Mode, including rotation W. Labels
and tooltips say Lock/Unlock All Transforms. Stored action and operator IDs stay
unchanged so existing layouts and menus continue working. Rotation mode and the
4D rotation display option are preserved; unselected objects are unaffected.
Stable remains 0.1.17.

## 0.1.27 development

- Choose compact initial floating-panel sizes on Windows before rendering controls.
- Remove redundant Close/Cancel footers; use native X or Escape to close live panels.
- Keep a single Save/Apply/Rename action on editors, using normal operator execution.
- Preserve source viewport dispatch, layout schema and existing saved layout bytes.
- Other platforms retain the duplicated editor's initial size. Stable stays 0.1.17.

## 0.1.28 development

- Add standalone Material Browser, Render Controls and Object Renamer 0.1.0 builds.
- Bundle a generic, separately namespaced window host into each independent ZIP.
- Add F3 entry points and optional toolbar integration without changing saved IDs.
- Retain built-in fallback actions when independent tools are disabled or absent.
- Add package-level independence, coexistence, material/rename and GUI checks.
- Stable remains 0.1.17; new packages are local development builds.

## 0.1.29 development

- Fix Materials, Render and Rename being blocked by the viewport-choice warning
  immediately after loading a scene with multiple viewports.
- Remove the same unnecessary viewport dependency from full editor launchers.
- Support fallback material node graphs launched from non-viewport source editors.
- Preserve explicit modeling targets and the current portable layout.

## 0.1.30 development

- Remove the unnecessary viewport-click requirement from all seven built-in Add
  commands, including Camera and Plane, after opening a scene.
- Preserve cursor placement, mesh Edit Mode additions, native mode guards, and
  the optional creation command-popup path.
- Keep viewport targeting for commands that depend on the view.

## 0.1.31 development / standalone tools 0.1.1

- Give Windows popup frames their corresponding tool/command/menu titles.
- Remove hidden Text Editor header, footer and sidebar reveal arrows inside popups.
- Preserve the normal OS frame, source workspace and global UI preferences.
- Recover owned temporary screens after file loading and add-on enable.
- Keep standalone packages independent; stable remains 0.1.17.

## Render Controls 0.1.2 (Toolbar remains 0.1.31)

- Added a large top Render button, default current-frame render, custom inclusive
  frame lists/ranges and full scene range with step.
- Added scene-stored render camera choice and fixed-camera jobs despite timeline
  camera cuts; restore temporary frame/camera/marker/output changes afterward.
- Added status and stop-after-current-frame control; native cancel skips pending
  frames. Custom/all output frame-numbered images with validated input.
- Recorded future V-Ray integration. Retained docked toolbar arrows by request.

## Object Renamer 0.1.2 (Toolbar remains 0.1.31)

- Added literal prefix/suffix fields and a configurable starting counter.
- Added an eight-row scrollable Current/Proposed Name list, refreshed explicitly
  after source selection changes. Rejected input leaves the panel open.
- Preserved active-first ordering, single-object unnumbered defaults and one-step
  Undo/Redo; optional numbering is available for a single object.

## Object Renamer 0.1.3

Added Number Position (before/after suffix) and Number Separator (dot, underscore,
none). The default follows the user's requested LeroyBadBrown.001 format: suffix
followed by a dot and number. The earlier underscore-before-suffix format remains
selectable. Starting count, optional single numbering, preview and Undo stay intact.

## Independent tool follow-up: separator defaults and live materials

- Renamer 0.1.4 defaults to underscore with numbering after the suffix.
- Render Controls 0.1.3 adds a scene-stored multi-frame separator, underscore by
  default, with dot/none options and retained explicit frame padding. Use PNG
  sets PNG explicitly; existing scene output formats remain saved scene settings.
- Material Browser 0.1.2 adds a live Shader Editor sidebar with all object-slot
  materials in the scene, filtering/unused toggle, refresh and one-click graph
  switching without changing object selection. No graph copies are created.

## Scene Materials 0.1.3 / Render Settings 0.1.4

Materials now opens the native Shader Editor directly, without the intermediate
material-list popup. The Scene Materials sidebar defaults to the left and graph
framing reduces node display scale by approximately 35%. Empty-material scenes
remain usable. Render window/F3 label is Render Settings; its PNG shortcut button
is removed. Native new-scene PNG defaults and saved scene formats are preserved.
Renamer, toolbar layout/schema and stable are unchanged.

## Approved stable promotion ? 2026-11-30

The user approved committing/pushing and stable promotion of Toolbar 0.1.31,
Scene Materials 0.1.3, Render Settings 0.1.4 and Object Renamer 0.1.4. The public
stable folder contains only toolbar archives, with 0.1.17 retained for rollback.
Each private tool repo owns its implementation and approved stable ZIP/checksum.
Public integration build tooling reads authorized local private checkouts; it
does not publish extraction copies. No raw preferences, startup blend files or
new personal layouts are included. Actual tested Blender remains 5.2.5 LTS;
exact 5.2.4 verification is open. See stable/manifest.json for the snapshot.

## Development 0.1.32 and companion updates

- Setup uses a selected row and fixed Up/Down controls for repeated moves.
- Toolbar buttons launch on mouse release to avoid opening a panel while a
  viewport mouse gesture can still start.
- Scene Materials 0.1.4 adds persistent unassigned materials and assignment to
  the source viewport selection. Shader graphs use native framing.
- Object Renamer 0.1.5 can open without a selection in Object Mode and pick
  an editable object from the source scene.
- Render Settings 0.1.5 temporarily applies one material to the render job's
  view layers and restores the previous overrides when the job ends.
- Blender 5.2.4 LTS background checks covered registration, repeated reorder,
  object picking, material creation and assignment, and override restoration.
  Live popup drag behavior and rendered override output remain to be checked.

## Development 0.1.33 and companion updates

- Fixed reorder controls resolve the selected button ID on every click.
- Add Boolean Modifier targets the active selected editable mesh in Object Mode.
- Scene Materials 0.1.5 includes unassigned materials by default and opens the
  native sidebar on its default side without a deferred flip.
- Setup, Object Renamer 0.1.6, and Render Settings 0.1.6 request taller windows
  and fit their frames into the current Windows monitor work area.

## Development 0.1.34 and companion updates

- Select newly added buttons and separators and keep Up/Down below the list.
- Add object joining and separation of selected mesh or curve geometry.
- Reduce initial Setup, Renamer 0.1.7, and Render Settings 0.1.7 window heights.
- Put Material Override below the locked camera in its own section.
- Request a native popup layout refresh after resizing. Actual scroll behavior
  in a resized window still needs live verification.

## Development 0.1.37 and companion updates

- Host floating controls in a persistent native editor with a vertical
  scrollbar so the top remains reachable after a window resize.
- Move Save Toolbar to the top of Setup and give it a larger button.
- Object Renamer 0.1.10 and Render Settings 0.1.10 use the same scrollable host.

## Approved beta baseline

- Promote Toolbar 0.1.38, Scene Materials 0.1.5, Object Renamer 0.1.11, and
  Render Settings 0.1.11. These builds are the starting point for multi-machine
  beta testing.
- Keep native scrolling in the floating controls and remove the previous
  active-tool strip by hosting them in the Properties Output tab.
- Publish the companion archives in their respective private repositories.

## Development 0.1.39

- Press Space over a 3D Viewport to expand a rectangular viewport group while
  keeping the toolbar and other editors visible. Press Space again to restore
  the original workspace layout.
- The shortcut can be disabled in BlenderToolbar's add-on preferences.

## Development 0.1.40

- Add Open Blender Preferences, Link Objects (Set Parent), and Unlink Objects
  (Clear Parent) to the toolbar Action picker.
- Linking uses the active selected object as parent. Linking and unlinking use
  Blenderâ€™s keep-transform options.

## Development 0.1.41

- Raise the combined button and separator limit from 32 to 128.
- Explain in Setup when a layout reaches the limit.

## Development 0.1.42â€“0.1.43

- Add a configurable viewport-focus shortcut and portable layout import/export.
- Add native Box, UV Sphere, Inset Faces, and Bevel tools to the action picker.
- Save button corner radius, hover highlight, and optional icon tint with the
  toolbar layout.

## Development 0.1.44

- Add the approved outline SVGs, including the Render teapot, Render Settings
  teapot with gear, and distinct Link and Unlink chains.

## Development 0.1.45

- Size labeled buttons to their text and icon.
- Show measured and required toolbar content height in Setup.

## Development 0.1.46

- Extend the approved SVG outline style to the remaining toolbar icons.
- Add Save, Join, Separate, Grid, Snap, Mirror, and mesh selection icons.

## Development 0.1.47

- Add Clean Sidebar as an alternative floating-window layout for
  BlenderToolbar-owned windows. The sidebar has native scrolling and can be
  widened by dragging its left edge.

## Development 0.1.48

- Pause Viewport Focus while a toolbar-owned floating window is open. Blender
  can otherwise repurpose the popup when it changes to the focus workspace.
