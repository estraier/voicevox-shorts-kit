"""Create images/00.png using the supplied cast and an optional photo."""
import argparse,sys,subprocess
from pathlib import Path
import workspace as w
from panels import card

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('lines',nargs='+')
    p.add_argument('--photo',type=Path)
    p.add_argument('--force',action='store_true')
    args=p.parse_args()
    w.initialize()
    w.tools()
    target=w.ROOT/'images/00.png'
    if target.is_symlink() or (target.exists() and not args.force):p.error('既存タイトルを上書きする場合は --force')
    if args.photo and (not args.photo.is_file() or args.photo.suffix.lower() not in ('.jpg','.jpeg','.png')):p.error('写真はJPEGまたはPNGで指定してください')
    card(target,args.lines,args.photo)
    print(target)
if __name__=='__main__':
    try: main()
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as e:sys.exit(str(e))
