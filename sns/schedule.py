"""予約投稿の日付の管理(2026-12-09〜 日付指定)。
予約は1日1本、毎日20時半ごろ。予約日はIssue本文の末尾に <!--SCHEDULE YYYY-MM-DD --> で持つ。

  python sns/schedule.py set <番号> "<コメント本文>"   予約する。「予約 12/22」「予約 2026-12-22」「予約 12月22日」
                                                     日付がなければ空いている一番早い日。結果の文を出す
  python sns/schedule.py clear <番号>                 予約日を消す
  python sns/schedule.py pick                         今日投稿するIssueの番号(予約日が今日以前で一番早いもの)
  python sns/schedule.py list                         予約の一覧
"""
import json, re, subprocess, sys, unicodedata
from datetime import date, datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
MARK = re.compile(r"\n*<!--SCHEDULE (\d{4}-\d{2}-\d{2}) -->")
WD = "月火水木金土日"


def gh(*a):
    return subprocess.run(["gh", *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def now():
    return datetime.now(JST)


def first_day():
    """予約できる一番早い日(今日の20:27を過ぎていたら明日)"""
    n = now()
    return n.date() + timedelta(days=1) if (n.hour, n.minute) >= (20, 27) else n.date()


def reserved():
    out = gh("issue", "list", "--label", "sns-scheduled", "--state", "open", "--json", "number,body,title", "--limit", "100")
    res = []
    for it in json.loads(out or "[]"):
        m = MARK.search(it["body"] or "")
        res.append((date.fromisoformat(m.group(1)) if m else None, it["number"], it["title"], it["body"] or ""))
    return res


def parse_date(text):
    t = unicodedata.normalize("NFKC", text)
    m = re.search(r"(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})", t)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.search(r"(\d{1,2})[/月](\d{1,2})", t)
    if m:
        today = now().date()
        d = date(today.year, int(m[1]), int(m[2]))
        if d < today - timedelta(days=30):   # 1か月以上前の日付なら来年のこと
            d = date(today.year + 1, d.month, d.day)
        return d
    return None


def fmt(d):
    return f"{d.month}月{d.day}日({WD[d.weekday()]})"


def set_(n, text):
    others = [r for r in reserved() if r[1] != n]
    taken = {}
    for d, num, *_ in others:
        if d:
            taken.setdefault(d, []).append(num)
    want = parse_date(text)
    lo = first_day()
    note = ""
    if want is None:
        d = lo
        while d in taken:
            d += timedelta(days=1)
    else:
        d = want
        if d < lo:
            note = f"{fmt(want)}はもう過ぎているので、"
            d = lo
        if d in taken:
            note += f"{fmt(d)}は #{taken[d][0]} の予約があり、1日1本なので、その翌日以降に順番に出ます。"
    body = json.loads(gh("issue", "view", str(n), "--json", "body"))["body"] or ""
    body = MARK.sub("", body).rstrip() + f"\n\n<!--SCHEDULE {d.isoformat()} -->"
    gh("issue", "edit", str(n), "--body", body)
    print(f"予約しました。{fmt(d)} 20時半ごろに投稿する予定です。{note}日を変えるときは「予約 12/22」のように日付を付けてもう一度コメント、やめるときは「取消」とコメントしてください。")


def clear(n):
    body = json.loads(gh("issue", "view", str(n), "--json", "body"))["body"] or ""
    nb = MARK.sub("", body)
    if nb != body:
        gh("issue", "edit", str(n), "--body", nb)


def pick():
    today = now().date()
    due = [r for r in reserved() if r[0] is None or r[0] <= today]
    # 日付のない予約(日付指定より前の古い予約)は、その日に日付つきの予約がないときだけ番号順に出す
    due.sort(key=lambda r: (r[0] is None, r[0] or today, r[1]))
    if due:
        print(due[0][1])


def list_():
    for d, n, t, _ in sorted(reserved(), key=lambda r: (r[0] or date.max, r[1])):
        print(f"{fmt(d) if d else '日付なし'}\t#{n}\t{t}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "set":
        set_(int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "")
    elif cmd == "clear":
        clear(int(sys.argv[2]))
    elif cmd == "pick":
        pick()
    elif cmd == "list":
        list_()
    else:
        print(__doc__)
