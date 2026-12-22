# Independent companion development

Maintain one primary local checkout per tool. Do not clone source repositories
under Toolbar's ignored `projects/`. Existing nested directories are retained
only until their separately authorized deletion; they are not used by tooling.

`scripts/dev_paths.py` resolves active companions from a shared development root.
Set `BLENDER_TOOLS_DEV_ROOT` to the directory containing BlenderMaterialBrowser,
BlenderObjectRenamer and RenderViewPRO. No machine-specific drive is assumed.
Without an override, the resolver checks Toolbar's parent and grandparent for
the primary checkout layout. Missing primaries produce an error, never a clone
or fallback to projects/. The explicit root wins over the environment.

```powershell
python scripts/build_tools.py --tool object_renamer --development-root <development-root> --output-dir dist/consolidation-check
python scripts/build_tools.py --tool material_browser --development-root <development-root> --output-dir dist/consolidation-check
```

These commands create development ZIPs only, syntax-check all source before
writing, and refuse to replace different bytes at an existing output filename.
`--tool all` selects only the two traditional active companions. RenderView PRO
is built in its owning repository using `scripts/build.ps1`; Spline also keeps
its own extension build/release procedure. No version is incremented here.

Render Controls is retired. RenderView PRO owns rendering/settings; do not build,
install or test the standalone retired package. Its repository, approved release
archives, and historical records are preserved. Published stable manifests and
saved shared configuration snapshots describe earlier releases and are not
current development installation instructions. Use the central Studio catalog.

Toolbar's `blender_tools_runtime.py` checks built active material/rename packages;
`blender_tools_gui.py`, scene-popup and companion focus checks use primary source
checkouts. Use the environment root for all tests; focus checks also accept
`--development-root` and `--renderview-root`. Material Browser's current source
was repaired on main at 0d48167; package source remains identical to approved 0.1.8.
Primary packaging and the combined registration, GUI, scene-reload and companion
Space-key focus checks now pass; no 0.1.9 release is being created.

Render-specific tests now live in RenderView PRO: `ui_output_controls.py`,
`window_settings_reload.py`, and `saved_settings_cleanup.py`. See its consolidation
handoff for coverage and isolated-profile invocation. No production Blender
preferences or startup files should be modified by these checks.

RenderView also owns `test_settings_frames.py`, `test_settings_output.py`,
`settings_runtime.py`, `ui_settings_lifecycle.py`, and `ui_settings_queue.py`.
The retained legacy-data migration probe uses persisted ID properties and requires
no retired add-on installation. Run these through the isolated Blender helper
(pure tests run with unittest). Queue native Escape cancellation remains a manual
variant. No companion ZIP is fetched or installed automatically.
