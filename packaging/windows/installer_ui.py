"""Full Windows Installer UI for the per-machine Boreal browser package."""

# The server sequence independently checks the public property before costing.
# Do not let a relative, sibling, parent, share or drive path escape Program Files.
VALID_FOLDER = (
    'BOREALDIR ~<< ProgramFiles64Folder AND BOREALDIR ~<> ProgramFiles64Folder '
    'AND NOT (BOREALDIR >< "..") AND NOT (BOREALDIR >< "/") '
    'AND NOT (BOREALDIR >< "\\\\") AND NOT (BOREALDIR >< ";")'
)
FOLDER_MESSAGE = 'Choose a subfolder of [ProgramFiles64Folder] for Boreal.'
NEW_INSTALL = 'NOT Installed AND NOT (REMOVE ~="ALL")'


def write_ui(add):
    dialogs = []
    controls = []
    events = []

    def dialog(name, first, default, cancel):
        dialogs.append((name, 50, 50, 370, 220, 3, 'Boreal [ProductVersion] Setup',
                        first, default, cancel))

    def text(name, control, top, height, message):
        controls.append((name, control, 'Text', 20, top, 330, height,
                         3, None, message, None, None))

    def button(name, control, x, caption, following):
        controls.append((name, control, 'PushButton', x, 186, 70, 19, 3,
                         None, caption, following, None))

    def event(name, control, action, value, condition='1', order=1):
        events.append((name, control, action, value, condition, order))

    dialog('BorealSetup', 'Destination', 'Install', 'Cancel')
    text('BorealSetup', 'Heading', 15, 22,
         '{&Heading}Install Boreal [ProductVersion] for Windows x64')
    text('BorealSetup', 'Description', 43, 38,
         'Setup installs the experimental Boreal Chromium browser for all users '
         'and adds a Start menu shortcut. Administrator approval is required.')
    text('BorealSetup', 'Warning', 83, 32,
         'Test-only certificate roots are enabled by default. Use an isolated '
         'test environment. Avoid personal data and passwords.')
    text('BorealSetup', 'FolderLabel', 123, 16,
         'Installation folder under [ProgramFiles64Folder]')
    # Control.Help requires the separator even when only a tooltip is supplied.
    controls.append(('BorealSetup', 'Destination', 'PathEdit', 20, 140, 330,
                     20, 3, 'BOREALDIR', None, 'Install', 'Installation folder|'))
    button('BorealSetup', 'Install', 203, '&Install', 'Cancel')
    button('BorealSetup', 'Cancel', 280, 'Cancel', 'Destination')
    event('BorealSetup', 'Cancel', 'EndDialog', 'Exit')
    event('BorealSetup', 'Install', 'SpawnDialog', 'InvalidFolder',
          'NOT (' + VALID_FOLDER + ')')
    event('BorealSetup', 'Install', 'SetTargetPath', 'BOREALDIR', VALID_FOLDER, 2)
    event('BorealSetup', 'Install', '[BorealInstalling]', '1', VALID_FOLDER, 3)
    event('BorealSetup', 'Install', 'EndDialog', 'Return', VALID_FOLDER, 4)

    def message(name, heading, body, caption):
        dialog(name, 'Close', 'Close', 'Close')
        text(name, 'Heading', 23, 32, '{&Heading}' + heading)
        text(name, 'Body', 67, 105, body)
        button(name, 'Close', 280, caption, 'Close')
        event(name, 'Close', 'EndDialog', 'Return')

    message('InvalidFolder', 'Choose another folder', FOLDER_MESSAGE, 'OK')
    message('BorealComplete', 'Boreal [ProductVersion] was installed',
            'Open Boreal from the Start menu. The browser files are in '
            '[Application]', '&Finish')
    message('BorealCancelled', 'Setup was cancelled',
            'Setup did not finish installing Boreal.', 'Close')
    message('BorealFailed', 'Installation failed',
            'Windows Installer could not complete the installation. '
            'Check the destination folder, free space and administrator permissions.',
            'Close')
    add('TextStyle', 'TextStyle:s72 FaceName:s32 Size:i2 Color:I4 StyleBits:I2',
        'TextStyle', [('Normal', 'Segoe UI', 9, None, 0),
                      ('Heading', 'Segoe UI', 12, None, 1)])
    add('Dialog', 'Dialog:s72 HCentering:i2 VCentering:i2 Width:i2 Height:i2 '
        'Attributes:I4 Title:L128 Control_First:s50 Control_Default:S50 '
        'Control_Cancel:S50', 'Dialog', dialogs)
    add('Control', 'Dialog_:s72 Control:s50 Type:s20 X:i2 Y:i2 Width:i2 Height:i2 '
        'Attributes:I4 Property:S50 Text:L0 Control_Next:S50 Help:L50',
        'Dialog_ Control', controls)
    add('ControlEvent', 'Dialog_:s72 Control_:s50 Event:s50 Argument:l255 '
        'Condition:S255 Ordering:I2', 'Dialog_ Control_ Event Argument Condition',
        events)
    add('InstallUISequence', 'Action:s72 Condition:S255 Sequence:I2', 'Action', [
        ('AppSearch', None, 50),
        ('RestoreBorealDir', 'Installed AND PREVIOUSBOREALDIR', 75),
        ('LaunchConditions', None, 100),
        ('ValidateProductID', None, 700), ('CostInitialize', None, 800),
        ('FileCost', None, 900), ('CostFinalize', None, 1000),
        ('BorealSetup', NEW_INSTALL, 1100), ('ExecuteAction', None, 1300),
        ('BorealComplete', 'BorealInstalling', -1), ('BorealCancelled', 'BorealInstalling OR (' + NEW_INSTALL + ')', -2),
        ('BorealFailed', 'BorealInstalling OR (' + NEW_INSTALL + ')', -3),
    ])
