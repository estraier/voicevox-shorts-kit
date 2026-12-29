# GitHub と配布版の作り方

## 制作中でも初期版を作る

```bash
python3 release.py
unzip -l dist/voicevox-shorts-kit.zip
```

同名の配布ZIPを検査後に更新します。事前の初期化は不要です。release.json の一覧と配布原本から作り、直下の story.md、breaks.txt、config.json、tuning.json、project.json、PROJECT_STATUS.md は defaults/ のコピーを収録します。作業用の6フォルダは空です。画像、見本、原本はSHA-256で意図しない変更を検出します。コードと文書は現在の内容が入るので、公開前に差分を確認してください。

## 作業フォルダを初期化する

生成を止めてから実行します。まず対象を確認し、退避先を作れることを確認してください。

```bash
python3 reset.py
python3 reset.py --apply
```

変更した直下の6ファイル、images、materials、audio、cache、output、dist の中身をフォルダごと、該当する一時ファイルと HANDOFF.md を、キットと同じ親にある新規 shorts-kit-backup-… へ移します。dist の配布ZIPも対象です。初期ファイルと空フォルダを再作成します。変更のない原本、ツールの編集、.git、管理対象外のファイルは残ります。退避先は非公開で保管してください。復元は生成を止め、退避した項目を同じ相対位置に戻します。別作品があれば別の展開先に復元してください。

## GitHubへ登録する

初回は配布ZIPを別の場所に展開し、内側の voicevox-shorts-kit で作業すると安全です。CREDITS.md を確認し、権利処理と公開ライセンスを決めます。

```bash
git init
git add .
git status --short
git diff --cached --stat
git ls-files
```

.gitignore は公開対象だけを許可します。直下の編集用ファイルは追跡せず、Git取得後の初回実行で作ります。既に追跡されたファイルや過去の履歴には除外設定が効きません。強制追加を避け、内容を確認してからコミットしてください。ユーザー向け配布には release.py のZIPを利用できます。**package.py は非公開の引き継ぎ用です。**

## 保守

公開ファイルを増減するときは release.json と .gitignore の両方を変更します。files は相対パスをキーに、コードと文書は null、画像や原本は shasum -a 256 で求めた小文字の16進値を指定します。release.json 自身は自動収録です。公開前に python3 -m unittest discover -s tests と python3 generate.py --sample --check を実行してください。
