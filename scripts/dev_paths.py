"""Resolve primary development checkouts; never use nested projects/ clones."""
import ast
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = {
    'material_browser': ('BlenderMaterialBrowser', 'blender_material_browser'),
    'object_renamer': ('BlenderObjectRenamer', 'blender_object_renamer'),
    'renderview': ('RenderViewPRO', 'renderview_pro'),
}


def development_root(value=None):
    explicit = value if value is not None else os.environ.get('BLENDER_TOOLS_DEV_ROOT')
    if explicit is not None:
        root = Path(explicit).expanduser().resolve()
        if root == (ROOT / 'projects').resolve() or (ROOT / 'projects').resolve() in root.parents:
            raise ValueError('Nested projects/ checkouts are retired; select the primary development root')
        return root
    for parent in (ROOT.parent, ROOT.parent.parent):
        if all((parent / name).is_dir() for name in ('BlenderMaterialBrowser', 'BlenderObjectRenamer')):
            return parent
    raise FileNotFoundError('Set BLENDER_TOOLS_DEV_ROOT or --development-root to the primary checkout parent')


def checkout(tool, root=None):
    repository, package = TOOLS[tool]
    path = development_root(root) / repository
    if not (path / '.git').exists() or not (path / package / '__init__.py').is_file():
        raise FileNotFoundError(f'Primary {repository} checkout missing at {path}; do not clone into projects/')
    return path


def package_version(tool, root=None):
    _, package = TOOLS[tool]
    tree = ast.parse((checkout(tool, root) / package / '__init__.py').read_text(encoding='utf-8-sig'))
    metadata = next(ast.literal_eval(node.value) for node in tree.body
                    if isinstance(node, ast.Assign) and any(
                        isinstance(target, ast.Name) and target.id == 'bl_info' for target in node.targets))
    return '.'.join(map(str, metadata['version']))
