"""Primary checkout selection and non-destructive packaging safeguards."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import dev_paths
import build_tools


class PrimaryPaths(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for tool in ('material_browser', 'object_renamer'):
            repo, package = dev_paths.TOOLS[tool]
            source = self.root / repo
            (source / '.git').mkdir(parents=True)
            (source / package).mkdir()
            (source / package / '__init__.py').write_text("bl_info = {'version': (9, 8, 7)}", encoding='utf-8')

    def test_explicit_and_environment_root(self):
        with patch.dict(os.environ, {'BLENDER_TOOLS_DEV_ROOT': str(self.root)}):
            self.assertEqual(dev_paths.checkout('object_renamer'), self.root / 'BlenderObjectRenamer')
            self.assertEqual(dev_paths.development_root(self.root / 'override'), self.root / 'override')

    def test_both_supported_relative_layouts(self):
        for checkout in (self.root / 'BlenderToolbar', self.root / 'BlenderToolbar' / 'BlenderToolbar'):
            with patch.object(dev_paths, 'ROOT', checkout), patch.dict(os.environ, {}, clear=True):
                self.assertEqual(dev_paths.development_root(), self.root)

    def test_missing_primary_does_not_use_nested_clone(self):
        with self.assertRaises(FileNotFoundError):
            dev_paths.checkout('renderview', self.root)
        with self.assertRaises(ValueError):
            dev_paths.development_root(dev_paths.ROOT / 'projects')
        with self.assertRaises(KeyError):
            dev_paths.checkout('render_controls', self.root)

    def test_package_identity_and_refuse_overwrite(self):
        (self.root / 'BlenderObjectRenamer/blender_object_renamer/icon.svg').write_text('<svg/>', encoding='utf-8')
        output = self.root / 'packages'
        target = build_tools.build('object_renamer', output, self.root)
        self.assertEqual(target.name, 'blender_object_renamer-9.8.7.zip')
        with ZipFile(target) as archive:
            self.assertEqual(archive.namelist(), ['blender_object_renamer/__init__.py', 'blender_object_renamer/icon.svg'])
        self.assertEqual(build_tools.build('object_renamer', output, self.root), target)
        original = target.read_bytes()
        source = self.root / 'BlenderObjectRenamer/blender_object_renamer/__init__.py'
        source.write_text(source.read_text() + '\n# changed', encoding='utf-8')
        with self.assertRaises(ValueError):
            build_tools.build('object_renamer', output, self.root)
        self.assertEqual(target.read_bytes(), original)

    def test_bad_source_produces_no_partial_zip(self):
        source = self.root / 'BlenderMaterialBrowser/blender_material_browser/broken.py'
        source.write_text('<<<<<<< HEAD', encoding='utf-8')
        output = self.root / 'not-created'
        with self.assertRaises(SyntaxError):
            build_tools.build('material_browser', output, self.root)
        self.assertFalse(output.exists())
        with self.assertRaises(ValueError):
            build_tools.build('render_controls', output, self.root)


if __name__ == '__main__':
    unittest.main()
