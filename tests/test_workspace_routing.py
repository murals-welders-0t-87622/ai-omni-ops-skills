import importlib.util, tempfile, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('workspace_routing',ROOT/'skills/00-omni-system-setup/scripts/configure-workspace.py')
module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)

class WorkspaceRoutingTests(unittest.TestCase):
    def test_append_preserves_existing_and_is_idempotent(self):
        parent=ROOT/'.local/test-tmp'; parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as directory:
            path=Path(directory)/'AGENTS.md'; original='# 原有规则\n\n不可删除\n'; path.write_text(original,encoding='utf-8')
            status,_=module.configure(directory); self.assertEqual(status,'added'); result=path.read_text(encoding='utf-8')
            self.assertTrue(result.startswith(original)); self.assertIn('视频',result)
            self.assertEqual(module.configure(directory)[0],'existing'); self.assertEqual(path.read_text(encoding='utf-8'),result)
    def test_upgrade_legacy_preserves_bytes_and_customizations(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'AGENTS.md'
            prefix=b'\xef\xbb\xbf# Existing\r\n'; suffix=b'\r\nCustom tail'
            path.write_bytes(prefix+module.LEGACY.replace('\n','\r\n').encode()+suffix)
            self.assertEqual(module.configure(directory,check=True)[0],'outdated')
            self.assertEqual(module.configure(directory)[0],'updated')
            self.assertEqual(path.read_bytes(),prefix+module.BLOCK.replace('\n','\r\n').encode()+suffix)
            self.assertEqual(module.configure(directory,check=True)[0],'existing')
            self.assertIn('brand-omni-growth-expert',module.BLOCK)
            self.assertIn('Computer Use',module.BLOCK)
            changed=path.read_bytes().replace(b'Computer Use',b'custom rule')
            path.write_bytes(changed)
            with self.assertRaises(ValueError):module.configure(directory)
            self.assertEqual(path.read_bytes(),changed)

    def test_upgrade_block_written_by_1_13_9(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'AGENTS.md'
            path.write_text('# Mine\n\n'+module.BLOCK_1_13_9+'\n',encoding='utf-8')
            self.assertEqual(module.configure(directory,check=True)[0],'outdated')
            self.assertEqual(module.configure(directory)[0],'updated')
            text=path.read_text(encoding='utf-8')
            self.assertIn('douyin-operations',text);self.assertNotIn('creative-production-router',text);self.assertTrue(text.startswith('# Mine'))

    def test_partial_markers_not_overwritten(self):
        parent=ROOT/'.local/test-tmp'; parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as directory:
            path=Path(directory)/'AGENTS.md'; path.write_text(module.START,encoding='utf-8')
            with self.assertRaises(ValueError): module.configure(directory)
            self.assertEqual(path.read_text(encoding='utf-8'),module.START)

if __name__=='__main__': unittest.main()
