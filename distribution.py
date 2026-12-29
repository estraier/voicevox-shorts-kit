"""Only allowlisted product files enter a distribution. No recursive archive of the repo."""
from pathlib import Path
import json, re, stat, tempfile, zipfile
from workspace import ROOT, DEFAULTS, WORK, digest

PREFIX='voicevox-shorts-kit/'
def safe(rel):
    if not rel or '\\' in rel or ':' in rel or any(x in ('','.','..','.git') for x in rel.split('/')):
        raise ValueError(f'不正な相対パス {rel}')
    f=ROOT
    for part in rel.split('/'):
        f=f/part
        if f.is_symlink(): raise ValueError(f'リンクは扱えません: {rel}')
    return f

def public_files():
    doc=json.loads(safe('release.json').read_text(encoding='utf8'))
    out={'release.json':safe('release.json')}
    for rel,expected in doc['files'].items():
        if rel.split('/')[0] in (*DEFAULTS,*WORK,'release.json'):
            raise ValueError(f'作業用ファイルを公開できません: {rel}')
        p=safe(rel)
        if not p.is_file(): raise ValueError(f'配布用ファイル不足: {rel}')
        if expected and digest(p)!=expected: raise ValueError(f'原本が変更されています: {rel}。公開内容を確認してください')
        out[rel]=p
    for f in DEFAULTS:
        if 'defaults/'+f not in out: raise ValueError('原本不足: '+f)
    return out

def write(name,files,prefix=PREFIX,folders=WORK):
    dist=safe('dist')
    dist.mkdir(exist_ok=True)
    target=safe('dist/'+name)
    seen=set()
    with tempfile.TemporaryDirectory(dir=dist) as tmp:
        staging=Path(tmp)/'archive.zip'
        with zipfile.ZipFile(staging,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for rel in sorted(list(files)+[d+'/' for d in folders]):
                if rel.casefold() in seen: raise ValueError('重複名: '+rel)
                seen.add(rel.casefold())
                info=zipfile.ZipInfo(prefix+rel,(2025,1,1,0,0,0))
                info.create_system=3
                directory=rel.endswith('/')
                mode=(stat.S_IFDIR|0o755) if directory else stat.S_IFREG|(0o755 if rel.endswith('.command') else 0o644)
                info.external_attr=mode<<16
                if directory:
                    info.external_attr|=16
                    z.writestr(info,b'')
                else:
                    src=files[rel]
                    if isinstance(src,bytes): z.writestr(info,src,compress_type=zipfile.ZIP_DEFLATED)
                    else:
                        import shutil
                        info.compress_type=zipfile.ZIP_DEFLATED
                        info.file_size=src.stat().st_size
                        with src.open('rb') as fi,z.open(info,'w') as fo: shutil.copyfileobj(fi,fo)
        with zipfile.ZipFile(staging) as z:
            if z.testzip(): raise ValueError('ZIPの検査に失敗しました')
        staging.replace(target)
    print(f'{target}  ({target.stat().st_size:,} bytes)')
    return target
