"""Run one Blender check with a disposable profile, bounded runtime, and logs."""

import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('script', type=Path)
    parser.add_argument('--blender', type=Path, required=True)
    parser.add_argument('--timeout', type=int, default=180)
    parser.add_argument('--background', action='store_true')
    args, extra = parser.parse_known_args()
    root = Path(__file__).resolve().parents[1]
    output = root / 'dist'
    output.mkdir(exist_ok=True)
    script = args.script.resolve()
    environment = os.environ.copy()
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    with tempfile.TemporaryDirectory(prefix='blender-check-', dir=output) as profile:
        for key, folder in (('BLENDER_USER_CONFIG', 'config'),
                            ('BLENDER_USER_SCRIPTS', 'scripts'),
                            ('BLENDER_USER_DATAFILES', 'datafiles')):
            directory = Path(profile) / folder
            directory.mkdir()
            environment[key] = str(directory)
        # Keep recovery files and updater helper output out of the user's shared
        # system temp directory as well as isolating Blender's saved profile.
        temporary = Path(profile) / 'temp'
        temporary.mkdir()
        for key in ('TMP', 'TEMP', 'TMPDIR'):
            environment[key] = str(temporary)
        command = [str(args.blender), '--factory-startup',
                   '--enable-event-simulate', '--python-exit-code', '1']
        if args.background:
            command.append('--background')
        command += ['--python-expr',
                    'import bpy; bpy.context.preferences.use_preferences_save = False; '
                    'bpy.context.preferences.view.show_splash = False',
                    '--python', str(script)]
        if extra:
            command += ['--'] + extra
        options = {}
        if os.name == 'nt':
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow = 0
            options['startupinfo'] = startup
        prefix = '' if script.parent.parent == root else script.parent.parent.name + '-'
        log = output / (prefix + script.stem + '.log')
        with log.open('w', encoding='utf-8') as stream:
            result = subprocess.run(command, cwd=output, env=environment, stdout=stream,
                                    stderr=subprocess.STDOUT, timeout=args.timeout, **options)
        contents = log.read_text(encoding='utf-8', errors='replace')
        print(contents)
        return result.returncode or int('Traceback (most recent call last)' in contents)


if __name__ == '__main__':
    raise SystemExit(main())
