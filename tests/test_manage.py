import importlib.util, json, tempfile, unittest
from unittest.mock import patch
from pathlib import Path

def module(name):
    p=Path(__file__).resolve().parents[1]/'scripts'/f'{name}.py';s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
manage=module('manage');validator=module('validate')

class InstallTests(unittest.TestCase):
    def setUp(self):
        parent=Path(__file__).resolve().parents[1]/'.local/test-tmp';parent.mkdir(parents=True,exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=parent);self.base=Path(self.tmp.name).resolve();assert self.base.is_relative_to(parent.resolve());self.repo=self.base/'repo';self.target=self.base/'target'
        (self.repo/'registry').mkdir(parents=True)
        for n in ['chief','domain']:
            d=self.repo/'skills'/n;d.mkdir(parents=True);(d/'SKILL.md').write_text(n+' v1',encoding='utf-8')
        self.reg={'version':'1.0.0','skills':[{'id':n,'path':'skills/'+n,'version':'1','dependencies':[] if n=='chief' else ['chief']} for n in ['chief','domain']],'profiles':{'all':['domain']}}
        self.refresh()
    def tearDown(self):self.tmp.cleanup()
    def refresh(self):
        (self.repo/'registry/skills.json').write_text(json.dumps(self.reg),encoding='utf-8')
        (self.repo/'release-manifest.json').write_text(json.dumps(validator.manifest(self.repo)),encoding='utf-8')
    def install(self,**kw):return manage.install(self.target,repo=self.repo,**kw)
    def test_fresh_dependency_closure_and_noop(self):
        result=self.install();self.assertEqual(result['changed'],2);self.assertTrue((self.target/'chief/SKILL.md').exists());self.assertEqual(self.install()['status'],'unchanged')
    def test_dry_run_writes_nothing(self):
        self.assertTrue(self.install(dry=True)['dryRun']);self.assertFalse(self.target.exists())
    def test_local_and_remote_disjoint_changes_merge_and_remain_on_next_update(self):
        self.install(); (self.target/'domain/SKILL.md').write_text('local',encoding='utf-8')
        (self.repo/'skills/domain/extra.md').write_text('upstream',encoding='utf-8'); self.refresh()
        result=self.install(); self.assertEqual(result['status'],'installed')
        self.assertEqual((self.target/'domain/SKILL.md').read_text(),'local')
        self.assertEqual((self.target/'domain/extra.md').read_text(),'upstream')
        (self.repo/'skills/domain/extra.md').write_text('upstream 2',encoding='utf-8'); self.refresh(); self.install()
        self.assertEqual((self.target/'domain/SKILL.md').read_text(),'local')
        self.assertEqual((self.target/'domain/extra.md').read_text(),'upstream 2')
    def test_overlapping_changes_block_without_writes(self):
        self.install(); (self.target/'domain/SKILL.md').write_text('local',encoding='utf-8')
        (self.repo/'skills/domain/SKILL.md').write_text('remote',encoding='utf-8'); self.refresh()
        before=(self.target/manage.STATE).read_bytes()
        with self.assertRaisesRegex(ValueError,'Overlapping'): self.install()
        self.assertEqual(before,(self.target/manage.STATE).read_bytes()); self.assertEqual((self.target/'domain/SKILL.md').read_text(),'local')
    def test_local_deletion_preserved_and_upstream_deletion_conflict(self):
        (self.repo/'skills/domain/extra.md').write_text('base',encoding='utf-8'); self.refresh(); self.install()
        (self.target/'domain/extra.md').unlink(); (self.repo/'skills/domain/SKILL.md').write_text('remote',encoding='utf-8'); self.refresh(); self.install()
        self.assertFalse((self.target/'domain/extra.md').exists()); self.assertEqual((self.target/'domain/SKILL.md').read_text(),'remote')
    def test_unmanaged_requires_review_and_keeps_backup(self):
        (self.target/'domain').mkdir(parents=True);(self.target/'domain/custom.txt').write_text('keep',encoding='utf-8')
        with self.assertRaises(ValueError):self.install()
        r=self.install(adopt=True);manage.rollback(self.target,r['transaction']);self.assertEqual((self.target/'domain/custom.txt').read_text(),'keep');self.assertFalse((self.target/'chief').exists())
    def test_update_and_rollback(self):
        self.install();(self.repo/'skills/domain/SKILL.md').write_text('v2',encoding='utf-8');self.reg['version']='1.1.0';self.refresh();r=self.install();self.assertEqual((self.target/'domain/SKILL.md').read_text(),'v2');manage.rollback(self.target,r['transaction']);self.assertEqual((self.target/'domain/SKILL.md').read_text(),'domain v1')
    def test_rollback_protects_new_local_changes(self):
        r=self.install();(self.target/'domain/SKILL.md').write_text('new local',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'local changes'):manage.rollback(self.target,r['transaction'])
    def test_tampered_source_refuses_before_target_write(self):
        (self.repo/'skills/domain/SKILL.md').write_text('tampered',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'hash mismatch'):self.install()
        self.assertFalse(self.target.exists())
    def test_path_traversal_rejected(self):
        self.reg['skills'][1]['id']='../escape';self.reg['profiles']['all']=['../escape'];self.refresh()
        with self.assertRaisesRegex(ValueError,'Invalid skill'):self.install()
        self.assertFalse(self.target.exists())
    def test_missing_dependency_blocks_without_write(self):
        self.reg['skills'][1]['dependencies']=['missing'];self.refresh()
        with self.assertRaisesRegex(ValueError,'Unknown skill'):self.install()
        self.assertFalse(self.target.exists())
    def test_source_path_escape_rejected(self):
        self.reg['skills'][1]['path']='../outside';self.refresh()
        with self.assertRaisesRegex(ValueError,'Source path escapes'):self.install()
        self.assertFalse(self.target.exists())
    def test_failure_after_first_move_restores_bundle(self):
        original=Path.rename
        def failing(path,target):
            if path.name=='domain' and path.parent.name=='staged':raise OSError('simulated disk failure')
            return original(path,target)
        with patch.object(Path,'rename',failing):
            with self.assertRaisesRegex(OSError,'simulated'):self.install()
        self.assertFalse((self.target/'chief').exists());self.assertFalse((self.target/'domain').exists());self.assertEqual(json.loads((self.target/manage.STATE).read_text())['skills'],{})
    def test_old_rollback_cannot_remove_newer_ownership(self):
        first=self.install();(self.repo/'skills/domain/SKILL.md').write_text('new release',encoding='utf-8');self.refresh();self.install()
        with self.assertRaisesRegex(ValueError,'Newer installation'):manage.rollback(self.target,first['transaction'])
    def add_old(self):
        d=self.repo/'skills/old';d.mkdir(parents=True);(d/'SKILL.md').write_text('old v1',encoding='utf-8')
        self.reg['skills'].append({'id':'old','path':'skills/old','version':'1','dependencies':['chief']});self.reg['profiles']['all']=['domain','old'];self.refresh();self.install()
        import shutil;shutil.rmtree(d);self.reg['skills'].pop();self.reg['profiles']['all']=['domain'];self.reg['version']='2.0.0';self.refresh()
    def test_retired_skill_moves_to_backup_and_rollback_restores(self):
        self.add_old();r=self.install()
        self.assertEqual(r['retired'],['old']);self.assertFalse((self.target/'old').exists())
        self.assertNotIn('old',json.loads((self.target/manage.STATE).read_text())['skills'])
        self.assertEqual(self.install()['status'],'unchanged')
        manage.rollback(self.target,r['transaction']);self.assertEqual((self.target/'old/SKILL.md').read_text(),'old v1')
    def test_rerun_with_merged_local_change_is_unchanged(self):
        self.install();(self.target/'domain/notes.md').write_text('mine',encoding='utf-8')
        (self.repo/'skills/domain/extra.md').write_text('upstream',encoding='utf-8');self.refresh()
        self.assertEqual(self.install()['status'],'installed')
        backups=len(list((self.target/manage.BACKUPS).iterdir()))
        self.assertEqual(self.install()['status'],'unchanged')
        self.assertEqual(len(list((self.target/manage.BACKUPS).iterdir())),backups)
        self.assertEqual((self.target/'domain/notes.md').read_text(),'mine')
    def test_retire_keeps_previously_merged_local_change(self):
        d=self.repo/'skills/old';d.mkdir(parents=True);(d/'SKILL.md').write_text('old v1',encoding='utf-8')
        self.reg['skills'].append({'id':'old','path':'skills/old','version':'1','dependencies':['chief']});self.reg['profiles']['all']=['domain','old'];self.refresh();self.install()
        (self.target/'old/notes.md').write_text('mine',encoding='utf-8')
        (d/'extra.md').write_text('upstream',encoding='utf-8');self.refresh();self.install()
        import shutil;shutil.rmtree(d);self.reg['skills'].pop();self.reg['profiles']['all']=['domain'];self.reg['version']='2.0.0';self.refresh()
        r=self.install();self.assertEqual(r.get('keptWithLocalChanges'),['old'])
        self.assertEqual((self.target/'old/notes.md').read_text(),'mine')
    def test_retired_skill_with_local_changes_is_kept(self):
        self.add_old();(self.target/'old/SKILL.md').write_text('my notes',encoding='utf-8')
        r=self.install();self.assertEqual(r.get('keptWithLocalChanges'),['old']);self.assertEqual((self.target/'old/SKILL.md').read_text(),'my notes')
        self.assertIn({'id':'old','status':'retired-still-installed'},manage.doctor(self.target,repo=self.repo)['skills'])

if __name__=='__main__':unittest.main()
