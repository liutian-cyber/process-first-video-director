"""Check local original bytes and decoding. Never authenticates sender, rights, lip sync, subtitles or release."""
import argparse,hashlib,json,math,re,shutil,subprocess,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('--expected-sha256',required=True)
    p.add_argument('--expected-bytes',type=int,required=True)
    p.add_argument('--expected-width',type=int,required=True)
    p.add_argument('--expected-height',type=int,required=True)
    p.add_argument('--expected-duration',type=float,required=True)
    p.add_argument('--require-audio',action='store_true')
    p.add_argument('--timeout',type=float,default=60)
    a=p.parse_args()
    r={'status':'HOLD','errors':[],'actual':{},'decode_pass':False,
       'scope':'Local bytes, geometry, duration and complete decode only. Not content approval, rights, provenance, or publication.'}
    errors=r['errors']
    def done():
        if not errors:r['status']='FILE_VERIFIED_NOT_CONTENT_APPROVED'
        print(json.dumps(r,ensure_ascii=False,indent=2))
        return 2 if errors else 0
    if not(re.fullmatch('[0-9a-fA-F]{64}',a.expected_sha256) and a.expected_bytes>0 and a.expected_width>0 and a.expected_height>0 and math.isfinite(a.expected_duration) and a.expected_duration>0 and math.isfinite(a.timeout) and a.timeout>0):
        errors.append('INVALID_EXPECTATION');return done()
    try:
        if not a.file.is_file():raise OSError()
        h=hashlib.sha256();size=0
        with a.file.open('rb') as f:
            for b in iter(lambda:f.read(1024*1024),b''):
                size+=len(b);h.update(b)
        r['actual'].update(bytes=size,sha256=h.hexdigest())
    except OSError:errors.append('FILE_NOT_READABLE');return done()
    if size!=a.expected_bytes:errors.append('SIZE_MISMATCH')
    if h.hexdigest()!=a.expected_sha256.lower():errors.append('HASH_MISMATCH')
    if errors:return done()
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        errors.append('DECODER_UNAVAILABLE');return done()
    try:
        probe=subprocess.run(['ffprobe','-v','error','-count_packets','-show_streams','-show_format','-of','json','-i',str(a.file.resolve())],capture_output=True,text=True,timeout=a.timeout,check=True)
        j=json.loads(probe.stdout);v=next(s for s in j['streams'] if s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic'))
        audio_streams=[s for s in j['streams'] if s.get('codec_type')=='audio']
        audio=bool(audio_streams)
        duration=float(v.get('duration') or j['format']['duration'])
        if not math.isfinite(duration) or duration<=0:raise ValueError()
        r['actual'].update(width=v['width'],height=v['height'],duration_s=duration,has_audio=audio,video_codec=v.get('codec_name'),frame_rate=v.get('avg_frame_rate'))
    except (subprocess.SubprocessError,OSError,ValueError,KeyError,TypeError,StopIteration):
        errors.append('PROBE_FAILED');return done()
    if v['width']!=a.expected_width:errors.append('WIDTH_MISMATCH')
    if v['height']!=a.expected_height:errors.append('HEIGHT_MISMATCH')
    if abs(duration-a.expected_duration)>0.10:errors.append('DURATION_MISMATCH')
    if a.require_audio and not audio:errors.append('AUDIO_MISSING')
    if errors:return done()
    # MP4/MOV sample tables expose packet counts; compare the declared count to
    # the actual demuxed count so silent premature EOF cannot pass decode.
    counts=[]
    for stream in [v]+audio_streams:
        try:
            declared=int(stream['nb_frames']);actual=int(stream['nb_read_packets'])
            if declared<=0 or actual<=0:raise ValueError()
        except (KeyError,TypeError,ValueError):
            errors.append('PACKET_COUNT_UNVERIFIED')
            continue
        counts.append({'stream_index':stream['index'],'declared':declared,'read':actual})
        if actual!=declared:errors.append('PACKET_COUNT_MISMATCH')
    r['actual']['packet_counts']=counts
    if errors:return done()
    try:
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(a.file.resolve()),'-map',f"0:{v['index']}",'-map','0:a?','-f','null','-'],capture_output=True,timeout=a.timeout,check=True)
        r['decode_pass']=True
    except (subprocess.SubprocessError,OSError):errors.append('DECODE_FAILED')
    return done()
if __name__=='__main__':sys.exit(main())
