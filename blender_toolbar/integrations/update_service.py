"""Main-thread controller; injected network client never touches Blender."""

from ..core.update_catalog import CatalogError, assess, notification_candidates, parse_catalog


class UpdateService:
    def __init__(self, client_factory, inventory, blender_version, load_history, save_history):
        self._factory, self._inventory = client_factory, inventory
        self._blender_version = blender_version
        self._load_history, self._save_history = load_history, save_history
        self._history = None
        self._client = None
        self.manual = False
        self.rows = ()
        self.pending_notice = ()
        self.message = 'Stable catalog has not been checked.'
        self.history_warning = ''

    @property
    def busy(self):
        return self._client is not None

    def check(self, *, manual=False):
        if self.busy:
            self.manual = self.manual or manual
            return
        self.manual = manual
        self.pending_notice = ()
        try:
            self._client = self._factory()
            self._client.start()
            self.message = 'Checking the published stable catalog…'
        except (OSError, ValueError) as error:
            self.close()
            self.message = f'Unable to start the update check: {error}'[:240]

    def poll(self):
        if not self.busy:
            return
        try:
            response = self._client.poll()
            if response is None:
                return
            self._client.close()
            self._client = None
            payload, error = response
            if error:
                self.message = error + (' Previous results are shown below.' if self.rows else '')
                return
            releases = parse_catalog(payload)
            installed = self._inventory(tuple(release.identifier for release in releases))
            self.rows = assess(releases, installed, self._blender_version)
            count = sum(row.newer and row.compatible for row in self.rows)
            missing = sum(not row.installed for row in self.rows)
            self.message = f'Check complete: {count} compatible update(s); {missing} package(s) not installed.'
            if self._history is None:
                self._history = self._load_history()
            if not self.manual:
                self.pending_notice = notification_candidates(self.rows, self._history)
        except (CatalogError, OSError, ValueError) as error:
            self.close()
            self.message = f'Update check failed: {error}'[:240]

    def acknowledge_notice(self):
        """Call only after the startup UI was actually displayed."""
        if self._history is None:
            self._history = self._load_history()
        for row in self.pending_notice:
            self._history[row.release.identifier] = row.release.version
        self.pending_notice = ()
        try:
            self._save_history(self._history)
        except OSError:
            self.history_warning = 'Reminder state could not be saved; it may repeat after restarting Blender.'

    def close(self):
        if self._client is not None:
            self._client.close()
            self._client = None
        self.pending_notice = ()
