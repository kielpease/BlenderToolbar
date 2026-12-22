"""Offline regression tests for the published catalog boundary and update lifecycle."""

from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from blender_toolbar.core.update_catalog import (
    CatalogError, Installation, MAX_CATALOG_BYTES, assess, https_url,
    notification_candidates, parse_catalog, version_key,
)
from blender_toolbar.integrations import catalog_fetch
from blender_toolbar.integrations.update_client import CatalogClient, DEADLINE_SECONDS
from blender_toolbar.integrations.update_inventory import discover
from blender_toolbar.integrations.update_service import UpdateService
from blender_toolbar.storage import update_notifications

FIXTURE = Path(__file__).parent / 'fixtures/studio_catalog_v1.json'
PAYLOAD = FIXTURE.read_bytes()


def document():
    return json.loads(PAYLOAD.decode('utf-8-sig'))


def encode(value):
    return json.dumps(value).encode('utf-8')


class CatalogTests(unittest.TestCase):
    def test_numeric_versions_and_zero_padding(self):
        self.assertGreater(version_key('1.10'), version_key('1.9.99'))
        self.assertEqual(version_key('1.2'), version_key((1, 2, 0)))
        for invalid in ('1.0-beta', 'v1.0', '1..2', '', '1.2.3.4.5', True, [True], [-1], [1000000]):
            with self.subTest(invalid=invalid), self.assertRaises(CatalogError):
                version_key(invalid)

    def test_live_schema_fixture_and_bom(self):
        releases = parse_catalog(PAYLOAD)
        self.assertEqual(len(releases), 6)
        self.assertEqual(releases[0].identifier, 'blender_toolbar')
        self.assertEqual(releases[0].version, '1.0.11')
        self.assertEqual(releases, parse_catalog(encode(document())))

    def test_rejects_unsupported_or_unpublished_documents(self):
        for field, value in (('schema_version', 2), ('schema_version', True),
                             ('schema_version', '1'), ('status', 'draft'), ('addons', {})):
            data = document()
            data[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(CatalogError):
                parse_catalog(encode(data))
        for payload in (b'[]', b'{"schema_version":1,"schema_version":1}',
                        b'{"x":NaN}', b'\xff', b'[' * 2000, b' ' * (MAX_CATALOG_BYTES + 1)):
            with self.subTest(payload=payload[:50]), self.assertRaises(CatalogError):
                parse_catalog(payload)

    def test_rejects_invalid_consumed_fields(self):
        mutations = (
            lambda a: a.update(id='../execute'), lambda a: a.update(name='bad\nname'),
            lambda a: a.update(stable_version='1.1rc1'), lambda a: a.update(package=None),
            lambda a: a['package'].update(download_url='http://example.com/a.zip'),
            lambda a: a['package'].update(sha256='bad'),
            lambda a: a['package'].update(filename='../a.zip'),
            lambda a: a['blender_compatibility'].update(minimum=None),
            lambda a: a['blender_compatibility'].update(maximum='4.0'),
        )
        for mutate in mutations:
            data = document()
            mutate(data['addons'][0])
            with self.subTest(mutate=mutate), self.assertRaises(CatalogError):
                parse_catalog(encode(data))
        data = document()
        data['addons'].append(deepcopy(data['addons'][0]))
        with self.assertRaises(CatalogError):
            parse_catalog(encode(data))

    def test_https_links(self):
        for invalid in ('file:///a', 'javascript:alert(1)', 'https://u:p@example.com/a',
                        'https://example.com:80/a', 'https://example.com/a#fragment',
                        'https://example.com/a\n', 'https://example.com\\evil/a',
                        'https://bad_host/a', 'https:///a', 'https://example.com/<a>'):
            with self.subTest(invalid=invalid), self.assertRaises(CatalogError):
                https_url(invalid)
        self.assertEqual(https_url('https://example.com/a.zip?download=1'),
                         'https://example.com/a.zip?download=1')

    def test_compatibility_boundaries_are_inclusive(self):
        release = replace(parse_catalog(PAYLOAD)[0], minimum='5.2.4', maximum='5.3.0')
        for version, compatible in (('5.2.3', False), ('5.2.4', True),
                                    ('5.3', True), ('5.3.1', False)):
            self.assertEqual(release.compatible(version), compatible)
        self.assertTrue(replace(release, maximum=None).compatible('10.0'))

    def test_notifications_ignore_missing_unknown_incompatible_and_checksum(self):
        release = parse_catalog(PAYLOAD)[0]
        for installed, blender, expected in (
            ((), '5.2.4', False),
            ((Installation(release.identifier, 'x', None, False),), '5.2.4', False),
            ((Installation(release.identifier, 'x', '1.0.10', False),), '5.2.4', True),
            ((Installation(release.identifier, 'x', '1.0.10', True),), '5.1', False),
            ((Installation(release.identifier, 'x', '1.0.11', True),), '5.2.4', False),
            ((Installation(release.identifier, 'x', '1.0.12', True),), '5.2.4', False),
        ):
            rows = assess((replace(release, sha256='a' * 64),), installed, blender)
            self.assertEqual(bool(notification_candidates(rows, {})), expected)
        rows = assess((release,), (Installation(release.identifier, 'x', '1.0.9', True),), '5.2.4')
        self.assertFalse(notification_candidates(rows, {release.identifier: '1.0.11'}))
        self.assertFalse(notification_candidates(rows, {release.identifier: '1.0.12'}))
        self.assertTrue(notification_candidates(rows, {release.identifier: '1.0.10'}))


    def test_current_enabled_spline_ignores_disabled_old_duplicate(self):
        release = next(item for item in parse_catalog(PAYLOAD) if item.identifier == 'spline_maker')
        current = Installation('spline_maker', 'bl_ext.blender_org.spline_maker', '1.2.4', True, 'Extension')
        old = Installation('spline_maker', 'bl_ext.user_default.spline_maker', '0.15.2', False, 'Extension')
        for copies in ((current, old), (old, current)):
            row = assess((release,), copies, '5.2.5')[0]
            self.assertEqual(row.installed, copies)
            self.assertEqual(row.compared_installations, (current,))
            self.assertFalse(row.newer)
            self.assertEqual(row.status, 'Up to date')
            self.assertFalse(notification_candidates((row,), {}))

    def test_disabled_copies_are_compared_when_no_copy_is_enabled(self):
        release = parse_catalog(PAYLOAD)[0]
        old = Installation(release.identifier, 'old', '1.0.9', False)
        current = Installation(release.identifier, 'current', release.version, False)
        row = assess((release,), (old, current), '5.2.5')[0]
        self.assertTrue(row.newer)
        self.assertTrue(notification_candidates((row,), {}))

    def test_enabled_unknown_newer_and_older_copies_take_precedence(self):
        release = parse_catalog(PAYLOAD)[0]
        disabled = Installation(release.identifier, 'disabled', '1.0.1', False)
        for version, newer, status in (
            (None, False, 'Installed version unavailable; compare manually'),
            ('2.0', False, 'Installed version is newer than the stable catalog'),
            ('1.0.10', True, 'Newer stable version available'),
        ):
            enabled = Installation(release.identifier, 'enabled', version, True)
            row = assess((release,), (disabled, enabled), '5.2.5')[0]
            self.assertEqual(row.newer, newer)
            self.assertEqual(row.status, status)
        # If multiple copies really are enabled, an older active copy still counts.
        active_old = Installation(release.identifier, 'active_old', '1.0.10', True)
        active_current = Installation(release.identifier, 'active_current', release.version, True)
        row = assess((release,), (active_current, active_old), '5.2.5')[0]
        self.assertTrue(notification_candidates((row,), {}))


class InventoryTests(unittest.TestCase):
    def test_metadata_only_traditional_extensions_and_disabled_repositories(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            traditional = root / 'addons'
            package = traditional / 'sample'
            package.mkdir(parents=True)
            source = package / '__init__.py'
            source.write_text("bl_info = {'version': (1, 9, 0)}\nraise RuntimeError('NEVER IMPORT')\n")
            extension = root / 'extensions/sample'
            extension.mkdir(parents=True)
            (extension / 'blender_manifest.toml').write_text(
                'id = "sample"\ntype = "add-on"\nversion = "1.10.0"\n')
            (extension / '__init__.py').write_text("raise RuntimeError('NEVER IMPORT')\n")
            loaded = ModuleType('sample')
            loaded.__file__ = str(source)
            rows = discover(('sample', 'missing'), (traditional,),
                            ((extension.parent, 'custom_repo', False),), {'sample': loaded}, {'sample'})
            self.assertEqual(len(rows), 2)
            by_module = {row.module: row for row in rows}
            self.assertEqual(by_module['sample'].version, '1.9.0')
            self.assertTrue(by_module['sample'].enabled)
            ext = by_module['bl_ext.custom_repo.sample']
            self.assertEqual(ext.version, '1.10.0')
            self.assertFalse(ext.enabled)
            self.assertIn('repository disabled', ext.kind)
            self.assertFalse(discover(('missing',), (traditional,), (), {}, set()))
            source.write_text('bl_info = calculate_info()')
            row = discover(('sample',), (traditional,), (), {}, set())[0]
            self.assertIsNone(row.version)
            self.assertFalse(row.enabled)

    def test_loaded_development_extension_and_duplicate_local_copies(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            modules = {}
            for folder in ('first', 'second'):
                path = root / folder / 'sample'
                path.mkdir(parents=True)
                (path / '__init__.py').write_text("bl_info = {'version': (2, 0)}")
            loaded = ModuleType('bl_ext.repo.sample')
            loaded.__file__ = str(root / 'first/sample/__init__.py')
            modules[loaded.__name__] = loaded
            modules['sample'] = object()  # Blender may keep non-module sentinels.
            rows = discover(('sample',), (root / 'second',), (), modules, {loaded.__name__})
            self.assertEqual(len(rows), 2)
            self.assertEqual(sum(row.enabled for row in rows), 1)


class FakeClient:
    def __init__(self, response=(PAYLOAD, ''), error=None):
        self.response, self.error, self.closed = response, error, False

    def start(self):
        if self.error:
            raise self.error

    def poll(self):
        return self.response

    def close(self):
        self.closed = True


class ServiceTests(unittest.TestCase):
    def make_service(self, client=None, history=None, save=None):
        self.client = client or FakeClient()
        self.inventory_calls = []

        def inventory(ids):
            self.inventory_calls.append(ids)
            return (Installation('blender_toolbar', 'blender_toolbar', '1.0.10', False),)

        return UpdateService(lambda: self.client, inventory, (5, 2, 4),
                             lambda: dict(history or {}), save or (lambda history: None))

    def test_startup_acknowledgement_and_restart_deduplication(self):
        saved = {}
        service = self.make_service(save=lambda history: saved.update(history))
        service.check()
        service.poll()
        self.assertEqual(len(service.pending_notice), 1)
        self.assertFalse(saved)
        self.assertEqual(len(service.rows), 6)
        service.acknowledge_notice()
        self.assertEqual(saved, {'blender_toolbar': '1.0.11'})
        restarted = self.make_service(history=saved)
        restarted.check()
        restarted.poll()
        self.assertFalse(restarted.pending_notice)

    def test_manual_and_coalesced_manual_checks_never_announce(self):
        for initially_manual in (False, True):
            service = self.make_service()
            service.check(manual=initially_manual)
            service.check(manual=True)
            service.poll()
            self.assertFalse(service.pending_notice)
            self.assertEqual(len(self.inventory_calls), 1)

    def test_offline_invalid_catalog_and_start_failure_leave_inventory_alone(self):
        for client in (FakeClient((b'', 'Offline')), FakeClient((b'{}', '')),
                       FakeClient(error=OSError('No Python'))):
            service = self.make_service(client)
            service.check()
            service.poll()
            self.assertFalse(service.busy)
            self.assertFalse(service.pending_notice)
            self.assertFalse(self.inventory_calls)
            self.assertTrue(service.message)
            self.assertTrue(client.closed)

    def test_previous_results_survive_failed_manual_check_and_cancel(self):
        service = self.make_service()
        service.check(manual=True)
        service.poll()
        rows = service.rows
        self.client.response = (b'', 'Offline')
        service.check(manual=True)
        service.poll()
        self.assertEqual(service.rows, rows)
        self.assertIn('Previous results', service.message)
        self.client.response = None
        service.check()
        service.poll()
        self.assertTrue(service.busy)
        service.close()
        self.assertFalse(service.busy)

    def test_notification_history_write_failure_does_not_break_toolbar(self):
        def fail(history):
            raise OSError('read-only')
        service = self.make_service(save=fail)
        service.check()
        service.poll()
        service.acknowledge_notice()
        self.assertFalse(service.pending_notice)
        self.assertTrue(service.history_warning)


class FetchTests(unittest.TestCase):
    def test_bounded_fetch_and_errors_without_network(self):
        class Response:
            def __init__(self, data=PAYLOAD, url='https://example.com/catalog'):
                self.data, self.url = data, url
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def geturl(self):
                return self.url
            def read(self, size):
                self_test.assertEqual(size, catalog_fetch.MAX_BYTES + 1)
                return self.data[:size]

        self_test = self
        def opener(request, timeout):
            self.assertEqual(timeout, 4.0)
            self.assertEqual(request.full_url, catalog_fetch.CATALOG_URL)
            return Response()
        self.assertFalse(catalog_fetch.fetch(opener)['error'])
        for response in (Response(b'x' * (catalog_fetch.MAX_BYTES + 1)),
                         Response(b'\xff'), Response(url='http://example.com/catalog')):
            self.assertTrue(catalog_fetch.fetch(lambda *a, **kw: response)['error'])
        for error in (URLError('offline'), TimeoutError('timeout'),
                      HTTPError('https://example.com', 503, 'Unavailable', {}, None)):
            def fail(*args, **kwargs):
                raise error
            result = catalog_fetch.fetch(fail)
            self.assertFalse(result['payload'])
            self.assertTrue(result['error'])

    def test_https_redirect_downgrade_is_rejected(self):
        with self.assertRaises(ValueError):
            catalog_fetch.HTTPSRedirect().redirect_request(None, None, 302, '', {}, 'http://example.com')


class ProcessTests(unittest.TestCase):
    def test_poll_deadline_kills_without_waiting(self):
        class Process:
            returncode = None
            killed = False
            def poll(self):
                return self.returncode
            def kill(self):
                self.killed = True
                self.returncode = -1
        process, now = Process(), [0.0]
        client = CatalogClient('bundled-python', clock=lambda: now[0], popen=lambda *a, **kw: process)
        client.start()
        self.assertIsNone(client.poll())
        now[0] = DEADLINE_SECONDS + 1
        payload, error = client.poll()
        self.assertFalse(payload)
        self.assertIn('timed out', error)
        self.assertTrue(process.killed)
        client.close()

    def test_helper_result_validation_and_cleanup(self):
        class Process:
            returncode = 0
            def poll(self):
                return 0
        for result, good in (({'payload': PAYLOAD.decode('utf-8-sig'), 'error': ''}, True),
                             ({'payload': [], 'error': ''}, False)):
            client = CatalogClient('bundled-python', popen=lambda *a, **kw: Process())
            client.start()
            path = client._result
            path.write_text(json.dumps(result), encoding='utf-8')
            payload, error = client.poll()
            self.assertEqual(bool(payload), good)
            self.assertEqual(bool(error), not good)
            self.assertFalse(path.exists())


class NotificationStorageTests(unittest.TestCase):
    def test_roundtrip_and_corrupt_history(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'nested/history.json'
            self.assertEqual(update_notifications.load(path), {})
            update_notifications.save(path, {'sample': '1.10'})
            self.assertEqual(update_notifications.load(path), {'sample': '1.10'})
            before = path.read_bytes()
            with patch('pathlib.Path.replace', side_effect=OSError('read-only')):
                with self.assertRaises(OSError):
                    update_notifications.save(path, {'sample': '2.0'})
            self.assertEqual(path.read_bytes(), before)
            for content in ('bad JSON', 'x' * 17000, '{"schema_version":2,"notified":{}}'):
                path.write_text(content)
                self.assertEqual(update_notifications.load(path), {})


if __name__ == '__main__':
    unittest.main()
