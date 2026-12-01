"""Set Blender's supported startup splash override for the Windows user."""

import os
from pathlib import Path

_OVERRIDE = 'BLENDER_CUSTOM_SPLASH'
_PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'


def set_image(path: Path | None):
    """Update the per-user setting and the current Blender process."""
    if os.name != 'nt':
        raise OSError('Startup splash customization is available on Windows')
    import ctypes
    import winreg

    if path is not None:
        path = path.resolve()
        with path.open('rb') as image:
            if path.suffix.lower() != '.png' or image.read(8) != _PNG_SIGNATURE:
                raise OSError('Choose a valid PNG image for the startup splash')
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, 'Environment', access=winreg.KEY_SET_VALUE) as key:
        if path is None:
            try:
                winreg.DeleteValue(key, _OVERRIDE)
            except FileNotFoundError:
                pass
            os.environ.pop(_OVERRIDE, None)
        else:
            winreg.SetValueEx(key, _OVERRIDE, 0, winreg.REG_SZ, str(path))
            os.environ[_OVERRIDE] = str(path)

    # Notify Explorer so new launches receive the updated user environment.
    ctypes.windll.user32.SendMessageTimeoutW(
        0xFFFF, 0x001A, 0, ctypes.c_wchar_p('Environment'), 0x0002, 1000, None)
