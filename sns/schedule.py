"""予約の順番と投稿予定日を返す(予約は1日1本、毎日20時半ごろに古い番号から投稿)。
  python sns/schedule.py <issue番号>  → 「12月9日(火) 20時半ごろ」
"""
import json, subprocess, sys
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
HOUR, MIN = 20, 37
n = int(sys.argv[1])
out = subprocess.run(["gh", "issue", "list", "--label", "sns-scheduled", "--state", "open", "--json", "number", "--limit", "100"],
                     capture_output=True, text=True).stdout
nums = sorted(i["number"] for i in json.loads(out or "[]"))
k = sum(1 for x in nums if x < n)          # 自分より前に予約されている本数
now = datetime.now(JST)
first = now.replace(hour=HOUR, minute=MIN, second=0, microsecond=0)
if now >= first - timedelta(minutes=10):   # 今日の時刻を過ぎていたら明日から
    first += timedelta(days=1)
d = first + timedelta(days=k)
print(f"{d.month}月{d.day}日({'月火水木金土日'[d.weekday()]}) 20時半ごろ")
