import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/brand-omni-growth-expert/scripts'))
import brand_workspace as kb
import archive_init


class WorkspaceFirstTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_agents_converge_and_repair(self):
        def run(_):
            root = kb.workspace_root(self.folder, '示例 A', 'brand-a')
            return kb.ensure(root)['brandRoot']

        with ThreadPoolExecutor(max_workers=2) as pool:
            paths = list(pool.map(run, [0, 1]))
        self.assertEqual(paths[0], paths[1])
        root = self.folder/'示例A品牌工作空间'
        self.assertEqual(root, Path(paths[0]))
        for platform in ['抖音视频号','小红书','公众号','GEO获客','全网获客','投流获客','达人合作']:
            self.assertTrue((root/'公域获客'/platform).is_dir())
        folder = root/'品牌相关资料'/'IP资料库'
        folder.rmdir()
        for file in ['CLAUDE.md','AGENTS.md','工作空间说明.md']:
            self.assertTrue((root/file).is_file())
        (root/'AGENTS.md').write_bytes(b'local')
        self.assertEqual(kb.workspace_root(root/'工作台','示例 A','brand-a'), root)
        self.assertEqual(kb.workspace_root(self.folder,'新名称','brand-a'), root)
        self.assertEqual(kb.ensure(root)['newPrincipleFiles'], 0)
        self.assertTrue(folder.exists())
        self.assertEqual((root/'AGENTS.md').read_bytes(), b'local')

    def test_different_brands_cannot_use_one_folder(self):
        one = kb.workspace_root(self.folder,'甲','a')
        two = kb.workspace_root(self.folder,'甲','b')
        self.assertNotEqual(one, two)
        self.assertEqual(kb.workspace_root(self.folder,'甲','b'), two)
        with self.assertRaises(ValueError):
            kb.workspace_root(one,'甲','b')
        self.assertEqual((one/kb.MARKER).read_bytes(), b'a\n')
        unmarked = self.folder/'乙品牌工作空间'
        unmarked.mkdir()
        (unmarked/'作品.txt').write_text('existing')
        with self.assertRaises(ValueError):
            kb.workspace_root(self.folder,'乙','c')
        self.assertFalse((unmarked/kb.MARKER).exists())

    def test_old_task_is_resumed_in_place(self):
        root = kb.workspace_root(self.folder,'示例','a')
        task=root/'公域获客/内容获客/小红书/20261201/原作品'
        task.mkdir(parents=True)
        kb.ensure(root)
        selected,_=archive_init.build(root,'xiaohongshu','work','原作品','20261201')
        self.assertEqual(selected,task)
        fresh,_=archive_init.build(root,'xiaohongshu','work','新作品','20261201')
        self.assertEqual(fresh,root/'公域获客/小红书/20261201/新作品')

    def test_unsafe_paths_and_missing_marker(self):
        with self.assertRaises(ValueError):
            kb.workspace_root(self.folder,'../','a')
        with self.assertRaises(ValueError):
            kb.workspace_root(self.folder,'正常','..')
        with self.assertRaises(ValueError):
            kb.workspace(self.folder,'a',False)
