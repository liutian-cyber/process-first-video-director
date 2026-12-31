"""Fictional records only. No asserted real-world approval, footage or distribution."""
import sys,unittest,copy,json,tempfile,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import story_gate as g
from validate_director import REVIEW_GATES

def plan():
    return json.loads((ROOT/'examples/story-dumplings.json').read_text(encoding='utf8'))

def signed():
    a=plan()
    a['format']['limit_basis']='confirmed_ui'
    a['director']['mobile'].update(ui_ref='synthetic fixture',free_attempts=9, observed_at='2026-01-01T10:00:00+08:00')
    a['evidence'][0]['rights']='cleared'
    a['design_approval']={'owner_confirmed':True,'ref':'synthetic approval','design_id':g.fingerprint(a)}
    return a

def reviewed():
    a=signed()
    a['stage']='reviewed'
    for x in a['review'].values():x.update(status='pass',note='synthetic')
    a['director']['media_review']={'media_ref':'synthetic fixture','actual_duration_s':22,
       'checks':[dict(gate=gate,at_s=1,note='synthetic',status='pass') for gate in REVIEW_GATES]}
    a['viewing']={'watched_full':True,'phone_size':True,'silent_pass':True,'story_payoff':True,'inserts_speech_free':True,
       'sha256':'f'*64,'bytes':4321,'transcription':'manual','review_ref':'synthetic fixture','lines':[]}
    v=a['viewing']['lines']
    for s,b,c in g.rows(a):
        if not c['speech']:continue
        start,end=c['speech']['start_s'],c['speech']['end_s']
        v.append(dict(shot_id=s['id'],mode=b['mode'],speaker=b['speaker'],heard=s['voice_zh'],read=s['caption_zh'],
            spoken=[start,end],caption=[start,end],mouth_sync=True,others_quiet=True,natural=True,matched_action=True))
    a['asset']['actual_transcript']='\n'.join(r['heard'] for r in v)
    return a

class StoryTests(unittest.TestCase):
    def test_plan(self):
        a=plan(); self.assertFalse(g.check(a,'plan'));self.assertTrue(g.check(a,'render'))
    def test_legacy_cannot_skip(self):
        a=json.loads((ROOT/'examples/director-stay-drama-demo.json').read_text())
        self.assertTrue(g.check(a,'render'))
    def test_missing_fields(self):
        for key in ['scene','cast','expression','delivery','transition','role','mode','speaker']:
            a=plan();del a['storyboard']['shots'][0][key]
            with self.subTest(key=key):self.assertTrue(g.check(a,'plan'))
    def test_missing_core(self):
        for k in ['message','narrative','if_removed','reveal','payoff','goal','obstacle','decision']:
            a=plan();a['storyboard'][k]=' '
            with self.subTest(k=k):self.assertTrue(g.check(a,'plan'))
    def test_wrong_mapping(self):
        a=plan();a['storyboard']['reveal']='nonexistent'
        self.assertTrue(g.check(a,'plan'))
    def test_missing_shot(self):
        a=plan();a['storyboard']['shots'].pop()
        self.assertTrue(g.check(a,'plan'))
    def test_false_promise(self):
        a=plan();a['clips'][0]['shots'][0]['caption_zh']='保证翻倍！'
        self.assertTrue(g.check(a,'plan'))
    def test_bad_cast_and_mode(self):
        for change in [dict(mode='voiceover'),dict(speaker='nobody'),dict(speaker='box'),dict(cast=[]),dict(mode='insert')]:
            a=plan();a['storyboard']['shots'][0].update(change)
            self.assertTrue(g.check(a,'plan'))
    def test_missing_ambient(self):
        a=plan();a['clips'][0]['shots'][0]['sound']=''
        self.assertTrue(g.check(a,'plan'))
    def test_missing_approval(self):
        a=signed();self.assertFalse(g.check(a,'render'));a['design_approval']=None
        self.assertTrue(g.check(a,'render'))
    def test_mutation_fails(self):
        a=signed();a['clips'][0]['shots'][0]['camera']='new camera';self.assertTrue(g.check(a,'render'))
    def test_speech_window(self):
        a=plan();a['director']['shot_checks'][0]['speech']['start_s']=0
        self.assertTrue(g.check(a,'plan'))
    def test_review_structure(self):
        a=reviewed();self.assertFalse(g.check(a,'review',check_file=False),g.check(a,'review',check_file=False))
        self.assertTrue(g.check(a,'review',media=ROOT/'missing-file.mp4'))
    def test_mouth_blocked(self):
        a=plan();a['storyboard']['shots'][0]['framing']='insert'
        self.assertTrue(g.check(a,'plan'))
    def test_no_media_by_default(self):
        a=reviewed()
        self.assertTrue(any('media:' in x for x in g.check(a,'review')))
    def test_silent_insert(self):
        a=reviewed();a['viewing']['inserts_speech_free']=False
        self.assertTrue(g.check(a,'review',check_file=False))
    def test_changed_mode(self):
        a=signed();a['storyboard']['mode']='voiceover'
        self.assertTrue(g.check(a,'render'))
    def test_bad_review(self):
        for change in [dict(speaker='nobody'),dict(heard='别的'),dict(read='别的'),dict(others_quiet=False),dict(mouth_sync=False),
                       dict(mode='voiceover'),dict(natural=False),dict(spoken=[500,501]),dict(caption=[2,3]),dict(matched_action=False)]:
            a=reviewed();a['viewing']['lines'][0].update(change)
            with self.subTest(change=change):self.assertTrue(g.check(a,'review',check_file=False))
    def test_no_review_upgrade(self):
        a=signed();a['stage']='reviewed';self.assertTrue(g.check(a,'plan'))
    def test_transcript(self):
        a=reviewed();a['asset']['actual_transcript']='不相关的内容'
        self.assertTrue(g.check(a,'review',check_file=False))
    def test_incomplete(self):
        a=reviewed();a['viewing']['lines'].pop()
        self.assertTrue(g.check(a,'review',check_file=False))
    def test_report_limit(self):
        a=reviewed();a['viewing']['transcription']='not_checked';self.assertTrue(g.check(a,'review',check_file=False))
    def test_cli_guard(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'synthetic.json';p.write_text(json.dumps(reviewed()))
            for cli in ['story_gate','validate_record','validate_director']:
                result=subprocess.run([sys.executable,str(ROOT/'scripts'/(cli+'.py')),str(p),'--release-check'],capture_output=True,text=True)
                self.assertNotEqual(result.returncode,0);self.assertIn('media',result.stdout)
    def test_voiceover_only(self):
        a=plan();a['storyboard']['mode']='voiceover'
        for b in a['storyboard']['shots']:
            if b['mode']=='dialogue':b.update(mode='voiceover',speaker='narrator')
        self.assertFalse(g.check(a,'plan'))

class CoreTests(unittest.TestCase):
    def test_core_not_matched(self):
        a=plan();a['storyboard']['message']='请先看含糖量。'
        self.assertTrue(g.check(a))
    def test_short_english(self):
        a=plan();b=a['clips'][0]['shots'][0];b['voice_zh']=b['caption_zh']='爸问了. 几个？'
        self.assertTrue(g.check(a))
    def test_same_text_not_enough(self):
        a=plan();a['storyboard']['core_id']='other'
        self.assertTrue(g.check(a))
    def test_decimal_allowed(self):
        a=plan();b=a['clips'][0]['shots'][0];b['voice_zh']=b['caption_zh']='还差2.5元？'
        self.assertFalse(g.check(a))
    def test_time_disagrees(self):
        a=reviewed();a['director']['media_review']['actual_duration_s']=50
        self.assertTrue(g.check(a,'review',check_file=False))
    def test_listener(self):
        a=plan();a['storyboard']['shots'][0]['others_quiet']=False
        self.assertTrue(g.check(a))
