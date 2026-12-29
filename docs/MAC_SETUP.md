# Macでの初回準備

1. ZIPをダブルクリックして展開し、書き込みできる場所へ移します。Finderでフォルダ内に README.md が見えることを確認します。Spotlightで「ターミナル」を開き、半角で `cd ` と打ち、末尾の空白の後ろにそのフォルダをドラッグしてReturnを押します。以下の操作はそのウインドウで行います。
2. [VOICEVOX公式](https://voicevox.hiroshiba.jp/) のMac版を入れ、アプリケーションから開きます。「このMacについて」でチップを確認して対応版を選びます。ずんだもんと四国めたんで短い文が再生できたら、そのまま起動しておきます。
3. `brew --version` が使えなければ [Homebrew公式](https://brew.sh/ja/) のインストール欄のコマンドを確認して実行し、最後の Next steps にあるPATHの設定を行います。パスワードをチャットに送らないでください。
4. `python3 --version` で3.9以上ならPythonの導入は省略できます。FFmpegは字幕対応版を使います。すでに両方ある場合は先にチェックして構いません。

```bash
brew install python
brew install ffmpeg-full
python3 check_env.py
```

[ffmpeg-full](https://formulae.brew.sh/formula/ffmpeg-full) が見つからなければ、同じウインドウで次を実行します。

```bash
export PATH="$(brew --prefix ffmpeg-full)/bin:$(brew --prefix)/bin:$PATH"
python3 check_env.py
```

5. すべてOKなら `python3 generate.py --sample` を実行。完了後 `open output/sample/short-voice.mp4` で確認します。タイトルの後に二人の声が聞こえ、発話に合わせて立ち絵と吹き出しが切り替われば準備完了です。

.command は同じ処理のショートカットです。開けないときは入手元と中身を確認し、READMEのコマンドを使えます。セキュリティ設定を一括で解除する必要はありません。外部との通信を避けて検査するには python3 check_env.py --offline を使います。VOICEVOXの接続検査は省かれます。
