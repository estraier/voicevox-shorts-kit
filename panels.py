"""9:16 scene cards and speech balloons using local FFmpeg/libass."""
from pathlib import Path
import subprocess,shutil,tempfile,math,hashlib,functools
from workspace import ROOT,png
from subtitles import ass_text,NO_START,NO_END
CAST=ROOT/'assets/cast.png'
class SubtitleBurnError(RuntimeError):
    """A video/subtitle dependency error, independent of VOICEVOX."""

def available_subtitle_filter(ffmpeg):
    """Return a usable libass filter name, or None."""
    try:
        result=subprocess.run([ffmpeg,"-hide_banner","-filters"],
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              text=True,check=False,timeout=20)
    except (OSError,subprocess.TimeoutExpired):
        return None
    if result.returncode:
        return None
    filters=set()
    for line in result.stdout.splitlines():
        fields=line.split()
        if len(fields)>=3 and fields[2]=="V->V":
            filters.add(fields[1])
    for name in ("ass","subtitles"):
        if name in filters:
            return name
    return None

def homebrew_full_ffmpeg():
    """Locate the installed keg-only formula without changing PATH or installing."""
    brew=shutil.which("brew")
    if not brew:
        return None
    try:
        result=subprocess.run([brew,"--prefix","ffmpeg-full"],
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                              text=True,check=False,timeout=20)
    except (OSError,subprocess.TimeoutExpired):
        return None
    prefix=result.stdout.strip()
    if result.returncode==0 and prefix and Path(prefix).is_absolute():
        return shutil.which(str(Path(prefix)/"bin"/"ffmpeg"))
    return None

def select_subtitle_ffmpeg():
    """Prefer PATH's FFmpeg, then an installed Homebrew ffmpeg-full."""
    ffmpeg=shutil.which("ffmpeg")
    if ffmpeg:
        name=available_subtitle_filter(ffmpeg)
        if name:
            return ffmpeg,name
    full=homebrew_full_ffmpeg()
    if full and full!=ffmpeg:
        name=available_subtitle_filter(full)
        if name:
            return full,name
    checked=", ".join(dict.fromkeys(p for p in (ffmpeg,full) if p)) or "なし"
    raise SubtitleBurnError(
        f"libass対応のFFmpegが見つかりません（確認した実行ファイル: {checked}）。\n"
        "macOS / Homebrewの場合: brew install ffmpeg-full\n"
        "インストール後、同じコマンドを再実行してください。\n"
        "VOICEVOXの再起動や音声・動画の再生成は不要です。")

select_subtitle_ffmpeg=functools.lru_cache(None)(select_subtitle_ffmpeg)
BG='0x081d19'
HEADER="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S,Hiragino Sans,48,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
def event(x,y,color,body,tag,level=1):
    return (f'Dialogue: {level},0:00:00.00,0:00:01.00,S,,0,0,0,,'
            +r'{\pos('+f'{x},{y}'+r')\c&H'+bytes.fromhex(color)[::-1].hex()+'&'+tag+'}'+body+'\n')
def label(x,y,text,size,color='FFF6E2',align=5):
    return event(x,y,color,ass_text([text]),fr'\an{align}\fs{size}')
def draw(x,y,color,path):
    return event(x,y,color,path,r'\an7\p1',0)
def render(target,layers,events):
    ff,flt=select_subtitle_ffmpeg()
    cmd=[ff,'-v','error','-filter_complex_threads','1','-f','lavfi','-i',f'color=c={BG}:s=1080x1920:r=30']
    graph='[0:v]format=rgb24[v0];'
    for i,(src,filters,x,y) in enumerate(layers,1):
        cmd+=['-i',str(src.resolve())]
        graph+=f'[{i}:v]format=rgba,{filters}[i{i}];[v{i-1}][i{i}]overlay={x}:{y}:format=rgb[v{i}];'
    graph+=f'[v{len(layers)}]{flt}=filename=card.ass,format=rgb24[out]'
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        d=Path(tmp)
        (d/'card.ass').write_text(HEADER+events,encoding='utf8')
        subprocess.run(cmd+['-filter_complex',graph,'-map','[out]','-frames:v','1','-threads','1','card.png'],cwd=d,check=True)
        (d/'card.png').replace(target)
def card(target,lines,photo=None,title=True):
    if not 1<=len(lines)<=3 or any(not s.strip() or len(s)>12 for s in lines): raise ValueError('タイトルは1〜3行、各12文字以内')
    layers=[]
    if photo: layers.append((photo,'scale=1080:900:force_original_aspect_ratio=increase,crop=1080:900',0,0))
    if title: layers.append((CAST,'scale=870:-1',95,1200))
    top=1000 if photo else 780
    e=draw(90,top-65,'FFC275','m 0 0 l 110 0 110 10 0 10') if not photo else ''
    size=min(122,990//max(map(len,lines)),(70 if len(lines)==3 else 86) if photo else 122)
    for i,s in enumerate(lines):
        e+=label(78,top+i*(size+16),s,size,'FFCE83' if i else 'FFF6E2',4)
    render(target,layers,e)
def fit(text):
    for size in range(48,27,-1):
        width=510*10//(size*9)
        lines=[]
        for part in text.split('|'):
            while len(part)>width:
                n=math.ceil(len(part)/math.ceil(len(part)/width))
                while n>1 and (part[n] in NO_START or part[n-1] in NO_END): n-=1
                lines.append(part[:n]);part=part[n:]
            lines.append(part)
        if (size+5)*len(lines)<=272: return lines,size
    raise ValueError('吹き出しが長すぎます。発言を分割してください。'+text[:15])
def panel(source,who,text,cache):
    left=who=='ずんだもん'
    key=hashlib.sha256(Path(__file__).read_bytes()+source.read_bytes()+CAST.read_bytes()+(who+text).encode()).hexdigest()
    target=cache/(key+'.png')
    if target.is_file(): return target
    lines,size=fit(text)
    h=max(130,(size+5)*len(lines)+50)
    x,y=(339 if left else 87),1519-h//2
    color='E4FFBF' if left else 'FFE0ED'
    box=f'm 40 0 l 544 0 b 568 0 584 16 584 40 l 584 {h-40} b 584 {h-16} 568 {h} 544 {h} l 40 {h} b 16 {h} 0 {h-16} 0 {h-40} l 0 40 b 0 16 16 0 40 0'
    e=draw(x,y,color,box)+draw(306 if left else 666,1507,color,'m 0 22 l 39 0 39 40' if left else 'm 0 0 l 80 22 0 40')
    for j,line in enumerate(lines): e+=label(x+31,1519+round((j-(len(lines)-1)/2)*(size+5)),line,size,'112822',4)
    actor=(CAST,'crop=595:814:55:17,scale=252:345',33,1347) if left else (CAST,'crop=746:778:993:74,scale=282:294',765,1382)
    render(target,[(source,'scale=1080:1920',0,0),actor],e)
    return target
