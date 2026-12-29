# 困ったとき

- 初回は python3 check_env.py。Gitから取得した直後はこの実行で不足する初期ファイルも作ります。Macの準備は MAC_SETUP.md を参照してください。
- Connection refused ならVOICEVOXを起動し、二人の声が再生できるか確認します。接続先は通常 http://127.0.0.1:50021 です。外部URLにすると原稿が送られるため設定を確認してください。音声IDの確認は python3 generate.py --voices。見本は defaults/config.json を参照します。
- 字幕フィルタがないときは brew install ffmpeg-full を実行し、MAC_SETUP.md のPATH設定を試します。吹き出しやタイトルにlibassを使います。日本語フォントはMacのヒラギノ角ゴシックを想定しています。
- 画像がないときは番号の桁数、PNG形式、縦横サイズを確認します。吹き出しが小さいときは台詞を分けます。
- 前の結果が残る場合は見本用 output/sample/ と通常の output/ を区別します。生成を止めてから見本は clean.py、制作中の再生成可能なキャッシュだけなら cache/ の中身を整理してください。作業全体の初期化手順は GITHUB.md にあります。
- 原本の変更を検出したら同じ版の配布ZIPと比較します。設定変更は直下で行います。解決しなければ個人情報を伏せ、コマンドとエラー末尾をAIに送ってください。
