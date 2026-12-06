#!/bin/bash
# Threadsの鍵を TH_TOKEN に入れる。延長済みの暗号化ファイルがあればそれを、なければ最初の鍵(シークレット)を使う
T=""
if [ -f sns/threads_token.enc ] && [ -n "$KEY" ]; then
  T=$(openssl enc -d -aes-256-cbc -pbkdf2 -a -A -pass env:KEY -in sns/threads_token.enc 2>/dev/null)
fi
[ -z "$T" ] && T="$TOKEN0"
[ -z "$T" ] && exit 0
echo "::add-mask::$T"
echo "TH_TOKEN=$T" >> "$GITHUB_ENV"
