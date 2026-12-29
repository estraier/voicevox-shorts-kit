"""Build a vertical dialogue Short on macOS with local VOICEVOX and FFmpeg."""
import argparse,json,sys,subprocess,wave,tempfile,math,shutil
from pathlib import Path
import workspace as w
from workspace import ROOT
from panels import panel,fit,card,select_subtitle_ffmpeg
from speech import parse_story,plan,voice_catalog,api,read_wav,write_wav,synth,require_number,RATE
from subtitles import sentences,render_srt,make_cues,timing_weight

def save(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def mux(tmp,files,frames,pcm,music,out,volume):
    listing=tmp/'slides.ffconcat'
    entries=[]
    for i,(src,n) in enumerate(zip(files,frames)):
        (tmp/f'{i}.png').symlink_to(src.resolve())
        still=f"file '{i}.png'\noption framerate 30\n"
        entries.append(still+f'duration {n/30:.9f}\n')
    listing.write_text(''.join(entries)+still)
    length=sum(frames)/30
    args=['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',str(listing)]
    graph=[]
    if music:
        with wave.open(str(music),'rb') as track:
            span=track.getnframes()/track.getframerate()
        if span<2: raise ValueError('音楽は2秒以上のPCM WAVを指定してください')
        prev='1:a'
        if music == ROOT/'assets/music.wav':
            # This arrangement is cut on the beat for seamless repetition.
            count=1
            args+=['-stream_loop','-1','-i',str(music)]
        else:
            count=max(1,math.ceil((length-1)/(span-1)))
            for i in range(1,count+1):
                args+=['-i',str(music)]
                if i>1:
                    graph.append(f'[{prev}][{i}:a]acrossfade=d=1:c1=qsin:c2=qsin[b{i}]')
                    prev=f'b{i}'
        graph.append(f'[{prev}]apad,atrim=duration={length},afade=t=in:st=0:d=0.025,volume={volume},afade=t=out:st={max(0,length-1.4)}:d=1.4[m]')
    else: count=0
    audio='m'
    if pcm:
        wav=tmp/'voice.wav'
        write_wav(wav,pcm)
        args+=['-i',str(wav)]
        graph.append(f'[{count+1}:a]aresample=48000,aformat=channel_layouts=stereo[dialog]')
        graph.append(('[dialog][m]amix=inputs=2:duration=first:normalize=0,' if music else '[dialog]')+'alimiter=limit=0.96:latency=1[a]')
        audio='a'
    args+=['-filter_complex',';'.join(graph),'-map','0:v:0','-map',f'[{audio}]','-vf','fps=30:start_time=0,setpts=N/(30*TB),format=yuv420p','-t',str(length),'-c:v','libx264','-preset','veryfast','-threads','6','-crf','19','-bf','0','-g','30','-c:a','aac','-ar','48000','-b:a','192k','-movflags','+faststart',str(tmp/'render.mp4')]
    subprocess.run(args,check=True)
    (tmp/'render.mp4').replace(out)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group()
    for opt in ['voices','check','plan','estimate','music-only','draft']:
        modes.add_argument('--'+opt,action='store_true')
    parser.add_argument('--sample',action='store_true')
    parser.add_argument('--scene',type=int)
    parser.add_argument('--no-music',action='store_true')
    a=parser.parse_args()
    if a.music_only and a.no_music: parser.error('音楽のみと音楽なしは併用できません')
    if a.sample and a.draft: parser.error('見本の原本は変更できません')
    w.tools()
    w.initialize()
    project=ROOT/'examples' if a.sample else ROOT
    settings=ROOT/'defaults' if a.sample else ROOT
    out=ROOT/'output'
    cache=ROOT/'cache'
    if a.sample:
        out=out/'sample'
        cache=out/'cache'
    if a.scene is not None: out=out/f'scene-{a.scene:02d}'
    cfg=load(settings/'config.json')
    if a.voices:
        for k,v in voice_catalog(cfg).items(): print(k,v)
        return
    scenes=parse_story(project/'story.md')
    if a.scene is not None:
        scenes=[s for s in scenes if s[0]==a.scene]
        if not scenes: parser.error('指定したシーンがありません')
    tuning=load(settings/'tuning.json')
    breaks={s.replace('|',''):s for s in (settings/'breaks.txt').read_text(encoding='utf8').splitlines() if s}
    folder=project/'images'
    inputs=([0] if a.scene is None else [])+[n for n,_ in scenes]
    title=round(30*require_number(cfg['title_seconds'],0.1,30,'title_seconds')) if not a.scene else 0
    lead=round(30*require_number(cfg['scene_lead_seconds'],0,3,'scene_lead_seconds'))
    gap=round(15*require_number(cfg['speaker_change_pause_seconds'],0,4,'speaker_change_pause_seconds'))
    pause=require_number(cfg['sentence_pause_seconds'],0,2,'sentence_pause_seconds')
    music=project/'audio/music.wav'
    if not music.exists(): music=ROOT/'assets/music.wav'
    if a.no_music: music=None
    if a.draft:
        reg=folder/'drafts.json'
        drafts=load(reg) if reg.exists() else {}
        for i in inputs:
            f=folder/f'{i:02d}.png'
            if f.exists(): continue
            card(f,['仮タイトル'] if not i else ['仮画像',f'SCENE {i:02d}'],title=not i)
            drafts[f.name]=w.digest(f)
            save(reg,drafts)
        print('不足分のみ仮画像を作成しました。')
        return
    items=[]
    for n,lines in scenes:
        for j,l in enumerate(lines):
            if l.who not in ('ずんだもん','四国めたん'): raise ValueError('話者名を確認してください '+l.who)
            fit(breaks.get(l.text,l.text))
            p=plan(l,cfg,tuning)
            items.append((l,p,gap if j else lead,gap if j+1<len(lines) else lead))
    if a.estimate:
        total=title/30+sum((before+after)/30+timing_weight(p['spoken'],{})/(6.6*p['params']['speedScale'])+pause*(len(sentences(l.text))-1) for l,p,before,after in items)
        print(f'概算 {total:.1f}秒。実測は音声生成時に確認。', '180秒超の見込み' if total>180 else '')
        return
    out.mkdir(parents=True,exist_ok=True)
    if a.plan:
        save(out/'plan.json',[dict(key=l.key,who=l.who,text=l.text,**p) for l,p,_,_ in items])
        print(out/'plan.json')
        return
    select_subtitle_ffmpeg()
    drafts=w.draft_names(folder)
    for n in inputs:
        f=folder/f'{n:02d}.png'
        if not f.is_file(): raise ValueError(f'{f} がありません。仮置きは --draft')
        if f.name in drafts: print('注意 仮画像',f.name)
        if w.png(f)!=(1080,1920): raise ValueError(f'{f.name} は1080×1920のPNGにしてください')
        if a.check: subprocess.run(['ffmpeg','-v','error','-xerror','-i',f,'-frames:v','1','-f','null','-'],check=True)
    print(len(scenes),'シーン、',len(items),'発言')
    if a.check: return
    cache.mkdir(parents=True,exist_ok=True)
    if not a.music_only:
        ids=voice_catalog(cfg)
        version=api(cfg,'/version')
        for l,p,_,_ in items:
            if l.who not in ids.get(p['speaker'],''): raise ValueError('音声IDを --voices で確認 '+l.who)
    frames=[title] if title else []
    files=[folder/'00.png'] if title else []
    pcm=bytearray(1600*title) if not a.music_only else bytearray()
    captions=[]
    times=[]
    for l,p,before,after in items:
        n=l.scene
        if l.turn==1:
            print('シーン',n,flush=True)
            times.append((n,sum(frames)/30,sum(s.scene==n for s,_,_,_ in items)))
        files.append(panel(folder/f'{n:02d}.png',l.who,breaks.get(l.text,l.text),cache))
        if a.music_only:
            frames.append(round(30*max(2.2,len(l.text)/6.4+0.45)))
            continue
        pcm.extend(bytes(1600*before))
        texts,words=sentences(l.text),sentences(p['spoken'])
        if len(texts)!=len(words) or p['accent_edits'] or p['mora_edits']: texts,words=[l.text],[p['spoken']]
        for k,(text,word) in enumerate(zip(texts,words)):
            if k: pcm.extend(bytes(2*round(RATE*pause)))
            start=len(pcm)/48000
            pcm.extend(read_wav(synth(dict(p,spoken=word),cfg,version,cache)))
            captions.append(dict(scene=n,turn=l.turn,who=l.who,text=text,start=start,end=len(pcm)/48000))
        pcm.extend(bytes((-len(pcm))%1600+1600*after))
        frames.append(len(pcm)//1600-sum(frames))
    duration=sum(frames)/30
    base='short-music' if a.music_only else 'short-voice'
    target=out/(base+'.mp4')
    print(f'{duration:.2f}秒', '注意 180秒超。短縮してください。' if duration>180 else '',flush=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp: mux(Path(tmp),files,frames,pcm,music,target,0.46 if a.music_only else require_number(cfg.get('music_volume',0.07),0,1,'music_volume'))
    w.report(out,times,duration,base+'-timing.csv')
    if captions:
        (out/'short-voice.srt').write_text(render_srt(make_cues(captions,cfg,fmt='srt')),encoding='utf8')
        save(out/'speech-plan.json',captions)
        if not a.sample: w.describe(out,scenes)
    print('完成',target)

if __name__=='__main__':
    try: main()
    except (OSError,RuntimeError,ValueError,KeyError,TypeError,subprocess.CalledProcessError,wave.Error) as exc: sys.exit('エラー '+str(exc))
