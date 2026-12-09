#!/bin/bash
# 確認用Issue(番号 $1)の画像と本文を Instagram と Threads に投稿し、結果をIssueにコメントする。
# 「OK」のとき(publishジョブ)と、予約の時刻(scheduledジョブ)の両方から使う。
# 必要な環境変数:GH_TOKEN、IG_TOKEN、TH_TOKEN(Threads。なければThreadsは飛ばす)
N="$1"
gh issue view "$N" --json body -q .body > body.md
FAIL=0
: > msg.txt
[ -n "$2" ] && echo "$2" >> msg.txt
if grep -Eq '"threads_only": ?true' body.md; then
  :   # Threadsだけに出す投稿(Instagramには投稿済みのもの)
elif LINK=$(python sns/publish.py body.md 2>err.txt); then
  echo "Instagramに投稿しました:$LINK" >> msg.txt
else
  echo "Instagramに投稿できませんでした:$(tail -n1 err.txt)" >> msg.txt; FAIL=1
fi
if [ -n "$TH_TOKEN" ] && grep -q "### Threadsの本文" body.md; then
  if TL=$(python sns/threads.py post body.md 2>err2.txt); then
    echo "Threadsに投稿しました:$TL" >> msg.txt
  else
    echo "Threadsに投稿できませんでした:$(tail -n1 err2.txt)" >> msg.txt; FAIL=1
  fi
fi
gh issue comment "$N" --body-file msg.txt
if [ "$FAIL" = 0 ]; then
  gh issue edit "$N" --remove-label sns-scheduled >/dev/null 2>&1
  gh issue close "$N"
fi
exit $FAIL
