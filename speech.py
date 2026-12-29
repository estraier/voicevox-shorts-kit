"""VOICEVOX dialogue planning and local synthesis (standard library only)."""
import hashlib
import json
import math
import re
import urllib.parse
import urllib.request
import wave
from dataclasses import dataclass
from pathlib import Path

RATE = 24000
SPEECH_REV = 2
PARAMS = {"speedScale": (0.5, 2.0), "pitchScale": (-0.15, 0.15),
          "intonationScale": (0, 2), "volumeScale": (0, 2),
          "pauseLengthScale": (0, 2), "prePhonemeLength": (0, 1),
          "postPhonemeLength": (0, 1)}

@dataclass
class Line:
    who: str
    emotion: str
    text: str
    scene: int
    turn: int

    @property
    def key(self):
        return f"{self.scene}:{self.turn}"

def parse_story(path):
    scenes = []
    current = None
    audio = False
    for raw in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        m = re.fullmatch(r"#{1,6}\s+シーン\s*(\d+)", line)
        if m:
            current = (int(m[1]), [])
            scenes.append(current)
            audio = True
        elif re.match(r"^#{1,6}\s+", line):
            audio = bool(current and re.fullmatch(r"#{1,6}\s+音声", line))
        elif line == "---":
            audio = False
        elif audio and line and line != "---":
            m = re.match(r"^([^：:\[\]]+?)(?:\[([^\[\]]+)\])?[：:]\s*(.+)$", line)
            if m:
                current[1].append(Line(m[1].strip(), m[2] or "自動", m[3], current[0], len(current[1])+1))
            elif current[1]:
                raise ValueError(f"シーン{current[0]}: 1行1発言で話者名を付けてください: {line}")
            else:
                raise ValueError(f"話者がありません: {line}")
    if not scenes or any(not lines for _, lines in scenes):
        raise ValueError("音声のないシーンがあります")
    if [n for n, _ in scenes] != list(range(1, len(scenes)+1)):
        raise ValueError("シーン番号は1からの連番にしてください")
    return scenes

def infer_emotion(who, words):
    if who == "ナレーション":
        return "締め"
    if re.fullmatch(r"(はい|うん|そう|ええ)[。！!？?]*", words):
        return "相槌"
    if re.match(r"(えっ|あっ|わあ|もうできた)", words):
        return "驚き"
    if re.match(r"(うーん|あれ[？?])", words):
        return "困惑"
    if re.match(r"(なるほど|その通り|まさに|思っていたより|言われてみれば)", words):
        return "納得"
    if who in ("太郎","ずんだもん") and re.search(r"[？?]$", words):
        return "疑問"
    if who in ("太郎","ずんだもん") and re.search(r"(ですね|んだ|んですね|んだね)[。！!]$", words):
        return "納得"
    if who in ("花子","四国めたん"):
        if re.match(r"(いいね|大丈夫|そんなことはない|もちろん|そうでしょう)", words):
            return "穏やか"
        return "解説"
    return "通常"

def require_number(value, lo, hi, name):
    if isinstance(value, bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError(f"{name}: {lo}～{hi}の数値が必要です")
    return value

def validate_params(params):
    for k,v in params.items():
        if k not in PARAMS: raise ValueError(f"未対応音声設定: {k}")
        require_number(v,*PARAMS[k],k)

def request(base, endpoint, params=None, body=None, post=False):
    url = base.rstrip("/") + endpoint
    if params: url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=body if body is not None else (b"" if post else None),
                                 headers={"Content-Type":"application/json"} if body is not None else {})
    with urllib.request.urlopen(req,timeout=180) as res: return res.read()

def api(cfg, path, params=None, data=None, post=False):
    raw = request(cfg["voicevox_url"], path, params,
                  json.dumps(data,ensure_ascii=False).encode() if data is not None else None, post)
    return raw if path=="/synthesis" else json.loads(raw)

# /speakers is the speech catalog. Older/compatible engines may omit the
# style-type field, return it as null, or use a different designation.
# Exclude only explicitly known singing-only types.
SINGING_STYLE_TYPES = {"singing_teacher", "frame_decode", "sing"}

def voice_catalog(cfg):
    response = api(cfg, "/speakers")
    endpoint = cfg["voicevox_url"].rstrip("/") + "/speakers"
    if not isinstance(response, list):
        raise ValueError(f"{endpoint}: 音声一覧が配列ではありません。--voices-raw で応答を確認してください")
    if not response:
        raise ValueError(f"{endpoint} が空の配列 [] を返しました。VOICEVOXの音声一覧が取得できません。"
                         "エンジンの起動完了、音声ライブラリ、接続先ポートを確認してください。"
                         "--voices-raw で生の応答を確認できます")
    voices = {}
    types = set()
    style_count = 0
    for v in response:
        if not isinstance(v, dict) or not isinstance(v.get("styles"), list):
            raise ValueError(f"{endpoint}: 音声一覧の形式が不正です。--voices-raw で確認してください")
        for style in v["styles"]:
            style_count += 1
            if not isinstance(style, dict) or type(style.get("id")) is not int:
                raise ValueError(f"{endpoint}: 音声IDの形式が不正です。--voices-raw で確認してください")
            raw_type = style.get("type")
            kind = raw_type.strip().lower() if isinstance(raw_type, str) else ""
            types.add(repr(raw_type))
            if kind in SINGING_STYLE_TYPES:
                continue
            voice_id = style["id"]
            label = f'{v.get("name", "名前不明")} / {style.get("name", "スタイル不明")}'
            if voice_id in voices and voices[voice_id] != label:
                raise ValueError(f"{endpoint}: 音声ID {voice_id} が重複しています。--voices-raw で確認してください")
            voices[voice_id] = label
    if not voices:
        raise ValueError(f"{endpoint}: {len(response)}キャラクター、{style_count}スタイルですが"
                         f"読み上げ可能なスタイルがありません (type: {', '.join(sorted(types)) or 'なし'})。"
                         "--voices-raw で応答を確認してください")
    return voices

def get_override(line, tuning):
    override = tuning.get(line.key,{})
    if override and override.get("expected_text") != line.text:
        raise ValueError(f"{line.key}: tuning.json の expected_text が脚本と不一致です。調声設定を更新してください")
    return override

def normalize_reading(words,cfg):
    # Longest first and simultaneous replacement: no cascading substitutions.
    dictionary = cfg.get("pronunciation",{})
    if dictionary:
        pattern = "|".join(re.escape(k) for k in sorted(dictionary,key=len,reverse=True) if k)
        if pattern: words = re.sub(pattern,lambda m:dictionary[m[0]],words)
    return re.sub(r"[\u3000\t]+"," ",words).strip()

def plan(line,cfg,tuning,voice=None,legacy=False):
    override = get_override(line,tuning)
    emotion = infer_emotion(line.who,line.text) if line.emotion=="自動" else line.emotion
    if emotion not in cfg["emotions"]:
        raise ValueError(f"{line.key}: 未登録の感情 {emotion}")
    speaker = cfg["speakers"][line.who] if voice is None else voice
    if legacy:
        return {"speaker":speaker,"emotion":"標準比較","spoken":normalize_reading(line.text,cfg),
                "params":{"speedScale":1.0,"intonationScale":1.0,"pitchScale":0.0,"volumeScale":1.0,
                          "pauseLengthScale":1.0,"prePhonemeLength":0.1,"postPhonemeLength":0.1},
                "gap":0.35,"upspeak":True,"accent_edits":[],"mora_edits":[],"reaction_tail_scale":1.0}
    preset = cfg["emotions"][emotion]
    params = dict(cfg["voice_defaults"])
    params.update(cfg.get("speaker_params",{}).get(line.who,{}))
    # Emotion deltas preserve each character's baseline voice and are not cumulative across lines.
    for key,value in preset.get("delta",{}).items():
        params[key] = round(params[key]+value,5)
    params.update(override.get("params",{}))
    validate_params(params)
    spoken = normalize_reading(override.get("spoken",line.text),cfg)
    gap = require_number(override.get("gap_before",preset["gap_before"]),0,2,"gap_before")
    return {"speaker":override.get("speaker",speaker) if voice is None else voice,
            "emotion":emotion,"spoken":spoken,"params":params,"gap":gap,
            "upspeak":override.get("upspeak",True),
            "reaction_tail_scale":require_number(preset.get("reaction_tail_scale",1.0),0.8,1.2,"reaction_tail_scale"),
            "accent_edits":override.get("accent_edits",[]),"mora_edits":override.get("mora_edits",[])}

def phrase_kana(phrase):
    return "".join(m["text"] for m in phrase["moras"])

def checked_phrase(phrases,edit):
    i = edit["phrase"]
    if type(i) is not int or not 1<=i<=len(phrases):
        raise ValueError(f"アクセント句番号が範囲外: {i}")
    phrase = phrases[i-1]
    if phrase_kana(phrase)!=edit["expected_kana"]:
        raise ValueError(f"アクセント句 {i}: 読みが不一致 ({phrase_kana(phrase)}); --inspect で確認してください")
    return phrase

def make_query(cfg,p):
    q = api(cfg,"/audio_query",{"text":p["spoken"],"speaker":p["speaker"]},post=True)
    phrases = q["accent_phrases"]
    for edit in p["accent_edits"]:
        phrase = checked_phrase(phrases,edit)
        accent = edit["accent"]
        if type(accent) is not int or not 1<=accent<=len(phrase["moras"]):
            raise ValueError("アクセント核が範囲外")
        phrase["accent"]=accent
    if p["accent_edits"]:
        # Recompute pitch and phoneme durations from the changed accent nuclei first.
        phrases = api(cfg,"/mora_data",{"speaker":p["speaker"]},data=phrases)
        q["accent_phrases"]=phrases
    for edit in p["mora_edits"]:
        phrase = checked_phrase(phrases,edit)
        index = edit["mora"]
        if type(index) is not int or not 1<=index<=len(phrase["moras"]):
            raise ValueError("モーラ番号が範囲外")
        mora = phrase["moras"][index-1]
        if mora["text"]!=edit["expected_mora"]: raise ValueError("モーラの読みが不一致")
        if "pitch_delta" in edit:
            delta=require_number(edit["pitch_delta"],-0.4,0.4,"pitch_delta")
            if mora["pitch"]<=0: raise ValueError("無声音の音高は調整できません")
            mora["pitch"]+=delta
        for field in ("vowel_length","consonant_length"):
            if field+"_scale" in edit:
                factor=require_number(edit[field+"_scale"],0.5,1.8,field+"_scale")
                if mora[field] is None: raise ValueError(f"{field} が存在しません")
                mora[field]*=factor
    # Small duration adjustment for a single short acknowledgement only.
    # Leave all accent nuclei and non-short phrases to the model by default.
    if len(phrases)==1 and 1<=len(phrases[0]["moras"])<=4 and not p["mora_edits"]:
        mora=phrases[0]["moras"][-1]
        if mora.get("pitch",0)>0 and mora.get("vowel_length",0)>0:
            mora["vowel_length"]*=p.get("reaction_tail_scale",1.0)
    params = dict(p["params"])
    # Older VOICEVOX engines did not expose pauseLengthScale. Scale pause moras directly instead.
    scale=params.pop("pauseLengthScale",1.0)
    if "pauseLengthScale" in q:
        q["pauseLengthScale"]=scale
        if "pauseLength" in q: q["pauseLength"]=None
    else:
        for phrase in phrases:
            if phrase.get("pause_mora"):
                phrase["pause_mora"]["vowel_length"]*=scale
    q.update(params,outputSamplingRate=RATE,outputStereo=False)
    return q

def read_wav(path):
    with wave.open(str(path),"rb") as w:
        if (w.getframerate(),w.getnchannels(),w.getsampwidth()) != (RATE,1,2) or w.getnframes()==0:
            raise ValueError(f"VOICEVOX WAV format error: {path}")
        return w.readframes(w.getnframes())

def synth(p,cfg,version,cache):
    key=hashlib.sha256(json.dumps([SPEECH_REV,version,cfg["voicevox_url"],{k:v for k,v in p.items() if k not in ("gap","emotion")}],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    path=cache/(key+".wav")
    if path.exists():
        try: read_wav(path); return path
        except (ValueError,EOFError,wave.Error): path.unlink()
    q=make_query(cfg,p)
    data=api(cfg,"/synthesis",{"speaker":p["speaker"],"enable_interrogative_upspeak":str(p["upspeak"]).lower()},data=q)
    temp=path.with_suffix(".tmp")
    try:
        temp.write_bytes(data); read_wav(temp); temp.replace(path)
    finally:
        if temp.exists(): temp.unlink()
    return path

def write_wav(path,data):
    with wave.open(str(path),"wb") as w:
        w.setparams((1,2,RATE,0,"NONE","not compressed")); w.writeframes(data)
