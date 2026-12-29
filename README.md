# VOICEVOX Shorts Kit

Macでずんだもんと四国めたんの縦型動画を作ります。1080×1920、30fps。冒頭から2.5秒は二人のタイトル画面。会話が始まると、ずんだもんは左、四国めたんは右に、そのとき話す人だけが出ます。吹き出しの中身は台本から生成します。

[音楽と吹き出しの見本を開く](examples/preview.mp4) ｜ [サンプル脚本](examples/story.md)

## チャットから始める

このZIPを添付して「このパッケージに基づいて動画制作をしたい」と伝えます。ZIPを読めない場合は [START_HERE.md](START_HERE.md) と [制作の進め方](docs/AI_WORKFLOW.md) を渡します。既存の本編台本からダイジェストも作れます。未公開の資料は共有範囲を確認してください。

## Macで見本を試す

[初回準備](docs/MAC_SETUP.md) を済ませ、VOICEVOXを起動します。展開したフォルダで次を実行します。

```bash
python3 check_env.py
python3 generate.py --sample
open output/sample/short-voice.mp4
```

同梱の軽量プレビューは音楽のみです。上の手順で二人の声が入ります。VOICEVOXなしで映像を試す場合は `python3 generate.py --sample --music-only` を使います。出力先は output/sample/short-music.mp4 です。

| Macのショートカット | ターミナル | 用途 |
|---|---|---|
| 01-Check.command | python3 check_env.py | 環境確認 |
| 02-Sample.command | python3 generate.py --sample | 見本の音声版 |
| 03-Render.command | python3 generate.py | 自分の音声版とSRT |
| 04-MusicOnly.command | python3 generate.py --music-only | 自分のBGM版 |
| 05-Handoff.command | python3 package.py | 非公開の制作引き継ぎ |

## 自分の作品を作る

1. 直下の story.md を編集します。[脚本と声の調整](docs/SCRIPT_GUIDE.md)
2. images/00.png にタイトル、01.png 以降に各場面の画像を置きます。[画面設計と仮画像](docs/IMAGE_GUIDE.md)
3. `python3 generate.py --check` で照合し、`python3 generate.py` で生成します。output/short-voice.mp4 と output/short-voice.srt を確認します。[試写と公開](docs/QUALITY_CHECK.md)

## 整理と配布

| 目的 | 確認 | 実行 |
|---|---|---|
| 見本の生成物だけを削除 | python3 clean.py | python3 clean.py --apply |
| 制作データを退避し初期化 | python3 reset.py | python3 reset.py --apply |
| 制作中でも初期版ZIPを作る | [配布手順](docs/GITHUB.md) | python3 release.py |

clean.py は output/sample/ と output/samples/ の全内容を退避せず削除します。examples/ の見本原本と通常の出力は保持します。一般配布には dist/voicevox-shorts-kit.zip だけを使用してください。

[トラブル対応](docs/TROUBLESHOOTING.md) ｜ [クレジットと素材](CREDITS.md)
