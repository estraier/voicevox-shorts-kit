"""Dry run by default. Move project files outside the Git working directory."""
import sys
sys.dont_write_bytecode=True
import argparse,tempfile,shutil
from pathlib import Path
from distribution import safe, public_files
from workspace import ROOT, DEFAULTS, WORK, initialize

def changes():
    public_files()
    paths=[]
    for name in DEFAULTS:
        p=safe(name)
        if p.exists() and p.read_bytes()!=(ROOT/'defaults'/name).read_bytes(): paths.append(p)
    for name in (*WORK,'__pycache__','tests/__pycache__','tests/.DS_Store','.DS_Store','HANDOFF.md'):
        p=safe(name)
        if p.exists() and (not p.is_dir() or any(p.iterdir())): paths.append(p)
    return paths

def reset(apply=False):
    items=changes()
    print('退避対象（ディレクトリは中身すべて）')
    for f in items: print('  '+str(f.relative_to(ROOT)))
    if not items: print('退避対象はありません。')
    if not apply:
        print('確認のみ。実行は python3 reset.py --apply')
        return
    if items:
        backup=Path(tempfile.mkdtemp(prefix='shorts-kit-backup-',dir=ROOT.parent))
        print('退避先:',backup,flush=True)
        moved=[]
        try:
            for p in items:
                dest=backup/p.relative_to(ROOT)
                dest.parent.mkdir(exist_ok=True,parents=True)
                p.rename(dest)
                moved.append((p,dest))
        except OSError:
            for p,dest in reversed(moved): dest.rename(p)
            raise
    initialize()
    print('初期化しました。管理外ファイル、配布原本、Git履歴は変更していません。')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true',help='退避後に初期化する')
    try: reset(parser.parse_args().apply)
    except (OSError,ValueError,KeyError) as exc: sys.exit('初期化中止: '+str(exc))
