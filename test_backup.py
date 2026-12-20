import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from zipfile import ZipFile, BadZipFile
from FusionBackupManager.FusionBackupManager import clean, save_output, inspect_archive


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.stage = self.folder / 'stage'
        self.stage.mkdir()
        self.rows = []

    def export(self, filename, linked=True):
        with ZipFile(self.stage / filename, 'w') as z:
            z.writestr('sample', b'example')
        save_output(self.stage, self.folder, 'sample', 'f3z' if linked else 'f3d',
                    linked, lambda *args: self.rows.append(args))

    def test_double_extension(self):
        self.export('export.f3z.f3d')
        self.assertEqual(self.rows[0][:2], ('INCOMPLETE', self.folder / 'sample.f3d'))

    def test_bundle_unproven(self):
        self.export('export.f3z')
        self.assertEqual(self.rows[0][0], 'INCOMPLETE')

    def test_collision(self):
        old = self.folder / 'sample.f3d'
        old.write_bytes(b'original')
        self.export('export.f3d', False)
        self.assertEqual(old.read_bytes(), b'original')
        self.assertTrue((self.folder / 'sample (2).f3d').exists())

    def test_crc(self):
        path = self.stage / 'sample.f3d'
        with ZipFile(path, 'w') as z:
            z.writestr('part', b'example')
        path.write_bytes(path.read_bytes().replace(b'example', b'changed'))
        with self.assertRaises((BadZipFile, ValueError)):
            inspect_archive(path)

    def test_names(self):
        self.assertEqual(clean('CON.txt'), '_CON.txt')
        self.assertEqual(clean('..'), '_')
        self.assertEqual(clean('a/b'), 'a_b')

    def test_missing(self):
        with self.assertRaises(ValueError):
            save_output(self.stage, self.folder, 'sample', 'pdf', False, print)
