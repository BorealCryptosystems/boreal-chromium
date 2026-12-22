"""Exercise native setup tables and conditions without installing a product."""

import ctypes as c
from pathlib import Path
import tempfile
import unittest
import uuid

import msi_database as api
from boreal_payload import BROWSER_EXE
from build_boreal_msi_native import COMPANY, Tables, VERSION
from check_boreal_admin_image import read_rows
from installer_ui import VALID_FOLDER

open_package = api.bind('MsiOpenPackageExW', api.TEXT, api.UINT, api.OUT)
set_value = api.bind('MsiSetPropertyW', api.UINT, api.TEXT, api.TEXT)
evaluate = api.bind('MsiEvaluateConditionW', api.UINT, api.TEXT)
internal_ui = api.bind('MsiSetInternalUI', api.UINT, c.c_void_p)
do_action = api.bind('MsiDoActionW', api.UINT, api.TEXT)
set_path = api.bind('MsiSetTargetPathW', api.UINT, api.TEXT, api.TEXT)
get_path = api.bind('MsiGetTargetPathW', api.UINT, api.TEXT, api.TEXT, api.OUT)


class InstallerUITests(unittest.TestCase):
    def setUp(self):
        # No cabinet or installation. Only directory costing is exercised.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.package = root / 'tables.msi'
        with api.handle(api.open_database, str(self.package), 3) as db:
            Tables({BROWSER_EXE: Path(__file__)}).write(db, root)
            api.write_summary(db, '{' + str(uuid.uuid4()).upper() + '}',
                              COMPANY, 'Boreal ' + VERSION)
            api.checked(api.commit, db)

    def test_control_help_separator(self):
        with api.handle(api.open_database, str(self.package), None) as db:
            rows = read_rows(db, 'SELECT `Control`, `Help` FROM `Control` '
                                 'WHERE `Help` IS NOT NULL')
            self.assertIn(('Destination', 'Installation folder|'), rows)
            for control, help_text in rows:
                with self.subTest(control=control):
                    self.assertEqual(help_text.count('|'), 1)

    def test_setup_and_exit_routes(self):
        with api.handle(api.open_database, str(self.package), None) as db:
            sequence = dict(read_rows(db, 'SELECT `Action`, `Sequence` '
                                          'FROM `InstallUISequence`'))
            self.assertLess(int(sequence['CostFinalize']), int(sequence['BorealSetup']))
            self.assertLess(int(sequence['BorealSetup']), int(sequence['ExecuteAction']))
            self.assertEqual(sequence['BorealComplete'], '-1')
            self.assertEqual(sequence['BorealCancelled'], '-2')
            self.assertEqual(sequence['BorealFailed'], '-3')
            controls = dict(read_rows(db, "SELECT `Control`, `Type` FROM `Control` "
                                          "WHERE `Dialog_` = 'BorealSetup'"))
            self.assertEqual(controls['Destination'], 'PathEdit')
            events = read_rows(db, "SELECT `Event`, `Argument` FROM `ControlEvent` "
                                   "WHERE `Control_` = 'Install' ORDER BY `Ordering`")
            self.assertEqual(events, [('SpawnDialog', 'InvalidFolder'),
                                      ('SetTargetPath', 'BOREALDIR'),
                                      ('[BorealInstalling]', '1'),
                                      ('EndDialog', 'Return')])
            self.assertEqual(read_rows(db, 'SELECT `Type`, `Target` FROM `CustomAction`'),
                             [('51', '[PREVIOUSBOREALDIR]')])
            actions = dict(read_rows(db, 'SELECT `Action`, `Sequence` '
                                         'FROM `AdminExecuteSequence`'))
            for name in ('RestoreBorealDir', 'WriteRegistryValues', 'BorealSetup'):
                self.assertNotIn(name, actions)

    def test_folder_selection_updates_browser_location(self):
        previous = internal_ui(2, None)
        self.addCleanup(internal_ui, previous, None)
        with api.handle(open_package, str(self.package), 1) as session:
            root = self.package.parent
            for name in ('BOREALDIR', 'ProgramMenuFolder'):
                api.checked(set_value, session, name, str(root / name))
            for action in ('CostInitialize', 'FileCost', 'CostFinalize'):
                api.checked(do_action, session, action)
            chosen = root / 'Boreal Test'
            api.checked(set_path, session, 'BOREALDIR', str(chosen))
            for key, expected in [('Application', chosen / 'Application'),
                                  ('locales', chosen / 'Application' / 'locales')]:
                buf = c.create_unicode_buffer(512)
                length = api.UINT(len(buf))
                api.checked(get_path, session, key, buf, c.byref(length))
                self.assertEqual(Path(buf.value), expected)

    def test_windows_installer_path_conditions(self):
        previous = internal_ui(2, None)  # INSTALLUILEVEL_NONE
        self.addCleanup(internal_ui, previous, None)
        with api.handle(open_package, str(self.package), 1) as session:
            root = 'C:\\Program Files\\'
            api.checked(set_value, session, 'ProgramFiles64Folder', root)
            for path, allowed in [
                    (root + 'Boreal', True), (root + 'Test Browsers\\Boreal\\', True),
                    (root, False), ('C:\\Program Files2\\Boreal', False),
                    (root + '..\\Temp', False), (root + '/Temp', False),
                    ('\\\\host\\share\\Boreal', False), ('D:\\Temp', False)]:
                with self.subTest(path=path):
                    api.checked(set_value, session, 'BOREALDIR', path)
                    self.assertEqual(evaluate(session, VALID_FOLDER), int(allowed))
            with api.handle(api.open_database, str(self.package), None) as db:
                for table, key in [('ControlEvent', 'Event'), ('InstallUISequence', 'Action'),
                                   ('LaunchCondition', 'Description'),
                                   ('InstallExecuteSequence', 'Action')]:
                    for name, condition in read_rows(
                            db, f'SELECT `{key}`, `Condition` FROM `{table}`'):
                        if condition:
                            self.assertIn(evaluate(session, condition), (0, 1), name)


if __name__ == '__main__':
    unittest.main(verbosity=2)
