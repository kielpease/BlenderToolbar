"""Persist only the last announced release per package; never Blender preferences."""

import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from ..core.update_catalog import MAX_ADDONS, version_text


def load(path: Path) -> dict[str, str]:
    try:
        with path.open('rb') as stream:
            raw = stream.read(16385)
        if len(raw) > 16384:
            return {}
        data = json.loads(raw.decode('utf-8'))
        if (not isinstance(data, dict) or type(data.get('schema_version')) is not int
                or data['schema_version'] != 1 or not isinstance(data.get('notified'), dict)
                or len(data['notified']) > MAX_ADDONS):
            return {}
        return {key: version_text(value) for key, value in data['notified'].items()
                if isinstance(key, str) and len(key) <= 64 and version_text(value) is not None}
    except (OSError, ValueError, UnicodeError, RecursionError):
        return {}


def save(path: Path, history: dict) -> None:
    """Atomically save a bounded JSON reminder file, not an installed-package cache."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {'schema_version': 1, 'notified': dict(list(history.items())[-MAX_ADDONS:])}
    temporary = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(payload, stream, sort_keys=True)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
