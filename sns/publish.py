"""確認用のIssueに書かれた画像と本文を、Instagramに投稿する(オーナーが「OK」とコメントしたときだけ動く)。

使い方: python sns/publish.py <issue本文のファイル>
必要な環境変数: IG_TOKEN(instagram_content_publish の許可を含む鍵。GitHubシークレット)
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tags import limit  # noqa: E402

API = "https://graph.facebook.com/v27.0/"
IG_USER = "17841415921507460"   # tokai_ski_snowboard


def call(path, params, method="GET"):
    params = dict(params, access_token=os.environ["IG_TOKEN"])
    data = urllib.parse.urlencode(params).encode()
    url = API + path + ("" if method == "POST" else "?" + data.decode())
    req = urllib.request.Request(url, data=data if method == "POST" else None, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            msg = json.loads(body)["error"]["message"]
        except Exception:
            msg = body[:300]
        raise SystemExit(f"InstagramのAPIがエラーを返しました: {msg}")


def parse(body):
    body = body.replace(chr(13) + chr(10), chr(10))
    m = re.search(r"<!--SNS (\{.*?\}) -->", body, re.S)
    if not m:
        raise SystemExit("投稿の情報が見つかりません")
    meta = json.loads(m.group(1))
    c = re.search(r"### 本文\s*```text\n(.*?)\n```", body, re.S)
    meta["caption"] = limit(c.group(1).strip()) if c else ""   # ハッシュタグは5個まで
    return meta


def reachable(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20) as r:
            return r.status == 200 and "image" in r.headers.get("Content-Type", "")
    except Exception:
        return False


def check():
    """投稿はせずに、鍵が使えるか・投稿の枠が残っているかだけ確かめる"""
    u = call(IG_USER, {"fields": "username,followers_count,media_count"})
    lim = call(f"{IG_USER}/content_publishing_limit", {"fields": "quota_usage,config"})
    q = (lim.get("data") or [{}])[0]
    print(f"OK: @{u.get('username')} フォロワー{u.get('followers_count')} 投稿{u.get('media_count')} / 24時間の投稿枠 {q.get('quota_usage')}/{(q.get('config') or {}).get('quota_total')}")


def wait(cid, tries=30, what="画像"):
    for _ in range(tries):          # Instagram側で画像・動画の処理が終わるのを待つ
        st = call(cid, {"fields": "status_code,status"})
        if st.get("status_code") == "FINISHED":
            return
        if st.get("status_code") == "ERROR":
            raise SystemExit(f"Instagram側で{what}の処理に失敗しました: {st.get('status', '')}")
        time.sleep(4 if what == "画像" else 10)
    raise SystemExit(f"Instagram側の{what}の処理が時間内に終わりませんでした")


def pick(url, raw):
    if not reachable(url):          # GitHub Pagesへの反映待ちなら、少し待つ
        time.sleep(60)
        if not reachable(url):
            return raw
    return url


def check_audio(words):
    """Instagramの曲(Audio API。第三者利用が許可された曲だけ)を検索できるかだけ確かめる。投稿はしない"""
    for q in words or [""]:
        p = {"audio_type": "music", "user_id": IG_USER}
        if q:
            p["search_query"] = q
        items = call("ig_audio", p).get("audio") or []
        print(f"検索「{q or '(人気の曲)'}」: {len(items)}曲")
        for a in items[:8]:
            print(f"  {a.get('audio_id')} | {a.get('title')} / {a.get('display_artist')} | {int(a.get('duration_in_ms') or 0) // 1000}秒")


def check_online():
    """フォロワーがInstagramを開いている時間帯(online_followers、直近の日ごと・1時間ごとの人数)。数字だけ出す"""
    try:
        d = call(f"{IG_USER}/insights", {"metric": "online_followers", "period": "lifetime"})
    except SystemExit as e:
        return print("online_followers は取れませんでした:", e)
    tot = [0] * 24
    for v in (d.get("data") or [{}])[0].get("values", []):
        for h, n in (v.get("value") or {}).items():   # 時刻は太平洋時間(UTC-8)
            tot[(int(h) + 17) % 24] += n or 0
        print(v.get("end_time", "")[:10], sum((v.get("value") or {}).values()))
    for h in range(24):
        print(f"日本時間 {h:02d}時: {tot[h]}")


def main():
    if sys.argv[1] == "--check-online":
        return check_online()
    if sys.argv[1] == "--check":
        return check()
    if sys.argv[1] == "--check-audio":
        return check_audio(sys.argv[2:])
    if sys.argv[1] == "--check-reel":   # 動画を受け付けるかだけ試す(公開はしない。作った下書きは24時間で消える)
        p = {"media_type": "REELS", "video_url": sys.argv[2], "caption": "test"}
        if len(sys.argv) > 3:       # 曲を付けたときも受け付けるか
            p["audio_configuration"] = json.dumps({"audio_id": sys.argv[3], "audio_volume": 80, "video_volume": 1})
        cid = call(f"{IG_USER}/media", p, "POST")["id"]
        wait(cid, 60, "動画")
        return print("OK: この動画はリールとして受け付けられました(公開はしていません)" + (" 曲つき" if len(sys.argv) > 3 else ""))
    meta = parse(open(sys.argv[1], encoding="utf-8").read())
    if meta["kind"] == "reel":      # リール(動画。docs/reel/ig/ の1080x1920、無音のAAC入り)
        params = {"media_type": "REELS", "video_url": meta["video"], "caption": meta["caption"][:2200],
                  "share_to_feed": "true"}
        if meta.get("cover"):
            params["cover_url"] = meta["cover"]
        if meta.get("location_id"):   # 位置情報(FacebookページのID。2026-12-16 Muse改善案。ストーリーズには付けられない)
            params["location_id"] = meta["location_id"]
        if meta.get("audio_id"):      # Instagramの曲(Audio API。2026-12-19 オーナー承認「B」)
            params["audio_configuration"] = json.dumps({"audio_id": str(meta["audio_id"]),
                                                        "audio_volume": int(meta.get("audio_volume", 80)),
                                                        "video_volume": 1})
        cid = call(f"{IG_USER}/media", params, "POST")["id"]
        wait(cid, 60, "動画")       # 最大10分
        mid = call(f"{IG_USER}/media_publish", {"creation_id": cid}, "POST")["id"]
        print(call(mid, {"fields": "permalink"}).get("permalink", "") or f"投稿しました(ID {mid})")
        return
    images = meta.get("images")
    if images and len(images) > 1:  # カルーセル(複数枚の投稿。最大10枚)
        raws = meta.get("raws") or images
        kids = []
        for u, r in list(zip(images, raws))[:10]:
            k = call(f"{IG_USER}/media", {"image_url": pick(u, r), "is_carousel_item": "true"}, "POST")["id"]
            wait(k)
            kids.append(k)
        cid = call(f"{IG_USER}/media", {"media_type": "CAROUSEL", "children": ",".join(kids),
                                        "caption": meta["caption"][:2200]}, "POST")["id"]
    else:
        params = {"image_url": pick(meta["image"], meta["raw"])}
        if meta["kind"] == "story":
            params["media_type"] = "STORIES"
        else:
            params["caption"] = meta["caption"][:2200]
            if meta.get("location_id"):
                params["location_id"] = meta["location_id"]
        cid = call(f"{IG_USER}/media", params, "POST")["id"]
    wait(cid)
    mid = call(f"{IG_USER}/media_publish", {"creation_id": cid}, "POST")["id"]
    link = call(mid, {"fields": "permalink"}).get("permalink", "")
    print(link or f"投稿しました(ID {mid})")


if __name__ == "__main__":
    main()
