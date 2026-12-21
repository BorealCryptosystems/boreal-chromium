"""Create the x64 MSI only from the approved, signed Boreal release payload."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile
import uuid

from boreal_payload import BROWSER_EXE, SIGNABLE, VENDOR, digest, local_file
from installer_ui import FOLDER_MESSAGE, VALID_FOLDER, write_ui
import msi_database as api

UPGRADE = uuid.UUID('9b0564db-6b58-4bc2-9de9-f95b6b5025bc')
COMPANY = '12108534 Canada inc.'
PRODUCT = 'Boreal'
VERSION = '0.1.3'
FILENAME = f'Boreal-{VERSION}-x64.msi'
DIRECTORIES = [
    ('TARGETDIR', None, 'SourceDir'),
    ('ProgramFiles64Folder', 'TARGETDIR', '.'),
    ('ProgramMenuFolder', 'TARGETDIR', '.'),
    ('BOREALDIR', 'ProgramFiles64Folder', 'Boreal'),
    ('Application', 'BOREALDIR', 'APPLIC~1|Application'),
    ('locales', 'Application', 'locales'),
    ('MEIPreload', 'Application', 'MEIPRE~1|MEIPreload'),
    ('IwaKeyDistribution', 'Application', 'IWAKEY~1|IwaKeyDistribution'),
    ('VisualElements', 'Application', 'VISUAL~1|VisualElements'),
]
SEQUENCE = [
    ('AppSearch', 50), ('LaunchConditions', 100), ('ValidateProductID', 700),
    ('CostInitialize', 800), ('FileCost', 900), ('CostFinalize', 1000),
    ('InstallValidate', 1400), ('InstallInitialize', 1500),
    ('ProcessComponents', 1600), ('UnpublishFeatures', 1800),
    ('RemoveRegistryValues', 2600), ('RemoveShortcuts', 3200),
    ('RemoveFiles', 3500), ('InstallFiles', 4000), ('CreateShortcuts', 4500),
    ('WriteRegistryValues', 5000), ('RegisterUser', 6000),
    ('RegisterProduct', 6100), ('PublishFeatures', 6300),
    ('PublishProduct', 6400), ('InstallFinalize', 6600),
]

# Administrative images use a separate action sequence. Preserve the OS
# checks, then copy the package and its files without registering a product
# or creating shortcuts on the machine preparing the image.
ADMIN_SEQUENCE = [
    ('AppSearch', 50),
    ('LaunchConditions', 100),
    ('CostInitialize', 800),
    ('FileCost', 900),
    ('CostFinalize', 1000),
    ('InstallValidate', 1400),
    ('InstallInitialize', 1500),
    ('InstallAdminPackage', 3900),
    ('InstallFiles', 4000),
    ('InstallFinalize', 6600),
]


def guid(key):
    return '{' + str(uuid.uuid5(UPGRADE, key)).upper() + '}'


def file_name(name, number):
    if re.fullmatch(r'[a-zA-Z0-9_-]{1,8}(\.[a-zA-Z0-9]{1,3})?', name):
        return name
    extension = Path(name).suffix[1:4].upper()
    return f'BR{number:06d}.{extension}|{name}'


class Tables:
    """One x64 component per file, with a stable identity based on its path."""

    def __init__(self, files):
        self.components = []
        self.features = []
        self.files = []
        self.hashes = []
        self.paths = {}
        self.launcher = None
        for number, (name, path) in enumerate(sorted(files.items()), 1):
            key = f'F{number:05d}'
            component = f'C{number:05d}'
            if name == BROWSER_EXE:
                self.launcher = component
            folder = path.parent.name if '/' in name else 'Application'
            if folder not in {entry[0] for entry in DIRECTORIES[4:]}:
                raise ValueError('Unexpected install directory')
            self.components.append((component, guid('x64/' + name.lower()),
                                    folder, 256, None, key))
            self.features.append(('Browser', component))
            version, words = api.file_details(path)
            if words:
                self.hashes.append((key, 0, *words))
            self.files.append((key, component, file_name(path.name, number),
                               path.stat().st_size, version, None, 512, number))
            self.paths[key] = path
        if not self.launcher:
            raise ValueError('Missing browser executable')

    def write(self, db, folder):
        def add(table, columns, keys, rows):
            api.load_table(db, folder, table, columns, keys, rows)

        add('Property', 'Property:s72 Value:l0', 'Property', [
            ('ProductName', PRODUCT), ('ProductVersion', VERSION),
            ('DefaultUIFont', 'Normal'), ('SecureCustomProperties', 'BOREALDIR'),
            ('ProductCode', guid('product-x64-' + VERSION)),
            ('UpgradeCode', '{' + str(UPGRADE).upper() + '}'),
            ('Manufacturer', COMPANY), ('ProductLanguage', '1033'),
            ('ALLUSERS', '1'), ('INSTALLLEVEL', '1'), ('ARPNOMODIFY', '1'),
        ])
        add('Directory', 'Directory:s72 Directory_Parent:S72 DefaultDir:l255',
            'Directory', DIRECTORIES)
        add('Feature', 'Feature:s38 Feature_Parent:S38 Title:L64 Description:L255 '
            'Display:I2 Level:i2 Directory_:S72 Attributes:i2', 'Feature',
            [('Browser', None, PRODUCT, PRODUCT, 1, 1, None, 0)])
        add('Component', 'Component:s72 ComponentId:S38 Directory_:s72 '
            'Attributes:i2 Condition:S255 KeyPath:S72', 'Component', self.components)
        add('FeatureComponents', 'Feature_:s38 Component_:s72',
            'Feature_ Component_', self.features)
        add('File', 'File:s72 Component_:s72 FileName:l255 FileSize:i4 Version:S72 '
            'Language:S20 Attributes:I2 Sequence:i2', 'File', self.files)
        add('MsiFileHash', 'File_:s72 Options:i2 HashPart1:i4 HashPart2:i4 '
            'HashPart3:i4 HashPart4:i4', 'File_', self.hashes)
        add('Media', 'DiskId:i2 LastSequence:i2 DiskPrompt:L64 Cabinet:S255 '
            'VolumeLabel:S32 Source:S72', 'DiskId',
            [(1, len(self.files), None, '#boreal.cab', None, None)])
        add('Shortcut', 'Shortcut:s72 Directory_:s72 Name:l128 Component_:s72 '
            'Target:s72 Arguments:S255 Description:L255 Hotkey:I2 Icon_:S72 '
            'IconIndex:I2 ShowCmd:I2 WkDir:S72 DisplayResourceDLL:S255 '
            'DisplayResourceId:I2 DescriptionResourceDLL:S255 DescriptionResourceId:I2',
            'Shortcut', [('BorealStart', 'ProgramMenuFolder', PRODUCT, self.launcher,
                          '[Application]' + BROWSER_EXE, None, PRODUCT, None, None,
                          None, 1, 'Application', None, None, None, None)])
        # Windows Installer can expose a compatibility build number. Read
        # the native operating system's build string before launch conditions.
        # AppSearch queries Signature even for a raw registry value. Keep
        # it empty so NativeBuild does not become a file search.
        add('Signature', 'Signature:s72 FileName:s255 MinVersion:S20 MaxVersion:S20 '
            'MinSize:I4 MaxSize:I4 MinDate:I4 MaxDate:I4 Languages:S255',
            'Signature', [])
        # Restore the chosen path for repair and removal of this product.
        # The administrative sequence does not write the registry.
        location_key = rf'SOFTWARE\Boreal\Browser\{VERSION}'
        add('Registry', 'Registry:s72 Root:i2 Key:l255 Name:L255 Value:L0 '
            'Component_:s72', 'Registry', [
                ('BrowserLocation', 2, location_key, 'InstallLocation',
                 '[BOREALDIR]', self.launcher)])
        add('RegLocator', 'Signature_:s72 Root:i2 Key:s255 Name:S255 Type:I2',
            'Signature_', [('NativeBuild', 2,
                            r'SOFTWARE\Microsoft\Windows NT\CurrentVersion',
                            'CurrentBuildNumber', 18),
                           ('BrowserLocation', 2, location_key, 'InstallLocation', 18)])
        add('AppSearch', 'Property:s72 Signature_:s72', 'Property Signature_',
            [('BOREAL_OS_BUILD', 'NativeBuild'),
             ('PREVIOUSBOREALDIR', 'BrowserLocation')])
        add('LaunchCondition', 'Condition:s255 Description:l255', 'Condition',
            [('Installed OR (VersionNT64 AND BOREAL_OS_BUILD >= 10240)',
              'Boreal requires 64-bit Windows 10 or later.'),
             ('ACTION = "ADMIN" OR NOT BOREALDIR OR (' +
              VALID_FOLDER + ')', FOLDER_MESSAGE)])
        write_ui(add)
        # Type 51 copies a property. It runs only for maintenance, before
        # directory costing, and never changes an administrative image.
        add('CustomAction', 'Action:s72 Type:i2 Source:S72 Target:S255 '
            'ExtendedType:I4', 'Action', [
                ('RestoreBorealDir', 51, 'BOREALDIR', '[PREVIOUSBOREALDIR]', None)])
        add('InstallExecuteSequence', 'Action:s72 Condition:S255 Sequence:I2',
            'Action', [(name, None, seq) for name, seq in SEQUENCE] + [
                ('RestoreBorealDir', 'Installed AND PREVIOUSBOREALDIR', 75)])
        add('AdminExecuteSequence', 'Action:s72 Condition:S255 Sequence:I2',
            'Action', [(name, None, seq) for name, seq in ADMIN_SEQUENCE])


def cabinet(folder, files):
    # File identifiers must occur in the same order as the File.Sequence column.
    directives = [
        '.OPTION EXPLICIT', '.Set CabinetNameTemplate=boreal.cab',
        '.Set DiskDirectoryTemplate=.', '.Set MaxDiskSize=0',
        '.Set MaxCabinetSize=0', '.Set Cabinet=ON', '.Set Compress=ON',
        '.Set CompressionType=MSZIP', '.Set RptFileName=boreal.rpt',
        '.Set InfFileName=boreal.inf',
    ]
    directives.extend(f'"{path}" {key}' for key, path in files.items())
    (folder / 'package.ddf').write_bytes(('\r\n'.join(directives) + '\r\n').encode('ascii'))
    subprocess.run([r'C:\Windows\System32\makecab.exe', '/F', 'package.ddf'],
                   cwd=folder, check=True, stdin=subprocess.DEVNULL, timeout=180,
                   stdout=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    # Expand to the temporary directory and compare every embedded input.
    check = folder / 'expanded'
    check.mkdir()
    result = folder / 'boreal.cab'
    subprocess.run([r'C:\Windows\System32\expand.exe', str(result), '-F:*', str(check)],
                   cwd=folder, check=True, stdin=subprocess.DEVNULL, timeout=180,
                   stdout=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    if {path.name for path in check.iterdir()} != set(files):
        raise ValueError('Unexpected cabinet contents')
    return result


def build(delivery):
    target = delivery / FILENAME
    if target.exists():
        raise FileExistsError('Preserve the existing MSI')
    approved = json.loads(local_file(delivery / 'verified.json').read_text(encoding='utf-8'))
    original = json.loads(local_file(delivery / 'unsigned.json').read_text(encoding='utf-8'))
    if approved.keys() != original.keys() or not {*SIGNABLE, VENDOR} <= approved.keys():
        raise ValueError('Incomplete signature manifest')
    files = {}
    for name, checksum in approved.items():
        if name.lower() == 'chrome.exe':
            raise ValueError('Unexpected additional browser executable')
        if not re.fullmatch(r'(?:[a-zA-Z0-9]+/)?[a-zA-Z0-9_-][a-zA-Z0-9._-]*', name):
            raise ValueError('Invalid file path')
        if name not in SIGNABLE and checksum != original[name]:
            raise ValueError(f'Unexpected file change: {name}')
        if name in SIGNABLE and checksum == original[name]:
            raise ValueError(f'Unsigned file: {name}')
        path = local_file(delivery / 'payload' / name)
        if digest(path) != checksum:
            raise ValueError(f'Payload mismatch: {name}')
        files[name] = path
    tables = Tables(files)
    with tempfile.TemporaryDirectory(dir=delivery) as temp:
        folder = Path(temp)
        cab = cabinet(folder, tables.paths)
        for key, path in tables.paths.items():
            name = path.relative_to(delivery / 'payload').as_posix()
            if digest(folder / 'expanded' / key) != approved[name]:
                raise ValueError(f'Archive mismatch: {name}')
        work = folder / FILENAME
        with api.handle(api.open_database, str(work), 3) as db:
            tables.write(db, folder)
            api.add_cabinet(db, cab)
            api.write_summary(db, '{' + str(uuid.uuid4()).upper() + '}',
                              COMPANY, f'{PRODUCT} {VERSION}')
            api.checked(api.commit, db)
        sizes = {item[0]: item[3] for item in tables.files}
        api.verify_database(work, sizes, digest(cab))
        work.rename(target)
    print(f'{digest(target)}  {target.name}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('delivery', type=Path)
    build(parser.parse_args().delivery.absolute())
