"""Project lifecycle. All paths are relative to the installation."""
from pathlib import Path
import csv, json, os, shutil, struct, subprocess, hashlib

ROOT=Path(__file__).resolve().parent
DEFAULTS=('story.md','breaks.txt','project.json','config.json','tuning.json','PROJECT_STATUS.md')
WORK=('images','materials','audio','cache','output','dist')
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def initialize():
    for name in (*DEFAULTS,*WORK):
        p=ROOT/name
        if p.is_symlink(): raise ValueError(f'作業用リンクを使えません: {name}')
    for name in DEFAULTS:
        if not (ROOT/name).exists(): shutil.copyfile(ROOT/'defaults'/name,ROOT/name)
    for name in WORK: (ROOT/name).mkdir(exist_ok=True)

def tools():
    for p in ('/opt/homebrew/bin','/usr/local/bin','/opt/homebrew/opt/ffmpeg-full/bin','/usr/local/opt/ffmpeg-full/bin'):
        os.environ['PATH']+=os.pathsep+p

def png(path):
    with path.open('rb') as f: data=f.read(24)
    if data[:8]!=b'\x89PNG\r\n\x1a\n' or len(data)<24 or data[12:16]!=b'IHDR':
        raise ValueError(f'PNGではありません: {path}')
    return struct.unpack('>II',data[16:24])

def draft_names(folder):
    file=folder/'drafts.json'
    items=json.loads(file.read_text()) if file.is_file() else {}
    return [p.name for p in folder.glob('*.png') if items.get(p.name)==digest(p)]

def report(out,rows,end,filename):
    with (out/filename).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['シーン','開始秒','終了秒','秒数','発言数'])
        for index,(n,start,count) in enumerate(rows):
            stop=rows[index+1][1] if index+1<len(rows) else end
            w.writerow([n,round(start,3),round(stop,3),round(stop-start,3),count])

def describe(out,scenes):
    info=json.loads((ROOT/'project.json').read_text(encoding='utf8'))
    if not isinstance(info,dict): raise ValueError('project.json はJSONオブジェクトにしてください')
    credits=[f'VOICEVOX:{name}' for name in dict.fromkeys(line.who for _,ls in scenes for line in ls)]
    text='\n'.join([info.get('title',''),info.get('description',''),'',
        *info.get('sources',[]),'',*credits,*info.get('extra_credits',[])])
    (out/'description.txt').write_text(text.strip()+'\n',encoding='utf8')
