"""Read-only checks for the administrative image of the native x64 package."""

import argparse
import ctypes as c
import json
from pathlib import Path
import stat
import unittest

import msi_database as api
from boreal_payload import BROWSER_EXE, digest, local_file
from build_boreal_msi_native import ADMIN_SEQUENCE, FILENAME, VERSION


def read_rows(db, query):
    """Read two-column projections from the actual Windows Installer tables."""
    rows = []
    with api.handle(api.open_view, db, query) as view:
        api.checked(api.execute, view, 0)
        while True:
            record = api.UINT()
            status = api.fetch(view, c.byref(record))
            if status == 259:  # ERROR_NO_MORE_ITEMS
                return rows
            if status:
                raise OSError(status, 'Cannot read installer table')
            try:
                fields = []
                for column in (1, 2):
                    buf = c.create_unicode_buffer(256)
                    length = api.UINT(len(buf))
                    api.checked(api.get_text, record, column, buf, c.byref(length))
                    fields.append(buf.value)
                rows.append(tuple(fields))
            finally:
                api.checked(api.close, record)


def image_files(directory, depth=0):
    for path in directory.iterdir():
        if path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError('Unexpected reparse point in administrative image')
        if path.is_dir():
            if depth >= 3:
                raise ValueError('Unexpected subdirectory in administrative image')
            yield from image_files(path, depth + 1)
        else:
            yield path


def check_image(image, expected):
    """Reject missing, extra, redirected and changed files, including reparse points."""
    application = image / 'Boreal' / 'Application'
    package = image / FILENAME
    local_file(package)
    files = {}
    for path in image_files(image):
        if path == package:
            continue
        name = path.relative_to(application).as_posix()
        if name not in expected:
            raise ValueError('Unexpected file in administrative image')
        files[name] = digest(local_file(path))
    if not files or files != expected:
        raise ValueError('Administrative payload mismatch')
    return files


class AdministrativeImageTests(unittest.TestCase):
    def test_product_version(self):
        package = local_file(self.image / FILENAME)
        with api.handle(api.open_database, str(package), None) as db:
            properties = dict(read_rows(db, 'SELECT `Property`, `Value` FROM `Property`'))
        self.assertEqual(properties['ProductVersion'], VERSION)
        self.assertEqual(FILENAME, f'Boreal-{VERSION}-x64.msi')

    def test_actions(self):
        package = local_file(self.image / FILENAME)
        with api.handle(api.open_database, str(package), None) as db:
            actions = read_rows(db, 'SELECT `Action`, `Sequence` '
                                'FROM `AdminExecuteSequence` ORDER BY `Sequence`')
        self.assertEqual(actions, [(a, str(n)) for a, n in ADMIN_SEQUENCE])

    def test_launcher(self):
        self.assertEqual(BROWSER_EXE, 'Borealchromium.exe')
        self.assertIn(BROWSER_EXE, self.expected)
        self.assertNotIn('chrome.exe', (k.lower() for k in self.expected))
        package = local_file(self.image / FILENAME)
        with api.handle(api.open_database, str(package), None) as db:
            shortcuts = read_rows(db, 'SELECT `Component_`, `Target` FROM `Shortcut`')
            files = read_rows(db, 'SELECT `Component_`, `FileName` FROM `File`')
        launchers = [key for key, name in files if name.split('|')[-1] == BROWSER_EXE]
        self.assertEqual(len(launchers), 1)
        self.assertEqual(shortcuts, [(launchers[0], '[Application]' + BROWSER_EXE)])

    def test_extracted_content(self):
        self.assertEqual(check_image(self.image, self.expected), self.expected)

    def test_refuse_unexpected_file(self):
        missing_entry = self.expected.copy()
        missing_entry.pop(BROWSER_EXE)
        with self.assertRaisesRegex(ValueError, 'Unexpected file'):
            check_image(self.image, missing_entry)

    def test_refuse_altered_content(self):
        altered = self.expected.copy()
        altered[BROWSER_EXE] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'payload mismatch'):
            check_image(self.image, altered)

    def test_refuse_missing_file(self):
        extra = self.expected.copy()
        extra['absent-resource.pak'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'payload mismatch'):
            check_image(self.image, extra)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    AdministrativeImageTests.image = args.image.absolute()
    AdministrativeImageTests.expected = json.loads(
        local_file(args.manifest.absolute()).read_text(encoding='utf-8'))
    unittest.main(argv=[__file__, '-v'])
