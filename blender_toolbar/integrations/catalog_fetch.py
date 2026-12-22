"""Standalone, standard-library-only catalog reader. Never import Blender here."""

import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPRedirectHandler, Request

CATALOG_URL = 'https://raw.githubusercontent.com/kielpease/BlenderStudioSetup/main/manifest.json'
MAX_BYTES = 512 * 1024
SOCKET_TIMEOUT = 4.0


class HTTPSRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        if not newurl.startswith('https://'):
            raise ValueError('Catalog redirected to a non-HTTPS URL')
        return super().redirect_request(request, fp, code, msg, headers, newurl)


def fetch(opener=None) -> dict:
    """A socket deadline plus the parent's wall-clock deadline bound the request."""
    try:
        opener = opener or build_opener(HTTPSRedirect()).open
        request = Request(CATALOG_URL, headers={'Accept': 'application/json', 'User-Agent': 'BlenderToolbar-UpdateCheck/1'})
        with opener(request, timeout=SOCKET_TIMEOUT) as response:
            if not response.geturl().startswith('https://'):
                raise ValueError('Catalog response is not HTTPS')
            data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError('Catalog exceeds the supported size')
        return {'payload': data.decode('utf-8-sig'), 'error': ''}
    except HTTPError as error:
        return {'payload': '', 'error': f'Catalog server returned HTTP {error.code}.'}
    except (OSError, URLError, ValueError, UnicodeError) as error:
        reason = str(getattr(error, 'reason', error)).replace('\n', ' ').replace('\r', ' ')[:160]
        return {'payload': '', 'error': f'Could not reach the stable catalog: {reason}'}


if __name__ == '__main__':
    # The parent supplies this private temporary filename, never the catalog.
    Path(sys.argv[1]).write_text(json.dumps(fetch()), encoding='utf-8')
