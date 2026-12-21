"""Small, write-once Windows Installer database builder using the system API."""

import ctypes as c
from contextlib import contextmanager

MSI = c.WinDLL('msi.dll', winmode=0x800)
UINT = c.c_uint
TEXT = c.c_wchar_p
OUT = c.POINTER(UINT)


def bind(name, *types):
    fn = getattr(MSI, name)
    fn.argtypes = types
    fn.restype = UINT
    return fn


def checked(fn, *args):
    status = fn(*args)
    if status:
        raise OSError(status, f'{fn.__name__}: {c.FormatError(status)}')


open_database = bind('MsiOpenDatabaseW', TEXT, c.c_void_p, OUT)
open_view = bind('MsiDatabaseOpenViewW', UINT, TEXT, OUT)
execute = bind('MsiViewExecute', UINT, UINT)
fetch = bind('MsiViewFetch', UINT, OUT)
new_record = bind('MsiCreateRecord', UINT)
set_stream = bind('MsiRecordSetStreamW', UINT, UINT, TEXT)
read_stream = bind('MsiRecordReadStream', UINT, UINT, c.c_void_p, OUT)
import_table = bind('MsiDatabaseImportW', UINT, TEXT, TEXT)
summary = bind('MsiGetSummaryInformationW', UINT, TEXT, UINT, OUT)
set_property = bind('MsiSummaryInfoSetPropertyW', UINT, UINT, UINT, c.c_int,
                    c.c_void_p, TEXT)
persist = bind('MsiSummaryInfoPersist', UINT)
commit = bind('MsiDatabaseCommit', UINT)
close = bind('MsiCloseHandle', UINT)
get_text = bind('MsiRecordGetStringW', UINT, UINT, TEXT, OUT)
get_integer = bind('MsiRecordGetInteger', UINT, UINT)
version = bind('MsiGetFileVersionW', TEXT, TEXT, OUT, TEXT, OUT)
file_hash = bind('MsiGetFileHashW', TEXT, UINT, OUT)


@contextmanager
def handle(create, *args):
    result = UINT()
    checked(create, *args, c.byref(result))
    try:
        yield result.value
    finally:
        checked(close, result)


def load_table(db, folder, name, fields, keys, rows):
    columns, types = zip(*(pair.split(':') for pair in fields.split()))
    lines = [columns, types, [name, *keys.split()]]
    for row in rows:
        if len(row) != len(columns):
            raise ValueError(f'Invalid row in {name}')
        line = [str(item) if item is not None else '' for item in row]
        if any(set(item) & set('\t\r\n\0') for item in line):
            raise ValueError(f'Invalid field in {name}')
        lines.append(line)
    path = folder / (name + '.idt')
    path.write_bytes(''.join('\t'.join(row) + '\r\n' for row in lines).encode('ascii'))
    try:
        checked(import_table, db, str(folder), path.name)
    except OSError as error:
        raise ValueError(f'Cannot import {name}') from error


def write_summary(db, package_code, company, subject):
    # VT_LPSTR and VT_I4 are required by the summary property set.
    values = {1: 1252, 2: 'Installation Database', 3: subject, 4: company,
              5: 'Installer', 7: 'x64;1033', 9: package_code, 14: 500, 15: 2,
              18: 'Boreal', 19: 2}
    with handle(summary, db, None, len(values)) as info:
        for key, value in values.items():
            if isinstance(value, int):
                checked(set_property, info, key, 2 if key == 1 else 3, value,
                        None, None)
            else:
                checked(set_property, info, key, 30, 0, None, value)
        checked(persist, info)


def add_cabinet(db, cab):
    query = "INSERT INTO `_Streams` (`Name`, `Data`) VALUES ('boreal.cab', ?)"
    with handle(open_view, db, query) as view:
        record = new_record(1)
        if not record:
            raise MemoryError('Windows Installer record')
        try:
            checked(set_stream, record, 1, str(cab))
            checked(execute, view, record)
        finally:
            checked(close, record)


def file_details(path):
    buf = c.create_unicode_buffer(128)
    count = UINT(len(buf))
    status = version(str(path), buf, c.byref(count), None, None)
    if not status and buf.value:
        return buf.value, None
    # ERROR_FILE_INVALID and ERROR_RESOURCE_DATA_NOT_FOUND indicate an
    # unversioned file. Hash non-PE resources for repair and reinstall.
    if status not in (0, 1006, 1812, 1813, 1814):
        raise OSError(status, f'Reading file version: {path.name}')
    value = (UINT * 5)(20, 0, 0, 0, 0)
    checked(file_hash, str(path), 0, value)
    return None, [c.c_int32(word).value for word in value[1:]]


def verify_database(path, expected, cab_hash):
    import hashlib
    with handle(open_database, str(path), None) as db:
        with handle(open_view, db, 'SELECT `File`, `FileSize` FROM `File`') as view:
            checked(execute, view, 0)
            files = {}
            while True:
                record = UINT()
                status = fetch(view, c.byref(record))
                if status == 259:
                    break
                if status:
                    raise OSError(status, 'Cannot read file list')
                try:
                    buf = c.create_unicode_buffer(96)
                    size = UINT(len(buf))
                    checked(get_text, record, 1, buf, c.byref(size))
                    files[buf.value] = get_integer(record, 2)
                finally:
                    checked(close, record)
            if files != expected:
                raise ValueError('MSI File table does not match the manifest')
        query = "SELECT `Data` FROM `_Streams` WHERE `Name`='boreal.cab'"
        with handle(open_view, db, query) as view:
            checked(execute, view, 0)
            with handle(fetch, view) as row:
                data = c.create_string_buffer(65536)
                checksum = hashlib.sha256()
                while True:
                    size = UINT(len(data))
                    checked(read_stream, row, 1, data, c.byref(size))
                    if not size.value:
                        break
                    checksum.update(data.raw[:size.value])
                if checksum.hexdigest() != cab_hash:
                    raise ValueError('Embedded cabinet mismatch')
