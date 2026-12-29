"""Readable SRT and styled ASS subtitles from measured utterance intervals."""
import math
import re
import unicodedata
from dataclasses import dataclass
from speech import normalize_reading

NO_START = set("、。，．！？!?：:；;)]｝）】〕〉》」』ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮー々…")
NO_END = set("([{｛（【〔〈《「『")
SENTENCE = set("。！？!?")
CLAUSE = set("、，,；;：:")
DEFAULT_COLORS = {"花子":"#FFE8A7", "太郎":"#CBEAFF", "ナレーション":"#FFFFFF"}

@dataclass(frozen=True)
class Cue:
    who: str
    start_ms: int
    end_ms: int
    lines: tuple

def settings(cfg):
    supplied=cfg.get("subtitles",{})
    if not isinstance(supplied,dict):
        raise ValueError("subtitles はオブジェクトで指定してください")
    # Legacy show_speaker controls SRT only; the new per-format keys take precedence.
    if "show_speaker" in supplied and type(supplied["show_speaker"]) is not bool:
        raise ValueError("subtitles.show_speaker は true または false を指定してください")
    s={"max_chars_per_line":25,"max_lines":2,
       "show_speaker_srt":supplied.get("show_speaker",True),"show_speaker_ass":False,
       "font_name":"Hiragino Sans","font_size":52,"margin_v":48,"speaker_colors":DEFAULT_COLORS,
       **supplied}
    for key,lo,hi in (("max_chars_per_line",10,40),("max_lines",1,2),("font_size",24,80),("margin_v",0,250)):
        if type(s[key]) is not int or not lo<=s[key]<=hi:
            raise ValueError(f"subtitles.{key}: {lo}～{hi} の整数が必要です")
    for key in ("show_speaker_srt","show_speaker_ass"):
        if type(s[key]) is not bool:
            raise ValueError(f"subtitles.{key} は true または false を指定してください")
    if not isinstance(s["font_name"],str) or not s["font_name"].strip() or any(c in s["font_name"] for c in ",\r\n"):
        raise ValueError("subtitles.font_name が不正です")
    if not isinstance(s["speaker_colors"],dict):
        raise ValueError("subtitles.speaker_colors はオブジェクトで指定してください")
    s["speaker_colors"]={**DEFAULT_COLORS,**s["speaker_colors"]}
    if any(not isinstance(v,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",v) for v in s["speaker_colors"].values()):
        raise ValueError("字幕の色は #RRGGBB 形式で指定してください")
    return s

def ascii_word(c):
    return c.isascii() and (c.isalnum() or c in "._-/+")

def boundary_score(text,i):
    """Higher is a better Japanese/English break. Avoid kinsoku and word splits."""
    if i<=0 or i>=len(text): return 0
    left=text[i-1]; right=text[i]
    # Honor combining characters, closing punctuation, and opening punctuation.
    if right in NO_START or left in NO_END or unicodedata.combining(right):
        return -100
    if ascii_word(left) and ascii_word(right): return -80
    if left in SENTENCE: return 15
    if left in CLAUSE: return 10
    if left.isspace() or right.isspace(): return 8
    if any(text[:i].endswith(x) for x in ("けれど","けど","から","ので","なら","ですが","では","として","について")):
        return 4
    if left in "はがをにとでやも": return 1
    return 0

def wrap_caption(text,width,max_lines):
    text=text.strip()
    if len(text)<=width: return (text,)
    if max_lines==1 or len(text)>width*2:
        raise ValueError("字幕が行数・文字数制限を超えています")
    # Try all feasible two-line breaks; punctuation/words take precedence over balance.
    center=len(text)/2
    i=max(range(max(1,len(text)-width),min(width,len(text)-1)+1),
          key=lambda i: boundary_score(text,i)-abs(i-center)*0.35)
    return (text[:i].rstrip(),text[i:].lstrip())

def sentences(text):
    # Preserve quotes followed by a reporting clause, decimals and ellipses.
    return re.split(r"(?<=[。！？!?])\s*(?=[^。！？!?」』）”\s])", text.strip())


def split_caption(text,who,s):
    """Wrap and split ASS only, accounting for its optional speaker prefix."""
    text=re.sub(r"\s+"," ",text).strip()
    if not text: return []
    prefix=who+"：" if s["show_speaker_ass"] else ""
    width=s["max_chars_per_line"]; count=s["max_lines"]
    capacity=width*count-len(prefix)
    if capacity<1: raise ValueError("話者名が長すぎて字幕を分割できません")
    parts=[]
    while text:
        if len(text)<=capacity:
            part=text; text=""
        else:
            # Aim for roughly 80% of the available capacity. Prefer complete
            # clauses/sentences, but avoid leaving a tiny final fragment.
            target=capacity*0.82
            low=max(1, min(capacity,int(capacity*0.45)))
            def score(i):
                short_tail=max(0, min(8,capacity//3)-(len(text)-i))*2
                return boundary_score(text,i)-abs(i-target)*0.7-short_tail
            i=max(range(low,capacity+1),key=score)
            part=text[:i].rstrip()
            text=text[i:].lstrip()
            if not part: raise ValueError("字幕分割に失敗しました")
        lines=wrap_caption(prefix+part,width,count)
        parts.append((part,lines))
    return parts

def timing_weight(text,cfg):
    """Approximate spoken length after applying pronunciation replacements.
    Kanji often take more than one mora; punctuation includes a small pause.
    """
    spoken=normalize_reading(text,cfg)
    weight=0.0
    for c in spoken:
        if c in SENTENCE:
            weight+=1.6
        elif c in CLAUSE:
            weight+=0.8
        elif c.isspace():
            weight+=0.12
        elif "\u4e00"<=c<="\u9fff" or c=="々":
            weight+=1.7
        elif c in "ゃゅょャュョぁぃぅぇぉァィゥェォ":
            weight+=0.25
        elif unicodedata.category(c).startswith("P"):
            weight+=0.25
        elif c.isascii():
            weight+=0.65
        else:
            weight+=1
    return max(0.1,weight)

def make_cues(rows,cfg,*,fmt="ass"):
    if fmt not in ("srt","ass"): raise ValueError(fmt)
    s=settings(cfg)
    cues=[]
    previous_end=0
    for row in rows:
        who=row["who"]; text=row["text"]
        start=row["start"]; end=row["end"]
        if not all(isinstance(t,(int,float)) and not isinstance(t,bool) and math.isfinite(t) for t in (start,end)):
            raise ValueError("字幕の時刻が数値ではありません")
        a=round(start*1000); b=round(end*1000)
        if a<previous_end or b<=a:
            raise ValueError("字幕の発言時刻が不正または重複しています")
        previous_end=b
        if fmt=="srt":
            # Existing plans may have only one measured interval for multiple sentences.
            prefix=who+"：" if s["show_speaker_srt"] else ""
            parts=[(part,(prefix+part,)) for part in sentences(re.sub(r"\s+"," ",text)) if part]
        else:
            parts=split_caption(text,who,s)
        if not parts: continue
        duration=b-a
        if duration<len(parts):
            raise ValueError("発言が短すぎて字幕に分割できません")
        weights=[timing_weight(part,cfg) for part,_ in parts]
        total=sum(weights)
        # Use actual utterance duration. Reserve a small minimum per cue only
        # when possible; longer cues receive proportionally more time.
        floor=min(350,duration//len(parts)//3)
        available=duration-floor*len(parts)
        boundaries=[a]
        cumulative=0.0
        for i,w in enumerate(weights[:-1],1):
            cumulative+=w
            nominal=a+i*floor+round(available*cumulative/total)
            boundaries.append(max(boundaries[-1]+1,min(b-(len(parts)-i),nominal)))
        boundaries.append(b)
        for i,(_,lines) in enumerate(parts):
            cues.append(Cue(who,boundaries[i],boundaries[i+1],lines))
    return cues

def srt_stamp(ms):
    h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); sec,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{sec:02},{ms:03}"

def render_srt(cues):
    return "".join(f"{i}\n{srt_stamp(c.start_ms)} --> {srt_stamp(c.end_ms)}\n"+
                   "\n".join(c.lines)+"\n\n" for i,c in enumerate(cues,1))

def ass_stamp(cs):
    h,cs=divmod(cs,360000); m,cs=divmod(cs,6000); sec,cs=divmod(cs,100)
    return f"{h}:{m:02}:{sec:02}.{cs:02}"

def ass_color(rgb):
    return "&H00"+rgb[5:7]+rgb[3:5]+rgb[1:3]

def ass_text(lines):
    # Literal controls in input must not become ASS overrides or line-break commands.
    return r"\N".join(line.replace("\\","＼").replace("{","｛").replace("}","｝") for line in lines)

def render_ass(cues,cfg):
    s=settings(cfg)
    style_ids={who:f"Speaker{i}" for i,who in enumerate(dict.fromkeys(c.who for c in cues),1)}
    header="""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
"""
    for who,style in style_ids.items():
        color=ass_color(s["speaker_colors"].get(who,"#FFFFFF"))
        header+=f"Style: {style},{s['font_name']},{s['font_size']},{color},&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,72,72,{s['margin_v']},1\n"
    header+="\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    for c in cues:
        start=round(c.start_ms/10); end=round(c.end_ms/10)
        # ASS is centisecond precision. A sub-centisecond cue cannot be shown.
        if end<=start: continue
        header+=f"Dialogue: 0,{ass_stamp(start)},{ass_stamp(end)},{style_ids[c.who]},,0,0,0,,{ass_text(c.lines)}\n"
    return header

def write_subtitles(rows,cfg,output):
    rows=list(rows)
    srt=make_cues(rows,cfg,fmt="srt")
    ass=render_ass(make_cues(rows,cfg,fmt="ass"),cfg)
    (output/"video.srt").write_text(render_srt(srt),encoding="utf-8")
    (output/"video.ass").write_text(ass,encoding="utf-8")
    return len(srt),ass.count("\nDialogue: ")
