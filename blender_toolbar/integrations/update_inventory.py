"""Inspect local metadata without importing or changing installed add-ons."""

import ast
from pathlib import Path
from types import ModuleType
import tomllib

from ..core.update_catalog import Installation, version_text

MAX_METADATA_BYTES = 256 * 1024


def _read(path):
    with path.open('rb') as stream:
        data = stream.read(MAX_METADATA_BYTES + 1)
    if len(data) > MAX_METADATA_BYTES:
        raise ValueError('Oversized installed metadata')
    return data.decode('utf-8-sig')


def _version(path, identifier, fallback=None):
    manifest = path.parent / 'blender_manifest.toml'
    try:
        if manifest.is_file():
            data = tomllib.loads(_read(manifest))
            if data.get('id') != identifier or data.get('type') != 'add-on':
                return None
            return version_text(data.get('version'))
        tree = ast.parse(_read(path))
        for statement in tree.body:
            if (isinstance(statement, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'bl_info' for target in statement.targets)):
                info = ast.literal_eval(statement.value)
                return version_text(info.get('version')) if isinstance(info, dict) else None
    except (OSError, ValueError, SyntaxError, UnicodeError, RecursionError):
        pass
    return version_text(fallback)


def discover(identifiers, addon_roots, extension_roots, modules, enabled_modules):
    """Roots/modules are snapshots supplied by Blender's main thread.

    extension_roots entries are (directory, repo module name, repo enabled).
    Disabled repositories are inspected too, since their files are installed.
    """
    identifiers = set(identifiers)
    found = {}

    def add(identifier, module_name, path, kind, repo_enabled=True):
        path = Path(path)
        module = modules.get(module_name)
        attributes = vars(module) if isinstance(module, ModuleType) else {}
        loaded_path = attributes.get('__file__')
        loaded_here = bool(loaded_path and Path(loaded_path).resolve() == path.resolve())
        info = attributes.get('bl_info', {}) if loaded_here else {}
        fallback = info.get('version') if isinstance(info, dict) else None
        found[(module_name, str(path.resolve()))] = Installation(
            identifier, module_name, _version(path, identifier, fallback),
            bool(repo_enabled and loaded_here and module_name in enabled_modules), kind)

    # Includes development-path modules enabled through Blender, without importing
    # any disabled package or traversing arbitrary names from sys.modules.
    for name, module in tuple(modules.items()):
        parts = name.split('.')
        identifier = parts[-1]
        if identifier not in identifiers or not (name == identifier or (len(parts) == 3 and parts[0] == 'bl_ext')):
            continue
        path = vars(module).get('__file__') if isinstance(module, ModuleType) else None
        if path:
            add(identifier, name, path, 'Extension' if name.startswith('bl_ext.') else 'Traditional add-on')
    for root in addon_roots:
        for identifier in identifiers:
            for path in (Path(root) / identifier / '__init__.py', Path(root) / (identifier + '.py')):
                if path.is_file():
                    add(identifier, identifier, path, 'Traditional add-on')
    for directory, repo, enabled in extension_roots:
        for identifier in identifiers:
            folder = Path(directory) / identifier
            if (folder / 'blender_manifest.toml').is_file():
                add(identifier, f'bl_ext.{repo}.{identifier}', folder / '__init__.py',
                    'Extension' if enabled else 'Extension (repository disabled)', enabled)
    return tuple(found.values())
