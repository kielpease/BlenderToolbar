"""Bounded helper process for networking, polled without blocking Blender's UI."""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

DEADLINE_SECONDS = 12.0
MAX_RESULT_BYTES = 4 * 512 * 1024


class CatalogClient:
    def __init__(self, executable, *, clock=monotonic, popen=subprocess.Popen):
        self._clock, self._popen = clock, popen
        self._directory = None
        self._process = None
        self._started = 0.0
        self._executable = executable

    def start(self):
        try:
            self._directory = TemporaryDirectory(prefix='blender-toolbar-updates-')
            self._result = Path(self._directory.name) / 'result.json'
            options = {}
            if hasattr(subprocess, 'CREATE_NO_WINDOW'):
                options['creationflags'] = subprocess.CREATE_NO_WINDOW
            self._process = self._popen(
                [str(self._executable), '-I', str(Path(__file__).with_name('catalog_fetch.py')), str(self._result)],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                shell=False, **options)
            self._started = self._clock()
        except OSError:
            self.close()
            raise

    def poll(self):
        """Return None while running, otherwise (catalog bytes, error text)."""
        if self._process is None:
            return b'', 'The catalog helper did not start.'
        if self._process.poll() is None:
            if self._clock() - self._started < DEADLINE_SECONDS:
                return None
            self.close()
            return b'', 'The catalog check timed out. Offline toolbar use is unaffected.'
        try:
            if self._process.returncode:
                return b'', 'The catalog helper exited unexpectedly. Try again later.'
            with self._result.open('rb') as stream:
                raw = stream.read(MAX_RESULT_BYTES + 1)
            if len(raw) > MAX_RESULT_BYTES:
                raise ValueError('Oversized helper response')
            result = json.loads(raw.decode('utf-8'))
            if (not isinstance(result, dict) or not isinstance(result.get('error'), str)
                    or not isinstance(result.get('payload'), str)):
                raise ValueError('Invalid helper response')
            return result['payload'].encode('utf-8'), result['error'][:240]
        except (OSError, UnicodeError, ValueError, RecursionError):
            return b'', 'The catalog helper returned an unreadable response.'
        finally:
            self.close()

    def close(self):
        try:
            if self._process is not None and self._process.poll() is None:
                self._process.kill()
                # Never wait/join on Blender's UI thread, including on timeout.
                self._process.poll()
        except OSError:
            pass  # A process exiting concurrently must not break timer cleanup.
        self._process = None
        if self._directory is not None:
            try:
                self._directory.cleanup()
            except OSError:
                pass  # OS temporary-directory cleanup may finish after a killed helper.
            self._directory = None
