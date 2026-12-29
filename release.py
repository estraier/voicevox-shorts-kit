"""Create a clean public ZIP without touching the live project."""
import sys
sys.dont_write_bytecode=True
from distribution import DEFAULTS,public_files,write

def release():
    files=public_files()
    files.update({f:files['defaults/'+f] for f in DEFAULTS})
    return write('voicevox-shorts-kit.zip',files)
if __name__=='__main__':
    try: release()
    except (OSError,ValueError,KeyError) as exc: sys.exit('配布中止: '+str(exc))
