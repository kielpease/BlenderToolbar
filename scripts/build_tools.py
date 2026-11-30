"""Build optional tool ZIPs from authorized local checkouts of the private repos."""

import argparse
import ast
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
TOOLS = {
    'material_browser': ('BlenderMaterialBrowser', 'blender_material_browser'),
    'render_controls': ('BlenderRenderControls', 'blender_render_controls'),
    'object_renamer': ('BlenderObjectRenamer', 'blender_object_renamer'),
}


def build(tool: str, output_directory: Path, projects_directory: Path = ROOT / 'projects') -> Path:
    """Package a private checkout without importing Blender or enabling its add-on."""
    project, package = TOOLS[tool]
    source = projects_directory / project / package
    if not (source / '__init__.py').is_file():
        raise ValueError(f'Clone the authorized private {project} repo into {source.parent} first; see tools/README.md')
    tree = ast.parse((source / '__init__.py').read_text(encoding='utf-8-sig'))
    metadata = next(ast.literal_eval(statement.value) for statement in tree.body
                    if isinstance(statement, ast.Assign) and any(
                        isinstance(target, ast.Name) and target.id == 'bl_info'
                        for target in statement.targets))
    version = '.'.join(map(str, metadata['version']))
    output_directory.mkdir(parents=True, exist_ok=True)
    archive = output_directory / f'{package}-{version}.zip'
    with ZipFile(archive, 'w', compression=ZIP_DEFLATED, compresslevel=9) as output:
        for path in sorted(source.rglob('*')):
            if path.suffix not in {'.py', '.md'}:
                continue
            text = path.read_text(encoding='utf-8-sig')
            if path.suffix == '.py':
                ast.parse(text, filename=str(path))
            entry = ZipInfo(path.relative_to(source.parent).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            entry.external_attr = 0o644 << 16
            output.writestr(entry, text.encode('utf-8'), compress_type=ZIP_DEFLATED, compresslevel=9)
    return archive


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', choices=(*TOOLS, 'all'), default='all')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'dist' / 'tools')
    parser.add_argument('--projects-dir', type=Path, default=ROOT / 'projects')
    args = parser.parse_args()
    for name in TOOLS if args.tool == 'all' else (args.tool,):
        print(build(name, args.output_dir.resolve(), args.projects_dir.resolve()))
