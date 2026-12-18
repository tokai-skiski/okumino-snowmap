"""Threadsへの投稿と、鍵(アクセストークン)の更新。

Threadsの鍵は60日で切れるため、週1回「延長」して新しい鍵を暗号化して sns/threads_token.enc に保存する。
暗号化の合言葉は GitHubシークレット THREADS_KEY、最初の鍵は THREADS_TOKEN(オーナーが入力)。
使い方:
  python sns/threads.py post <issue本文のファイル>   … 投稿(鍵は環境変数 TH_TOKEN)
  python sns/threads.py refresh                     … 鍵を延長し、新しい鍵を標準出力へ(ログには出さない)
  python sns/threads.py check                       … 鍵が使えるかだけ確かめる
  python sns/threads.py stats                       … 投稿ごとの閲覧・いいね等とフォロワー数(数字だけ表示)
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

API = "https://graph.threads.net/"


def call(path, params, method="GET"):
    params = dict(params, access_token=os.environ["TH_TOKEN"])
    data = urllib.parse.urlencode(params).encode()
    url = API + path + ("" if method == "POST" else "?" + data.decode())
    # 「unknown error」などの一時的なエラーは、少し待って2回まで出し直す(2026-12-10、朝のストーリーズで発生)。
    # ただし公開(threads_publish)は、実は成功していて二重投稿になるおそれがあるので出し直さない
    tries = 1 if "publish" in path else 3
    for n in range(tries):
        req = urllib.request.Request(url, data=data if method == "POST" else None, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            try:
                err = json.loads(body)["error"]
                msg, temp = err.get("message", ""), bool(err.get("is_transient")) or "unknown error" in err.get("message", "").lower()
            except Exception:
                msg, temp = body[:300], e.code >= 500
            if temp and n < tries - 1:
                print(f"Threadsの一時的なエラー({msg})。20秒後に出し直します")
                time.sleep(20)
                continue
            raise SystemExit(f"ThreadsのAPIがエラーを返しました: {msg}")


def parse(body):
    body = body.replace(chr(13) + chr(10), chr(10))
    m = re.search(r"<!--SNS (\{.*?\}) -->", body, re.S)
    if not m:
        raise SystemExit("投稿の情報が見つかりません")
    meta = json.loads(m.group(1))
    c = re.search(r"### Threadsの本文.*?```text\n(.*?)\n```", body, re.S)
    meta["text"] = tag_links(c.group(1).strip() if c else "")
    return meta


UTM = "utm_source=threads&utm_medium=social"


def tag_links(text):
    """ブログへのリンクに目印(UTM)を付ける。GA4でThreadsから来た人を数えるため。500字を超えるなら付けない"""
    def add(m):
        u = m.group(0)
        if "utm_" in u:
            return u
        return u + ("&" if "?" in u else "?") + UTM
    out = re.sub(r"https://tokai-ski-snowboard\.com/[^\s)」』、。]*", add, text)
    return out if len(out) <= 500 else text


def pick(url, raw):
    """GitHub Pagesへの反映が間に合っていなければ raw.githubusercontent.com の画像を使う
    (12/10・12/11の朝、Instagramは raw に切り替えて成功、Threadsは反映前のURLで unknown error になった)"""
    def ok(u):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=20) as r:
                return r.status == 200 and "image" in r.headers.get("Content-Type", "")
        except Exception:
            return False
    if ok(url) or not raw:
        return url
    time.sleep(60)
    return url if ok(url) else raw


def post(path):
    meta = parse(open(path, encoding="utf-8").read())
    if not meta["text"]:
        raise SystemExit("Threadsの本文がないので投稿しませんでした")
    def wait(cid):
        for _ in range(30):             # 画像の処理が終わるのを待つ
            time.sleep(5)
            st = call(f"v1.0/{cid}", {"fields": "status,error_message"})
            if st.get("status") == "FINISHED":
                return
            if st.get("status") in ("ERROR", "EXPIRED"):
                raise SystemExit("Threads側で画像の処理に失敗しました: " + str(st.get("error_message")))
        raise SystemExit("Threads側の処理がまだ終わりません")
    images = meta.get("images") or []
    if len(images) > 1:   # カルーセル(最大20枚)
        kids = []
        for u in images[:20]:
            k = call("v1.0/me/threads", {"media_type": "IMAGE", "image_url": u, "is_carousel_item": "true"}, "POST")["id"]
            kids.append(k)
        for k in kids:
            wait(k)
        cid = call("v1.0/me/threads", {"media_type": "CAROUSEL", "children": ",".join(kids), "text": meta["text"][:500]}, "POST")["id"]
    elif meta.get("video"):   # リール(2026-12-09〜)。動画の処理は画像より長くかかる
        cid = call("v1.0/me/threads", {"media_type": "VIDEO", "video_url": meta["video"], "text": meta["text"][:500]}, "POST")["id"]
        for _ in range(5):
            try:
                wait(cid)
                break
            except SystemExit as e:
                if "処理に失敗" in str(e):
                    raise
    elif meta.get("image"):
        cid = call("v1.0/me/threads", {"media_type": "IMAGE", "image_url": pick(meta["image"], meta.get("raw")), "text": meta["text"][:500]}, "POST")["id"]
    else:                     # 文章だけ(オープン・延期の速報など。2026-12-09〜)
        cid = call("v1.0/me/threads", {"media_type": "TEXT", "text": meta["text"][:500]}, "POST")["id"]
    wait(cid)
    mid = call("v1.0/me/threads_publish", {"creation_id": cid}, "POST")["id"]
    print(call(f"v1.0/{mid}", {"fields": "permalink"}).get("permalink") or f"投稿しました(ID {mid})")


def refresh():
    r = call("refresh_access_token", {"grant_type": "th_refresh_token"})
    if not r.get("access_token"):
        raise SystemExit("鍵を延長できませんでした")
    sys.stdout.write(r["access_token"])
    sys.stderr.write(f"延長しました(残り約{int(r.get('expires_in', 0)) // 86400}日)\n")


def check():
    u = call("v1.0/me", {"fields": "username,threads_profile_picture_url"})
    print(f"OK: Threads @{u.get('username')}")


def stats():
    # 数字だけ表示する(APIの応答そのものや次ページのURLは鍵を含むので出さない)
    def safe(path, params):
        try:
            return call(path, params)
        except SystemExit as e:
            print(f"  取得できず: {e}")
            return {}
    acc = safe("v1.0/me/threads_insights", {"metric": "views,likes,replies,reposts,followers_count"})
    for d in acc.get("data", []):
        v = d.get("total_value", {}).get("value")
        if v is None:
            v = sum(x.get("value", 0) for x in d.get("values", []))
        print(f"アカウント {d.get('name')}: {v}")
    posts = safe("v1.0/me/threads", {"fields": "id,timestamp,text,media_type,permalink", "limit": 50})
    print("投稿日時(UTC)\t種類\t閲覧\tいいね\t返信\tリポスト\t引用\t共有\t冒頭")
    for p in posts.get("data", []):
        ins = safe(f"v1.0/{p['id']}/insights", {"metric": "views,likes,replies,reposts,quotes,shares"})
        m = {d["name"]: (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value")) for d in ins.get("data", [])}
        head = (p.get("text") or "").replace(chr(10), " ")[:24]
        print("\t".join(str(x) for x in [p.get("timestamp", "")[:16], p.get("media_type"), m.get("views"), m.get("likes"),
                                          m.get("replies"), m.get("reposts"), m.get("quotes"), m.get("shares"), head]))


def record():
    """毎晩、数字だけを data/threads_insights/ のCSVに追記する(本文は書かない。公開リポジトリのため)"""
    import csv
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M")
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "threads_insights")
    os.makedirs(out, exist_ok=True)

    def add(name, cols, rows):
        f = os.path.join(out, name)
        new = not os.path.exists(f)
        with open(f, "a", encoding="utf-8", newline="") as fp:
            w = csv.writer(fp)
            if new:
                w.writerow(cols)
            w.writerows(rows)
    acc = call("v1.0/me/threads_insights", {"metric": "views,likes,replies,reposts,quotes,followers_count"})
    vals = {}
    for d in acc.get("data", []):
        v = d.get("total_value", {}).get("value")
        vals[d["name"]] = v if v is not None else sum(x.get("value", 0) for x in d.get("values", []))
    keys = ["views", "likes", "replies", "reposts", "quotes", "followers_count"]
    add("account.csv", ["記録日時"] + keys, [[now] + [vals.get(k, "") for k in keys]])
    posts = call("v1.0/me/threads", {"fields": "id,timestamp,media_type,permalink", "limit": 100}).get("data", [])
    mk = ["views", "likes", "replies", "reposts", "quotes", "shares"]
    rows = []
    for p in posts:
        try:
            ins = call(f"v1.0/{p['id']}/insights", {"metric": ",".join(mk)})
        except SystemExit:
            continue
        m = {d["name"]: (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value")) for d in ins.get("data", [])}
        rows.append([now, p["id"], p.get("timestamp", ""), p.get("media_type", ""), p.get("permalink", "")] + [m.get(k, "") for k in mk])
    add("media.csv", ["記録日時", "id", "投稿日時UTC", "種類", "URL"] + mk, rows)
    print(f"記録しました(投稿{len(rows)}件)")


if __name__ == "__main__":
    {"post": lambda: post(sys.argv[2]), "refresh": refresh, "check": check, "stats": stats, "record": record}[sys.argv[1]]()
