"""Check the local installation without installing software."""
import sys,platform,shutil,subprocess,json,argparse,tempfile
if sys.version_info<(3,9): sys.exit("Python 3.9 以上を用意してください。docs/MAC_SETUP.md を参照")
import workspace as w,generate as g
from distribution import public_files

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--offline',action='store_true',help='VOICEVOXとの通信を省略')
    args=parser.parse_args()
    print(platform.system(),platform.machine(),'Python',platform.python_version(),sys.executable)
    w.tools()
    w.initialize()
    errors=[]
    def test(label,fn):
        try: print('OK',label,fn() or '')
        except Exception as e:
            print('要確認',label,str(e))
            errors.append(label)
    def files():
        public_files()
        for d in ('output','cache','dist'):
            with tempfile.TemporaryFile(dir=w.ROOT/d): pass
        g.parse_story(w.ROOT/'story.md')
        for f in ('config','project','tuning'): json.loads((w.ROOT/(f+'.json')).read_text(encoding='utf8'))
    def codecs():
        exe=shutil.which('ffmpeg')
        if not exe: raise ValueError('brew install ffmpeg-full')
        data=subprocess.check_output([exe,'-hide_banner','-encoders'],text=True)
        for c in ('libx264','aac'):
            if ' '+c+' ' not in data: raise ValueError(c+' が必要です')
        return exe
    def voices():
        cfg=json.loads((w.ROOT/'config.json').read_text(encoding='utf8'))
        ids=g.voice_catalog(cfg)
        for name,i in cfg["speakers"].items():
            if name not in ids.get(i,''): raise ValueError(f'{name} ID {i} を python3 generate.py --voices で確認')
        return g.api(cfg,'/version')
    test('配布原本・脚本・書込先',files)
    test('動画と音声',codecs)
    test('字幕',lambda:' '.join(g.select_subtitle_ffmpeg()))
    if not args.offline: test('VOICEVOX 起動・話者',voices)
    if errors: sys.exit('docs/MAC_SETUP.md と docs/TROUBLESHOOTING.md を確認してください。')
    print('次は 02-Sample.command で試写。' if not args.offline else 'オフライン検査完了。VOICEVOX は未確認です。')
if __name__=='__main__': main()
