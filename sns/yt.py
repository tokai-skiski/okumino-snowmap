"""YouTube Shortsの投稿と記録(2026-12-27 オーナー決定「OK方式」)。標準ライブラリだけで動く。
  python sns/yt.py post body.md [now]  確認用Issueの本文どおりに1本投稿。予定の時刻が先なら予約公開、過ぎていれば(または now)すぐ公開
  python sns/yt.py check               鍵とチャンネルの点検(投稿しない)
  python sns/yt.py record              自分のチャンネルの動画の公開状態と再生数を data/yt_insights/videos.csv に追記
環境変数 YT_OAUTH:{"client_id","client_secret","refresh_token","channel_id"}(YouTubeの許可.bat が登録。画面やログに出さない)
本文の形:<!--YT {"video":"docs/reel/ig/x.mp4","at":"2026-12-28T12:00:00+09:00"} --> と「### 題」「### 説明」の ```text 欄"""
import csv, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
JST = timezone(timedelta(hours=9)); API = "https://www.googleapis.com/youtube/v3"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Err(Exception):
    pass


def call(url, data=None, headers=None, method=None, timeout=60):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers or {}, method=method), timeout=timeout) as r:
            return r.headers, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            j = json.loads(e.read()); x = j.get("error"); why = (x.get("errors") or [{}])[0].get("reason", "") + " " + x.get("message", "") if isinstance(x, dict) else f"{x} {j.get('error_description', '')}"
        except Exception:
            why = ""
        if "invalid_grant" in why:
            why = "YouTubeの許可が切れています。「YouTubeの許可.bat」をもう一度動かしてください"
        raise Err(f"{e.code} {re.sub('<[^>]+>', '', why)[:200]}") from None


def login():
    raw = os.environ.get("YT_OAUTH", "").strip()
    if not raw:
        raise Err("YouTubeの鍵がまだ登録されていません(手順書の設定がまだです)")
    k = json.loads(raw)
    _, t = call("https://oauth2.googleapis.com/token", urllib.parse.urlencode({"client_id": k["client_id"], "client_secret": k["client_secret"], "refresh_token": k["refresh_token"], "grant_type": "refresh_token"}).encode())
    h = {"Authorization": "Bearer " + t["access_token"]}
    _, c = call(API + "/channels?part=snippet,contentDetails&mine=true", headers=h)
    c = (c.get("items") or [None])[0]
    if not c or c["id"] != k["channel_id"]:
        raise Err("許可したときと違うチャンネルにつながっています。投稿を止めました")
    return h, c


def parse(md):
    md = md.replace("\r\n", "\n"); m = re.search(r"<!--YT (\{.*?\}) -->", md)
    box = lambda n: (re.search(r"### " + n + r"[^\n]*\n+```text\n([\s\S]*?)\n```", md) or [None, ""])[1].strip()
    if not m:
        raise Err("Issueの本文に動画の情報がありません")
    d = json.loads(m[1]); d["title"], d["desc"] = box("題"), box("説明"); d["done"] = "<!--YT-DONE " in md
    p = os.path.normpath(os.path.join(ROOT, d["video"]))
    if not p.startswith(os.path.join(ROOT, "docs", "reel") + os.sep) or not p.endswith(".mp4") or not os.path.isfile(p):
        raise Err("動画のファイルが見つかりません")
    if not d["title"] or len(d["title"]) > 100:
        raise Err(f"題は1〜100字にしてください(いま{len(d['title'])}字)")
    if not d["desc"] or len(d["desc"].encode()) > 5000:
        raise Err("説明が空か、長すぎます(5,000バイトまで。日本語で約1,600字)")
    if re.search("[<>]", d["title"] + d["desc"]):
        raise Err("題と説明には < と > を使えません")
    d["path"] = p; d["at"] = datetime.fromisoformat(d["at"]); return d


def post(md, now=False):
    d = parse(md)
    if d["done"]:
        raise Err("この動画はもう投稿済みです。二重投稿を防ぐため止めました")
    later = not now and d["at"] > datetime.now(timezone.utc) + timedelta(minutes=10); h, _ = login()
    st = {"privacyStatus": "private" if later else "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
    if later:
        st["publishAt"] = d["at"].astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta = json.dumps({"snippet": {"title": d["title"], "description": d["desc"], "categoryId": "17", "defaultLanguage": "ja", "defaultAudioLanguage": "ja"}, "status": st}, ensure_ascii=False).encode()
    b = open(d["path"], "rb").read()
    hd, _ = call("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", meta, {**h, "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(b))})
    try:
        _, v = call(hd["Location"], b, {**h, "Content-Type": "video/mp4"}, "PUT", 600)
        vid = v["id"]
    except Exception as e:      # 途中で切れても届いていることがある。自動ではやり直さない
        raise Err(f"動画を送る途中で止まりました({str(e)[:120]})。YouTube Studioに届いていないか見てから、もう一度OKしてください") from None
    a = d["at"].astimezone(JST)
    return vid, (f"YouTubeに予約投稿しました。{a.month}月{a.day}日({'月火水木金土日'[a.weekday()]}) {a:%H:%M}に公開されます" if later else "YouTubeに投稿しました") + f":https://www.youtube.com/shorts/{vid}"


def record():
    h, c = login(); up = c["contentDetails"]["relatedPlaylists"]["uploads"]
    _, L = call(f"{API}/playlistItems?part=contentDetails&maxResults=50&playlistId={up}", headers=h); ids = ",".join(i["contentDetails"]["videoId"] for i in L.get("items", []))
    if not ids:
        print("動画がありません"); return
    _, V = call(f"{API}/videos?part=snippet,status,statistics&id={ids}", headers=h); f = os.path.join(ROOT, "data", "yt_insights", "videos.csv"); os.makedirs(os.path.dirname(f), exist_ok=True); new = not os.path.exists(f); t = datetime.now(JST)
    with open(f, "a", encoding="utf-8-sig" if new else "utf-8", newline="") as o:
        w = csv.writer(o)
        if new: w.writerow(["記録日時", "id", "公開日時", "題", "公開状態", "再生", "高評価", "コメント"])
        for v in V.get("items", []):
            if v["status"]["privacyStatus"] != "public": continue      # 公開前の動画は、公開の記録に書かない
            s = v["statistics"]; p = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00")).astimezone(JST); w.writerow([f"{t:%Y-%m-%d %H:%M}", v["id"], f"{p:%Y-%m-%d %H:%M}", v["snippet"]["title"], "public", s.get("viewCount", ""), s.get("likeCount", ""), s.get("commentCount", "")])
    late = [v["id"] for v in V.get("items", []) if v["status"]["privacyStatus"] == "private" and v["status"].get("publishAt") and datetime.fromisoformat(v["status"]["publishAt"].replace("Z", "+00:00")) < datetime.now(timezone.utc) - timedelta(minutes=30)]
    if late: raise Err(f"予約の時刻を過ぎても公開されていない動画が{len(late)}本あります。YouTube Studioを見てください")


if __name__ == "__main__":
    try:
        cmd = sys.argv[1] if len(sys.argv) > 1 else ""
        if cmd == "post":
            vid, msg = post(open(sys.argv[2], encoding="utf-8").read(), "now" in sys.argv[3:]); print(vid); print(msg)
        elif cmd == "check": print("YouTubeの鍵は使えます。チャンネル:" + login()[1]["snippet"]["title"])
        elif cmd == "record": record()
        else: print(__doc__)
    except Err as e:
        print(e, file=sys.stderr); sys.exit(1)
