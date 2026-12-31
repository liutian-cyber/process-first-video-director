#!/usr/bin/env python3
"""Check one story design, its exact approved revision, and the declared review of a delivered edit."""
from pathlib import Path
import argparse,hashlib,json,re,subprocess,sys
import validate_director as v
from validate_record import number,release_required

def rows(a):
    checks={t['shot_id']:t for t in a['director']['shot_checks']}
    return [(s,b,checks[s['id']]) for s,b in zip([s for c in a['clips'] for s in c['shots']],a['storyboard']['shots'])]

def fingerprint(a):
    # No identity data or message contents needed in the design or approval.
    data={k:a.get(k) for k in ('record_id','problem','claims','evidence','format','storyboard','clips')}
    data['director']={k:a['director'].get(k) for k in ('story','anchors','shot_checks','audio','mobile')}
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def present(s):
    return v.present(s) and s.strip().lower() not in ('...','…','-','?','待补','同上','unknown','placeholder')

def window(a,d):
    return isinstance(a,list) and len(a)==2 and all(number(x) for x in a) and 0<=a[0]<a[1]<=d+.001

def inspect(a,phase,media,check_file):
    review=phase=='review' or release_required(a) or a.get('stage')=='reviewed'
    if review: phase='review'
    e,_=v.validate(a,review)
    if e:return e
    def need(ok,msg):
        if not ok:e.append(msg)
        return ok
    def fields(x,keys,label):
        for key in keys.split():need(present(x.get(key)),label+': '+key)
    board=a.get('storyboard')
    if not need(isinstance(board,dict),'缺主体信息、完整故事与分镜 storyboard'):return e
    fields(board,'title message goal obstacle decision narrative reveal payoff if_removed method','主体与故事')
    need(board.get('mode') in ('dialogue','voiceover','silent'),'须明确对白、旁白或无对白')
    scenes=board.get('scenes')
    if not need(isinstance(scenes,dict) and bool(scenes),'需要场景表'):return e
    for key,sc in scenes.items():
        fields(sc,'place time light props continuity',key)
    d=a['director']
    people={x['id'] for x in d['anchors'] if x['kind']=='person'}
    allshots=[s for c in a['clips'] for s in c['shots']]
    order=[s['id'] for s in allshots]
    if not need([b['shot_id'] for b in board['shots']]==order,'逐镜表须不重不漏、顺序一致'):return e
    need(board.get('reveal') in order,'核心信息必须落在具体镜头')
    core=board.get('core_id')
    need(any(x['id']==core and x['text']==board['message'] for x in a['claims']),'核心信息必须与指定核心主张一致')
    spoken=[]
    for s,b,c in rows(a):
        key=s['id']
        fields(s,'action camera sound',key)
        fields(b,'role scene expression delivery transition mode',key)
        need(b['scene'] in scenes,key+': 场景不存在')
        cast=b['cast']
        need(isinstance(cast,list) and len(set(cast))==len(cast) and set(cast)==people.intersection(c['anchor_ids']),key+': 人物和出镜表不一致')
        for lang in ['zh','en']:
            need(s['caption_'+lang].strip()==s['voice_'+lang].strip(),key+': '+lang+' 字幕与稿件不一致，须复核原意')
        if key==board.get('reveal'):need(core in s['claim_ids'],key+': 核心镜头要指向这条片要表达的内容')
        if not c['speech']:
            need(b['mode']=='insert' and b['speaker']=='',key+': 无对白插镜不能指定说话人')
            continue
        spoken.append((s,b,c))
        lang=c['speech']['lang']
        line=s['voice_'+lang].strip()
        need(present(line) and not re.search(r'[。！？!?](?![。！？!?])\s*[^”’」』]',line) and not re.search(r'(?<!\.)\.(?![.\d])\s*[^\d\s”’」』]',line) and '\n' not in line,key+': 一镜只留一句')
        need(b['mode']==board['mode'] and board['mode']!='silent',key+': 不得以旁白顶替人物对白')
        if b['mode']=='dialogue':
            need(b.get('framing')=='face',key+': 人物对白不能放在物件特写')
            need(b['speaker'] in cast and b['speaker'] in people,key+': 说话人必须在画面内')
            need(b.get('mouth_visible') is True and b.get('others_quiet') is True,key+': 人物需露脸开口，其他人只作反应')
        else:need(b['speaker']=='narrator',key+': 旁白必须明确标记')
        need(c['speech']['start_s']-s['start_s']>=.15 and s['end_s']-c['speech']['end_s']>=.15,key+': 重排台词，留出呼吸和停顿')
    need(bool(spoken)==(board['mode']!='silent'),'音轨方案与实际台词数量不符')
    if phase=='plan':return e
    ap=a.get('design_approval') or {}
    need(ap.get('owner_confirmed') is True and present(ap.get('ref')) and ap.get('design_id')==fingerprint(a),'设计确认缺失或版本变动，停止生成')
    if any(s['mode']=='generated' for s in allshots):
        need(a['format']['limit_basis']=='confirmed_ui' and type(d['mobile']['free_attempts']) is int,'生成能力和免费预算未确认')
    used={k for s in allshots for k in s['evidence_ids']}
    need(all(x['rights']=='cleared' for x in a['evidence'] if x['id'] in used),'使用素材须完成权利检查')
    if not review:return e
    w=a.get('viewing') or {}
    need(all(w.get(k) is True for k in ('watched_full','phone_size','silent_pass','story_payoff')) and present(w.get('review_ref')),'缺完整播放、小屏、静音和核心信息复核记录')
    duration=d['media_review']['actual_duration_s']
    need(abs(duration-a['format']['target_seconds'])<=.5,'实长偏离计划超过半秒，请核对新时长，不能硬压对白')
    if any(not c['speech'] for s,b,c in rows(a)):need(w.get('inserts_speech_free') is True,'插镜未核对是否无对白')
    if spoken:need(w.get('transcription') in ('manual','asr_and_manual'),'缺逐句实听核对，不能宣称转写通过')
    lines=w['lines']
    if not need([r['shot_id'] for r in lines]==[s['id'] for s,b,c in spoken],'逐句记录缺失、重复或乱序'):return e
    prev=prev_sub=0
    for (s,b,c),r in zip(spoken,lines):
        key=s['id'];lang=c['speech']['lang']
        need(r['mode']==b['mode'] and r['speaker']==b['speaker'],key+': 发声方式或说话人变动')
        need(r['heard']==s['voice_'+lang] and r['read']==s['caption_'+lang],key+': 实听、实读与台词不符')
        need(r.get('natural') is True and r.get('matched_action') is True,key+': 语气、动作不匹配')
        if b['mode']=='dialogue':
            need(r.get('mouth_sync') is True and r.get('others_quiet') is True,key+': 口型或串话未通过')
        t,u=r['spoken'],r['caption']
        if need(window(t,duration) and window(u,duration),key+': 实际时间越界'):
            need(t[0]>=prev and u[0]>=prev_sub and all(abs(x-y)<=.20+1e-6 for x,y in zip(t,u)),key+': 字幕时间与实录不一致或重叠')
            prev,prev_sub=t[1],u[1]
        if s['voice_zh'] and s['voice_en']:
            other='zh' if lang=='en' else 'en'
            need(r.get('translation_checked') is True and r.get('read_'+other)==s['caption_'+other],key+': 双语语义未核对')
    need(a['asset']['actual_transcript'].strip()=='\n'.join(x['heard'] for x in lines),'完整实听记录与逐句记录不一致')
    need(type(w.get('bytes')) is int and w['bytes']>0 and bool(re.fullmatch('[a-f0-9]{64}',w.get('sha256',''))),'缺少原片大小与校验值')
    if check_file:
        if not media:e.append('media: 必须提供本地原片 --media，不能用记录冒充原片')
        elif not e:
            width,height=re.split('[x×]',a['format']['resolution'].lower())
            args=[sys.executable,str(Path(__file__).with_name('check_media_delivery.py')),str(Path(media).resolve()),'--expected-sha256',w['sha256'],'--expected-bytes',str(w['bytes']),'--expected-width',width,'--expected-height',height,'--expected-duration',str(duration)]
            if spoken:args+=['--require-audio']
            p=subprocess.run(args,capture_output=True,text=True,timeout=135)
            if p.returncode!=0 or json.loads(p.stdout).get('decode_pass') is not True:e.append('media: 原件读取、信息或解码校验失败')
    return e

def check(a,phase='plan',media=None,*,check_file=True):
    try:
        if phase not in ('plan','render','review'):return ['unknown phase']
        return inspect(a,phase,media,check_file or media is not None)
    except (ValueError,KeyError,TypeError,AttributeError,OverflowError,IndexError,OSError,subprocess.SubprocessError) as ex:
        return ['invalid record / media: '+str(ex)]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('record',type=Path)
    flags=ap.add_mutually_exclusive_group()
    flags.add_argument('--render-check',action='store_true')
    flags.add_argument('--release-check',action='store_true')
    ap.add_argument('--media',type=Path)
    args=ap.parse_args()
    try:
        a=json.loads(args.record.read_text('utf8'))
        mode='review' if release_required(a,args.release_check) or a.get('stage')=='reviewed' else 'render' if args.render_check else 'plan'
        e=check(a,mode,args.media,check_file=True)
        code='HOLD' if e else dict(plan='DESIGN_ONLY',render='RENDER_RECORD_CHECKED',review='FILE_AND_DECLARATIONS_CHECKED')[mode]
        print(json.dumps(dict(status=code,errors=e,design_id=fingerprint(a) if not e else None,
            limitation='不代替本人确认、完整观看、逐句听辨、权利审核或发布授权；本工具不会生成或发布。'),ensure_ascii=False,indent=2))
        return int(bool(e))
    except (OSError,UnicodeError,ValueError,KeyError,TypeError,AttributeError,OverflowError) as ex:
        print(json.dumps({'status':'HOLD','errors':[str(ex)]}));return 1
if __name__=='__main__':raise SystemExit(main())
