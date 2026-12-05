import importlib.util,json,unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1];D=R/'skills/douyin-operations/references/03-创作/数字人与动态视频/dynamic-video-craft'
spec=importlib.util.spec_from_file_location('styles',D/'scripts/style_catalog.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class StyleSourceTests(unittest.TestCase):
    def test_index_count_and_identity(self):
        rows=m.search()['entries'];self.assertEqual(len(rows),360);self.assertEqual(len({x['id'] for x in rows}),360)
    def test_openmotion_catalog_counts(self):
        rows=m.search(source='openmotion')['entries'];self.assertEqual(len(rows),301)
        self.assertEqual(sum(r['kind']=='reference-breakdown' for r in rows),286)
        self.assertEqual(sum(r['motionDoc'].endswith('/source/motion.md') for r in rows),287)
    def test_only_licensed_sources_are_usable(self):
        usable=m.search(source='openmotion',usable=True)['entries'];self.assertEqual(len(usable),12)
        self.assertEqual({r['kind'] for r in usable},{'studio-template','local-package','remix-profile','original-example'})
        self.assertTrue(all(r['commercialUse']=='reference-only' for r in m.search(source='openmotion',kind='reference-breakdown')['entries']))
    def test_presenter_tech_keeps_its_own_notice(self):
        rows=m.search('Presenter Tech','openmotion')['entries'];self.assertEqual(len(rows),1)
        self.assertIn('MIT',rows[0]['license']);self.assertIn('不覆盖',rows[0]['license'])
    def test_no_motiongit_source_records(self):
        self.assertEqual(sum(r['source'] not in ('openmotion','lemo') for r in m.search()['entries']),0)
    def test_category_and_aspect_filters(self):
        rows=m.search(source='openmotion', category='product-demo', aspect='1:1')['entries']
        self.assertTrue(rows); self.assertTrue(all(x['category']=='product-demo' and x['aspect']=='1:1' for x in rows))
    def test_paper_docs_have_full_read_coverage(self):
        for key in ['paper lantern','paper popup']:
            row=m.search(key,'lemo')['entries'][0];self.assertEqual(row['coverage'],'Full STYLE read')
    def test_unknown_style_is_not_fabricated(self):
        self.assertEqual(m.search('does-not-exist')['count'],0)
    def test_other_style_stays_index_only(self):
        row=m.search('newsreel','lemo')['entries'][0];self.assertIn('index only',row['coverage'])

if __name__=='__main__':unittest.main()
