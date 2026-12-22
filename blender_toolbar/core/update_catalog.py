"""Validate the published studio catalog and compare versions without Blender."""

from dataclasses import dataclass
import ipaddress
import json
import re
from urllib.parse import urlsplit

MAX_CATALOG_BYTES = 512 * 1024
MAX_ADDONS = 128
_IDENTIFIER = re.compile(r'[a-z][a-z0-9_]{0,63}\Z')
_VERSION = re.compile(r'[0-9]{1,6}(?:\.[0-9]{1,6}){0,3}\Z')


class CatalogError(ValueError):
    """The remote document is not a supported published release catalog."""


def version_key(value) -> tuple[int, int, int, int]:
    """Compare numeric components, padding omitted components with zero."""
    if isinstance(value, str):
        if not _VERSION.fullmatch(value):
            raise CatalogError('Expected a numeric dotted version')
        parts = tuple(int(part) for part in value.split('.'))
    elif isinstance(value, (tuple, list)):
        if not 1 <= len(value) <= 4 or any(type(part) is not int or not 0 <= part <= 999999 for part in value):
            raise CatalogError('Invalid installed version')
        parts = tuple(value)
    else:
        raise CatalogError('Version is unavailable')
    return parts + (0,) * (4 - len(parts))


def version_text(value) -> str | None:
    try:
        version_key(value)
    except CatalogError:
        return None
    return value if isinstance(value, str) else '.'.join(str(part) for part in value)


def https_url(value) -> str:
    """Accept absolute HTTPS URLs, never credentials, controls or alternate schemes."""
    if (not isinstance(value, str) or not 1 <= len(value) <= 2048
            or any(ord(char) <= 32 or ord(char) == 127 for char in value)
            or any(char in value for char in '\\<>"`')):
        raise CatalogError('Invalid HTTPS download link')
    try:
        url = urlsplit(value)
        valid = (url.scheme == 'https' and url.hostname and url.username is None
                 and url.password is None and not url.fragment and url.port in (None, 443))
        if valid:
            host = url.hostname.encode('idna').decode('ascii')
            if ':' in host:
                ipaddress.IPv6Address(host)
            else:
                valid = len(host) <= 253 and all(re.fullmatch(r'[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?', label)
                                               for label in host.split('.'))
    except (ValueError, UnicodeError) as error:
        raise CatalogError('Invalid HTTPS download link') from error
    if not valid:
        raise CatalogError('Download links must use HTTPS without credentials')
    return value


def _text(value, label, limit=160):
    if (not isinstance(value, str) or not 1 <= len(value) <= limit
            or not value.strip() or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise CatalogError(f'Invalid {label}')
    return value


@dataclass(frozen=True)
class Release:
    identifier: str
    name: str
    version: str
    minimum: str
    maximum: str | None
    download_url: str
    sha256: str

    def compatible(self, blender_version) -> bool:
        current = version_key(blender_version)
        return current >= version_key(self.minimum) and (
            self.maximum is None or current <= version_key(self.maximum))

    @property
    def compatibility_label(self):
        return f'Blender {self.minimum}–{self.maximum}' if self.maximum else f'Blender {self.minimum} or newer'


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise CatalogError('Duplicate JSON field')
        result[key] = value
    return result


def _invalid_constant(_value):
    raise CatalogError('Invalid JSON number')


def parse_catalog(payload: bytes) -> tuple[Release, ...]:
    """Read only schema 1 with root status published; unknown metadata is ignored."""
    if not isinstance(payload, bytes) or len(payload) > MAX_CATALOG_BYTES:
        raise CatalogError('Catalog exceeds the supported size')
    try:
        data = json.loads(payload.decode('utf-8-sig'), object_pairs_hook=_unique_object,
                          parse_constant=_invalid_constant)
    except (UnicodeError, ValueError, RecursionError) as error:
        raise CatalogError(f'Invalid catalog JSON: {error}') from error
    if not isinstance(data, dict) or type(data.get('schema_version')) is not int or data['schema_version'] != 1:
        raise CatalogError('Unsupported catalog schema (expected schema_version 1)')
    if data.get('status') != 'published':
        raise CatalogError('Catalog is not published')
    addons = data.get('addons')
    if not isinstance(addons, list) or len(addons) > MAX_ADDONS:
        raise CatalogError('Invalid catalog add-on list')
    result, identifiers = [], set()
    for addon in addons:
        if not isinstance(addon, dict):
            raise CatalogError('Invalid catalog add-on entry')
        identifier = _text(addon.get('id'), 'package identifier', 64)
        if not _IDENTIFIER.fullmatch(identifier) or identifier in identifiers:
            raise CatalogError('Invalid or duplicate package identifier')
        identifiers.add(identifier)
        name = _text(addon.get('name'), 'package name')
        version = _text(addon.get('stable_version'), 'stable version', 32)
        version_key(version)  # Prerelease/code strings are not stable numeric releases.
        bounds, package = addon.get('blender_compatibility'), addon.get('package')
        if not isinstance(bounds, dict) or not isinstance(package, dict):
            raise CatalogError('Missing compatibility or package metadata')
        minimum, maximum = bounds.get('minimum'), bounds.get('maximum')
        if not isinstance(minimum, str) or (maximum is not None and not isinstance(maximum, str)):
            raise CatalogError('Invalid Blender compatibility bounds')
        version_key(minimum)
        if maximum is not None and version_key(maximum) < version_key(minimum):
            raise CatalogError('Inverted Blender compatibility bounds')
        filename = _text(package.get('filename'), 'package filename', 255)
        if '/' in filename or '\\' in filename or not filename.lower().endswith('.zip'):
            raise CatalogError('Invalid package ZIP filename')
        checksum = package.get('sha256')
        if not isinstance(checksum, str) or not re.fullmatch(r'[a-fA-F0-9]{64}', checksum):
            raise CatalogError('Invalid package SHA256')
        result.append(Release(identifier, name, version, minimum, maximum,
                              https_url(package.get('download_url')), checksum.lower()))
    return tuple(result)


@dataclass(frozen=True)
class Installation:
    identifier: str
    module: str
    version: str | None
    enabled: bool
    kind: str = 'Add-on'


@dataclass(frozen=True)
class UpdateRow:
    release: Release
    installed: tuple[Installation, ...]
    compatible: bool

    @property
    def compared_installations(self) -> tuple[Installation, ...]:
        """Prefer active copies; inactive duplicates must not cause false updates.

        When nothing is enabled, installed-but-disabled packages still qualify
        for version checks. Keep every detected copy in ``installed`` for review.
        """
        enabled = tuple(item for item in self.installed if item.enabled)
        return enabled or self.installed

    @property
    def newer(self):
        # Unknown local metadata is not evidence that a package needs an update.
        return any(item.version is not None and version_key(item.version) < version_key(self.release.version)
                   for item in self.compared_installations)

    @property
    def status(self):
        if not self.compatible:
            return 'Incompatible with this Blender version'
        if not self.installed:
            return 'Not installed — available for manual installation'
        if self.newer:
            return 'Newer stable version available'
        if any(item.version is None for item in self.compared_installations):
            return 'Installed version unavailable; compare manually'
        if any(version_key(item.version) > version_key(self.release.version) for item in self.compared_installations):
            return 'Installed version is newer than the stable catalog'
        return 'Up to date'


def assess(releases, installations, blender_version) -> tuple[UpdateRow, ...]:
    return tuple(UpdateRow(release, tuple(item for item in installations if item.identifier == release.identifier),
                           release.compatible(blender_version)) for release in releases)


def notification_candidates(rows, history) -> tuple[UpdateRow, ...]:
    """Only installed, newer, compatible releases not already announced."""
    result = []
    for row in rows:
        previous = version_text(history.get(row.release.identifier))
        if (row.installed and row.newer and row.compatible
                and (previous is None or version_key(row.release.version) > version_key(previous))):
            result.append(row)
    return tuple(result)
