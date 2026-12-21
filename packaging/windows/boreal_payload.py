"""Stage the release files of a non-component x64 Boreal build for signing."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat

# Match the non-component release manifest. ANGLE is linked statically.
BROWSER_EXE = 'Borealchromium.exe'
SIGNABLE = (
    BROWSER_EXE, 'chrome_proxy.exe', 'chrome_pwa_launcher.exe',
    'notification_helper.exe', 'chrome.dll', 'chrome_elf.dll',
    'chrome_renderer.dll', 'chrome_wer.dll', 'eventlog_provider.dll',
    'vk_swiftshader.dll', 'vulkan-1.dll',
    'dxcompiler.dll',
)
VENDOR = 'd3dcompiler_47.dll'
RESOURCES = (
    'chrome_100_percent.pak', 'chrome_200_percent.pak', 'resources.pak',
    'icudtl.dat', 'vk_swiftshader_icd.json', 'v8_context_snapshot.bin',
    'MEIPreload/manifest.json', 'MEIPreload/preloaded_data.pb',
    'IwaKeyDistribution/manifest.json', 'IwaKeyDistribution/iwa-key-distribution.pb',
)


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def local_file(path):
    for entry in (path, *path.parents):
        if entry.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f'Redirected path: {entry}')
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f'Missing or empty file: {path}')
    return path


def inventory(build):
    versions = [item.name for item in build.glob('*.manifest')
                if re.fullmatch(r'\d+\.\d+\.\d+\.\d+\.manifest', item.name)]
    if len(versions) != 1:
        raise ValueError('Expected one assembly manifest')
    names = {name: name for name in (*SIGNABLE, VENDOR, *RESOURCES, *versions)}
    for logo in ('Logo.png', 'SmallLogo.png'):
        names[f'VisualElements/{logo}'] = logo
    # Use GN's inventory, including gender variants, instead of packaging
    # unrelated resources left over from earlier builds.
    deps = local_file(build / 'gen/chrome_component.runtime_deps')
    for name in deps.read_text(encoding='utf-8').splitlines():
        if not name.startswith('locales/') or not name.endswith('.pak'):
            continue
        if not re.fullmatch(r'locales/[A-Za-z0-9-]+(?:_MASCULINE|_FEMININE|_NEUTER)?\.pak', name):
            raise ValueError(f'Unexpected locale: {name}')
        names[name] = name
    if not {'locales/en-US.pak', 'locales/fr.pak'} <= names.keys():
        raise ValueError('Incomplete language resources')
    return {key: local_file(build / value) for key, value in names.items()}


def stage(build, delivery):
    sources = inventory(build)
    payload = delivery / 'payload'
    delivery.mkdir(exist_ok=True)
    if (delivery / 'unsigned.json').exists():
        raise FileExistsError('Preserve the existing delivery')
    payload.mkdir()
    manifest = {}
    for name, source in sources.items():
        dst = payload / name
        dst.parent.mkdir(exist_ok=True)
        checksum = digest(source)
        with source.open('rb') as stream, dst.open('xb') as target:
            shutil.copyfileobj(stream, target)
        if digest(local_file(dst)) != checksum:
            raise ValueError(f'Copy mismatch: {name}')
        manifest[name] = checksum
    with (delivery / 'unsigned.json').open('x', encoding='ascii') as output:
        json.dump(manifest, output, indent=2, sort_keys=True)
    print(f'Staged {len(manifest)} files, including {len(SIGNABLE)} signing inputs.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('delivery', type=Path)
    args = parser.parse_args()
    stage(args.build.absolute(), args.delivery.absolute())
