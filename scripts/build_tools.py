"""Package active traditional companions from their primary source checkouts."""
import argparse
import ast
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from dev_paths import ROOT, TOOLS as PRIMARY_TOOLS, checkout, package_version

TOOLS = {key: PRIMARY_TOOLS[key] for key in ('material_browser', 'object_renamer')}


def build(tool, output_directory, development_root=None):
    if tool not in TOOLS:
        raise ValueError('Only active traditional companions are packaged here; use RenderView PRO scripts/build.ps1 for rendering')
    _, package = TOOLS[tool]
    source = checkout(tool, development_root) / package
    version = package_version(tool, development_root)
    payloads = []
    for path in sorted(source.rglob('*')):
        if path.suffix not in {'.py', '.md', '.svg'}:
            continue
        text = path.read_text(encoding='utf-8-sig')
        if path.suffix == '.py':
            ast.parse(text, filename=str(path))
        payloads.append((path.relative_to(source.parent).as_posix(), text.encode('utf-8')))
    buffer = BytesIO()
    with ZipFile(buffer, 'w', compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name, payload in payloads:
            entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, payload, compress_type=ZIP_DEFLATED, compresslevel=9)
    output_directory = Path(output_directory)
    target = output_directory / f'{package}-{version}.zip'
    data = buffer.getvalue()
    if target.exists():
        if target.read_bytes() != data:
            raise ValueError(f'Existing development ZIP differs: {target}; choose another output directory')
        return target
    output_directory.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as stream:
        stream.write(data)
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', choices=(*TOOLS, 'all'), default='all')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'dist' / 'tools')
    parser.add_argument('--development-root', type=Path)
    args = parser.parse_args()
    for name in TOOLS if args.tool == 'all' else (args.tool,):
        print(build(name, args.output_dir, args.development_root))
