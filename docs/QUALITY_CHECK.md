# 試写と公開

1. python3 generate.py --check で台本と画像の整合性を確認します。仮画像があれば差し替えてください。python3 generate.py --scene 1 でタイトルを除く1場面を output/scene-01/ に生成します。
2. python3 generate.py で全編を生成。冒頭、声量、読み、台詞の改行、左右の人物、最終フレームまで確認します。output/short-voice-timing.csv がシーンごとの実測、speech-plan.json が発話時刻です。繰り返すと同じ出力名が更新されます。
3. 同梱BGMは assets/music.wav（96秒）。曲の終端から先頭へ拍を合わせて繰り返します。音声に対する音楽のゲインは config.json の music_volume で初期値0.07（音楽だけの試写は0.46）。--no-music で声だけにできます。独自音源は audio/music.wav に2秒以上のPCM WAVを置きます。短い独自音源は繰り返し、1秒ずつ重ねます。--music-only は読める長さを文字数から決める別のプレビューです。音声版とは尺が異なります。
4. [YouTube公式ヘルプ](https://support.google.com/youtube/answer/15424877?hl=ja) で条件を確認します。3分を超えた場合は警告を表示し、動画は切らずに保存します。余裕を持って175秒程度までを目安に、説明の重複を削ります。1分を超える場合は特に使用音楽のContent IDの申し立てにも注意してください。
5. 投稿候補は output/short-voice.mp4。吹き出しに加え、字幕用に short-voice.srt を用意します。話者名付きで文単位です。字幕と吹き出しの重なりを実機で確認してください。project.json の title、description、sources、extra_credits を入力して再生成し、description.txt と CREDITS.md を照合します。投稿は自動で行いません。
