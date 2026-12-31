"""Synthetic local clips, no provider, real decode and byte checks."""
import hashlib,json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/'scripts'/'check_media_delivery.py'
@unittest.skipUnless(shutil.which('ffprobe') and shutil.which('ffmpeg'),'FFmpeg not installed')
class DeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.p=Path(cls.tmp.name)/'synthetic.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:s=64x96:r=24:d=1','-f','lavfi','-i','anullsrc=r=48000:cl=mono','-t','1','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart','-y',str(cls.p)],check=True)
        cls.raw=cls.p.read_bytes()
        cls.hash=hashlib.sha256(cls.raw).hexdigest()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def invoke(self,p=None,sha=None,size=None,extra=()):
        args=[sys.executable,str(CLI),str(p or self.p),'--expected-sha256',sha or self.hash,'--expected-bytes',str(len(self.raw) if size is None else size),'--expected-width','64','--expected-height','96','--expected-duration','1','--require-audio',*extra]
        result=subprocess.run(args,capture_output=True,text=True,timeout=15)
        try:return result.returncode,json.loads(result.stdout)
        except json.JSONDecodeError:self.fail('Expected structured result from local verifier, got '+result.stderr[:300])
    def test_same_bytes_and_full_decode(self):
        code,r=self.invoke()
        self.assertEqual(code,0)
        self.assertEqual(r['status'],'FILE_VERIFIED_NOT_CONTENT_APPROVED')
        self.assertTrue(r['decode_pass'])
    def test_wrong_hash(self):
        code,r=self.invoke(sha='0'*64)
        self.assertNotEqual(code,0);self.assertIn('HASH_MISMATCH',r['errors'])
    def test_wrong_length(self):
        code,r=self.invoke(size=len(self.raw)+1)
        self.assertNotEqual(code,0);self.assertIn('SIZE_MISMATCH',r['errors'])
    def test_matching_hash_not_sufficient_for_media(self):
        p=Path(self.tmp.name)/'text.mp4';p.write_bytes(b'not a video')
        code,r=self.invoke(p,hashlib.sha256(p.read_bytes()).hexdigest(),len(p.read_bytes()))
        self.assertNotEqual(code,0);self.assertIn('PROBE_FAILED',r['errors'])
    def test_wrong_geometry(self):
        code,r=self.invoke(extra=('--expected-width','65'))
        self.assertNotEqual(code,0);self.assertIn('WIDTH_MISMATCH',r['errors'])
    def test_wrong_duration(self):
        code,r=self.invoke(extra=('--expected-duration','2'))
        self.assertNotEqual(code,0);self.assertIn('DURATION_MISMATCH',r['errors'])
    def test_missing_audio(self):
        p=Path(self.tmp.name)/'noaudio.mp4'
        subprocess.run(['ffmpeg','-v','error','-i',str(self.p),'-an','-c:v','copy','-y',str(p)],check=True)
        b=p.read_bytes();code,r=self.invoke(p,hashlib.sha256(b).hexdigest(),len(b))
        self.assertNotEqual(code,0);self.assertIn('AUDIO_MISSING',r['errors'])
    def test_truncated_bytes_cannot_pass_even_with_matching_hash(self):
        p=Path(self.tmp.name)/'truncated.mp4'
        b=self.raw[:-180];p.write_bytes(b)
        code,r=self.invoke(p,hashlib.sha256(b).hexdigest(),len(b))
        self.assertNotEqual(code,0);self.assertFalse(r['decode_pass'])
        self.assertTrue(set(r['errors']) & {'PROBE_FAILED','DECODE_FAILED','DURATION_MISMATCH','PACKET_COUNT_MISMATCH'},r)
    def test_missing_file(self):
        code,r=self.invoke(Path(self.tmp.name)/'missing.mp4')
        self.assertNotEqual(code,0);self.assertIn('FILE_NOT_READABLE',r['errors'])
if __name__=='__main__':unittest.main()
