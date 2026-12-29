"""Remove only regenerable sample output. Never follow user-created links."""
import sys
sys.dont_write_bytecode=True
import argparse,shutil
from distribution import safe
from workspace import ROOT

def clean(apply):
    targets=[safe('output/sample'),safe('output/samples')]
    for p in targets:
        if p.exists() and (not p.is_dir() or (p/'.git').exists()):
            raise ValueError(f'見本出力フォルダではありません {p}')
    found=[p for p in targets if p.exists()]
    if not found:
        print('見本の生成物はありません。')
        return
    for p in found:
        print('削除対象（中身すべて）',p.relative_to(ROOT))
    if not apply:
        print('確認のみ。退避せずに削除するには python3 clean.py --apply')
        return
    for p in found: shutil.rmtree(p)
    print('見本の生成物を削除しました。')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    try: clean(parser.parse_args().apply)
    except (OSError,ValueError) as ex: sys.exit(str(ex))
