"""Private handoff. Never use this archive as a public release."""
import sys,argparse,datetime,re,json
from workspace import ROOT,DEFAULTS,initialize,draft_names
from distribution import safe,public_files,write
from speech import parse_story

def package(materials=False):
    initialize()
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    if materials:
        files={}
        for p in safe('materials').rglob('*'):
            rel=p.relative_to(ROOT)
            if any(n.startswith('.') for n in rel.parts): continue
            if p.is_symlink(): raise ValueError(f'リンクは扱えません: {rel}')
            if p.is_file(): files[str(rel)]=safe(str(rel))
        if not files: raise ValueError('materials/ に対象ファイルがありません')
        return write(f'materials-{stamp}.zip',files,folders=())
    files=public_files()
    files.update({n:safe(n) for n in DEFAULTS})
    for n in ['audio/music.wav','images/drafts.json']:
        if safe(n).is_file(): files[n]=safe(n)
    for p in safe('images').glob('*.png'):
        if re.fullmatch(r'[0-9]{2,}\.png',p.name): files['images/'+p.name]=safe('images/'+p.name)
    msg=['# 非公開の制作途中データ','START_HERE.md と PROJECT_STATUS.md を読み、実ファイルと突き合わせて再開。','素材原本・動画・キャッシュは別管理。']
    try:
        scenes=parse_story(safe('story.md'))
        drafts=draft_names(safe('images'))
        for n,ls in scenes:
            name=f'{n:02d}.png'
            state='仮画像' if name in drafts else ('画像あり・承認状況は要照合' if 'images/'+name in files else '画像なし')
            msg.append(f'- {n}（{len(ls)}発言） {state}')
    except ValueError as exc: msg.append('脚本等の検証は未完了。確認事項 '+str(exc))
    files['HANDOFF.md']=('\n'.join(msg)+'\n').encode()
    return write(f'project-{stamp}.zip',files)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--materials',action='store_true',help='素材だけを別の非公開ZIPへ')
    try: package(parser.parse_args().materials)
    except (OSError,ValueError,KeyError) as exc: sys.exit('引き継ぎ中止: '+str(exc))
