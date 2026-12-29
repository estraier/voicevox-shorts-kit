#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
python3 generate.py --music-only
code=$?
if [ "$code" -ne 0 ]; then echo 'エラーの内容を確認してください。docs/TROUBLESHOOTING.md を参照。'; fi
read -r -p "Enter で終了します " _
exit "$code"
