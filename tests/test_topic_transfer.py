"""Synthetic fixtures only. No private sources and no external I/O."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/brand-topic-library/scripts'
sys.path.insert(0,str(SCRIPTS))
import check_transfer as gate
sys.path.pop(0)
fixture = runpy.run_path(str(Path(__file__).with_name('test_topic_plan.py')))['fixture']


def synthetic():
    card = fixture()
    card.update(evidenceScore='E2',platformVersions=[dict(platform='douyin')],hook=card['segments'][0]['says'],titles=[{'text':'空房验收还差哪一步？'}],
                cta='试两次再签字',coverTitle={'text':'门能正常打开吗？'})
    lines = ['空房验门，要带什么？','站着量缝看不见路上的阻挡。','铺上日常要用的东西。','再把它拿走重试一次。']
    stages = list(gate.ROUND_KEYS[1])
    drafts = [dict(text=p['says'],visual=p['visual'],addition='补充实测动作') for p in card['segments']]
    profiles = []
    for form, prefix in [('video','V'),('text','T')]:
        ann = []
        for j in range(1,33):
            evidence = (dict(startMs=0,endMs=1100,videoRef='sample',modalitiesUsed=['visual']) if prefix=='V'
                        else dict(snapshotRef='sample',paragraphId='1',startChar=0,endChar=4,quote='空房验门'))
            ann.append(dict(dimensionId=f'{prefix}{j:02}', status='observed', observation='合成观察'+str(j),
                            reason=f'测试字典第{j}个不同的定位',evidence=[evidence]))
        profiles.append(dict(form=form,inputCoverage=dict(bodyComplete=True,visualReadable=True,
                             transcriptReadable=True,alignmentKnown=True),annotations=ann))
    src=dict(recordId='sample',kind='speech',sourceCount=4,durationMs=11500,tail='最后一帧为复验',
             question='静态量缝能否替代开门验证',claim='要带着实际铺垫复验',mechanism='把验收换到入住状态',
             alternative='临近交房季',metric='样本采集时赞6100，超过同类对照的三倍',boundary='仅讨论同一户型的实测',
             lossIfRemoved='去掉复验无法排除地面问题',resultIds=['video-demo','text-demo'],profiles=profiles)
    src['lines'] = [dict(n=i+1,text=q,at=i*2500,job=stages[i],why='核实第%d个预期转折'%i,
                         link='对应门缝试验第%d步'%i) for i,q in enumerate(lines)]
    src['units'] = [dict(first=i,last=i,role=stages[i-1],purpose='功能'+str(i),
                         part=i,quote=r['text'],keep='保留条件对照'+str(i),replace='换成自家测试'+str(i),
                         proof='核实演示位置'+str(i)) for i,r in enumerate(drafts,1)]
    return dict(item=card,stage='topic',mainId='sample',sources=[src],draft=drafts,
                contract=dict(question='能只量一道缝吗',claim='让门走完整条路线',turn='静态与实走不一样',
                              ending='移开垫子再验证',difference='加上自家标记与排除动作'),
                scores={k:dict(value=4,why='测试项依据'+k) for k in gate.SCORES})


def records(packet):
    src=packet['sources'][0]
    return {i:dict(round=i,digest=gate.hash_of(packet),decision='pass',
                   checks={k:dict(quote=(src['lines'] if i==1 else packet['draft'])[j]['text'],
                                  why=f'核对第{i}轮的{k}细节') for j,k in enumerate(names)})
            for i,names in enumerate(gate.ROUND_KEYS,1)}


class TestTransfer(unittest.TestCase):
    def setUp(self):
        self.p=synthetic()
        self.src=self.p['sources'][0]

    def test_no_platform_or_benchmark_is_not_original_mode(self):
        for v in ([],[dict(platform="other")],[dict(platform="douyin")]*2):
            self.p["item"]["platformVersions"]=v
            self.assertTrue(gate.inspect(self.p,1))
        self.p["item"]["platformVersions"]=[dict(platform="wechat",diff="把结论放在开头")]
        self.p["sources"]=[]
        self.assertTrue(gate.inspect(self.p,1))

    def test_reference_can_reorder_select_and_change_length(self):
        self.src["units"]=self.src["units"][2::-2]
        self.src["lines"][1]["text"]="用于测试的原作细节"*15
        for platform in ("wechat","geo","xiaohongshu"):
            self.p["item"]["platformVersions"]=[dict(platform=platform,diff="把验收依据改成对照问答")]
            report=records(self.p)
            report[2]["checks"]["evidence"]["quote"]=self.p["draft"][2]["text"]
            self.assertEqual(gate.assess(self.p,report,3),[])
            self.assertEqual(len(gate.summary(self.p,report)["rounds"][1]["checks"]),2)
        self.p["item"]["platformVersions"].append(dict(platform="douyin"))
        self.assertTrue(gate.inspect(self.p,2))

    def test_reference_must_have_two_applications_and_card(self):
        self.p["item"]["platformVersions"]=[dict(platform="wechat",diff="https://example.invalid")]
        self.assertTrue(gate.inspect(self.p,1))
        self.p["item"]["platformVersions"][0]["diff"]="改用入住前后实测"
        self.src["units"].pop(2)
        self.assertIn("不同段落"," ".join(gate.inspect(self.p,2)))
        self.p["stage"]="draft"
        self.assertIn("已定选题卡"," ".join(gate.inspect(self.p,1)))
        self.p["item"].update(id="sample",revision=2,status="APPROVED")
        self.p["topicRef"]=dict(id="sample",revision=2,platform="wechat")
        self.assertFalse(gate.inspect(self.p,1))
        self.p["item"]["revision"]=3
        self.assertTrue(gate.inspect(self.p,1))

    def test_signal_is_not_a_benchmark(self):
        self.p["item"]["evidenceScore"]="E1"
        self.assertIn("研究线索"," ".join(gate.inspect(self.p,1)))
        self.p["item"]["evidenceScore"]="E2"
        self.src["metric"]="题材很热"
        self.assertIn("实际表现"," ".join(gate.inspect(self.p,1)))

    def test_normal(self):
        self.assertEqual(gate.assess(self.p,records(self.p),3),[])
        self.assertEqual(gate.summary(self.p,records(self.p))['scores'],[4]*7)

    def test_video_only_is_not_transcript_analysis(self):
        self.src['profiles'].pop()
        self.assertIn('T 32',' '.join(gate.inspect(self.p,1)))

    def test_silent_exemption_needs_silent_evidence(self):
        self.src['profiles'].pop()
        self.src['kind']='silent'
        self.assertTrue(gate.inspect(self.p,1))
        self.src['profiles'][0]['inputCoverage']['transcriptReadable']=False
        self.assertFalse(gate.inspect(self.p,1))

    def test_reason_reuse_and_missing_evidence(self):
        a=self.src['profiles'][0]['annotations']
        a[2]['reason']=a[1]['reason']
        a[4]['evidence']=[{}]
        issues=' '.join(gate.inspect(self.p,1))
        self.assertIn('共用理由',issues)
        self.assertIn('定位证据',issues)

    def test_skip_transcript_line_and_displaced_argument(self):
        del self.src['lines'][1]
        self.assertTrue(gate.inspect(self.p,1))
        self.src['units'][1]['part']=4
        self.assertIn('主线顺序倒置',' '.join(gate.inspect(self.p,2)))

    def test_generic_lesson_or_only_a_hook(self):
        self.p['draft'][1]['text']='今天讲装修行业的常见风险。'
        self.assertIn('对应原句',' '.join(gate.inspect(self.p,2)))
        self.p['draft']=self.p['draft'][:1]
        self.assertIn('缺完整自有稿',' '.join(gate.inspect(self.p,2)))

    def test_goalposts_and_missing_units(self):
        self.src['units'][1]['role']='other'
        self.src['units'].pop()
        self.assertIn('未覆盖原作结尾',' '.join(gate.inspect(self.p,2)))
        self.assertIn('主对标缺',' '.join(gate.inspect(self.p,2)))

    def test_missing_score_and_plagiarism(self):
        self.p['scores'].pop('时效性')
        self.p['draft'][1]['text']=self.src['lines'][1]['text']
        issues=' '.join(gate.inspect(self.p,3))
        self.assertIn('时效性',issues)
        self.assertIn('十字符',issues)

    def test_cannot_reuse_a_pass_for_different_version(self):
        r=records(self.p)
        r[2]['decision']='reject'
        self.assertTrue(gate.assess(self.p,r,3))
        r=records(self.p)
        self.p['item']['titles'][0]['text']='改过的题目'
        self.assertIn('版本',' '.join(gate.assess(self.p,r,3)))

    def test_gate_requires_independent_review(self):
        r=records(self.p)
        for record in r.values():
            for check in record['checks'].values():
                check['why']='每条都没有问题'
        self.assertIn('重复',' '.join(gate.assess(self.p,r,3)))

    def test_sequential_files_and_readback(self):
        with tempfile.TemporaryDirectory() as folder:
            f=Path(folder)/'article.json'
            f.write_text(json.dumps(self.p),encoding='utf-8')
            rs=records(self.p)
            for i,r in rs.items():
                f.with_suffix(f'.review{i}.json').write_text(json.dumps(r),encoding='utf-8')
            def run(step):
                result=subprocess.run([sys.executable,'-B',str(SCRIPTS/'check_transfer.py'),str(f),
                                       '--round',str(step)],capture_output=True)
                self.assertNotIn('空房'.encode(),result.stdout)
                self.assertFalse(result.stderr)
                return result.returncode
            self.assertNotEqual(run(3),0)
            for step in (1,2,3):
                self.assertEqual(run(step),0)
            out=json.loads(f.with_suffix('.pass3.json').read_text(encoding='utf8'))
            self.assertTrue(out['complete'])
            self.assertEqual(out['benchmarkReview']['cardKey'],gate.card_key(self.p['item']))
            rs[1]['decision']='reject'
            f.with_suffix('.review1.json').write_text(json.dumps(rs[1]),encoding='utf-8')
            self.assertNotEqual(run(3),0)
