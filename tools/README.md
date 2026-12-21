# Optional independent tools

The implementations and stable ZIPs live in separate private repositories.
Access to those repositories is required to download or build them. No private
implementation or independent-tool archive is published in the public toolbar repo.

| Repository | Stable | F3 command |
| --- | --- | --- |
| [BlenderMaterialBrowser](https://github.com/kielpease/BlenderMaterialBrowser/tree/main/stable) | 0.1.8 | Scene Materials |
| [BlenderRenderControls](https://github.com/kielpease/BlenderRenderControls/tree/main/stable) | 0.1.15 | Render Settings |
| [BlenderObjectRenamer](https://github.com/kielpease/BlenderObjectRenamer/tree/main/stable) | 0.1.17 | Rename Selected Objects |
| [BlenderParametricPrimitives](https://github.com/kielpease/BlenderParametricPrimitives/tree/main/stable) | 0.1.23 | Add > Parametric Primitives |

Install the individual ZIPs through Blender Preferences > Add-ons > Install from
Disk, enable each tool, then restart Blender. The toolbar's existing action IDs
launch enabled tools lazily; disabled/absent tools retain bundled compatibility
panels. There is no automatic installation or enablement.

For development, clone authorized repositories into ignored `projects/` folders
with the names above. Each has its own README, AGENTS.md, package, build script,
tests and stable archive. They are independent workspaces and have no runtime
dependency on BlenderToolbar or a separate shared library.

```powershell
git clone https://github.com/kielpease/BlenderMaterialBrowser.git projects/BlenderMaterialBrowser
git clone https://github.com/kielpease/BlenderRenderControls.git projects/BlenderRenderControls
git clone https://github.com/kielpease/BlenderObjectRenamer.git projects/BlenderObjectRenamer
python scripts/build_tools.py
```

The convenience builder reads those private checkouts and writes `dist/tools/`.
Use `--tool material_browser`, `--tool render_controls` or `--tool object_renamer`
to build one, or `--projects-dir` for another checkout location. It imports no
Blender modules and does not enable anything. Build each tool within its own
project with `python scripts/build_addon.py` if preferred.

Optional integration tests consume those built ZIPs:

```powershell
blender --background --factory-startup --python-exit-code 1 --python tests/blender_tools_runtime.py
blender --factory-startup --enable-event-simulate --python-exit-code 1 --python tests/blender_tools_gui.py
```

Runtime evidence is recorded in [development setup](../docs/DEVELOPMENT_SETUP.md).
Do not commit local preferences, blend files, caches or the private checkouts.
