"""雪の予報の答え合わせ(2026-12-23)。scrape.yml の中で jma_snow.py のあとに動く。
予報も実際の量も気象庁の発表を使い、私たちの予想は入れない。出典:気象庁ホームページ(加工して作成)

  data/snow_fc_log.csv    予報の記録(対象日ごと、発表が変わるたび)
  data/snow_info_log.csv  「大雪に関する情報」など、雪の気象情報の本文
  data/snow_check.csv     A 前日夕方の予報 と 当日0〜24時の降雪量(スキー場ごと)
  data/snow_check6h.csv   B 6時間先までの降雪予報 と 6時間後の実際(スキー場ごと)
  data/snow_fc_mesh.csv   C 天気分布予報(5km四方・3時間ごと)の、明日1日の降雪量。前日17時の発表
  data/snow_check_mesh.csv C と 当日0〜24時の降雪量(スキー場ごと)
  data/snow_check_summary.md  まとめ(毎回作り直す)
実際の量は気象庁の「解析降雪量」(観測と計算から推定した1km四方の値)。その場で測った値ではない。
"""
import collections, csv, os, re
from datetime import datetime, timedelta, timezone
import jma_snow as J

D = os.path.join(J.HERE, "data")
JST = J.JST
AREAS = {"美濃": ("210000", "210010"), "飛騨": ("210000", "210020"), "滋賀北部": ("250000", "250020")}
AREA = lambda rid: "滋賀北部" if rid == "okuibuki" else "美濃"
BIG = 20       # 「まとまった雪」の目安(24時間、cm)。投稿の条件に合わせた自分たちの区切りで、警報の基準ではない
FC = ["report", "target", "area", "text", "heavy"]
CH = ["date", "resort", "area", "report", "text", "hida_text", "heavy", "actual24h", "source", "official_diff_cm", "result", "result_big"]
C6 = ["base", "valid", "resort", "forecast", "actual", "diff_steps", "result"]
STEPS = {0: 0, 0.1: 1, 5: 2, 10: 3, 15: 4, 20: 5, 25: 6, 30: 7, 40: 8}   # 6時間降雪の凡例の段


def read(n):
    p = os.path.join(D, n)
    return list(csv.DictReader(open(p, encoding="utf-8-sig", newline=""))) if os.path.exists(p) else []


def add(n, cols, rows):
    p = os.path.join(D, n); new = not os.path.exists(p)
    if rows or new:
        with open(p, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, cols)
            if new: w.writeheader()
            w.writerows(rows)


def low(lb):
    """表示("10cm未満" など) → 下限。雪なし=0、少し=0.1、不明=None"""
    if lb in ("", "—", None): return None
    if lb == "0": return 0
    if "未満" in lb: return 0.1
    return int(re.match(r"\d+", lb).group())


def forecasts():
    rows, cache = [], {}
    prob = {p["area"]: p for p in J.probability()}
    for nm, (office, code) in AREAS.items():
        if office not in cache: cache[office] = J.get(f"https://www.jma.go.jp/bosai/forecast/data/forecast/{office}.json")
        d = cache[office][0]; ts = d["timeSeries"][0]
        a = next(x for x in ts["areas"] if x["area"]["code"] == code)
        p = next((v for k, v in prob.items() if nm[:2] in k), {})
        for t, x in zip(ts["timeDefines"], a["weathers"]):
            lv = {i["level"] for i in p.get("snow", []) if i["time"][:10] == t[:10]} & {"高", "中"}
            heavy = "不明" if "error" in p else "対象外" if nm == "飛騨" else "高" if "高" in lv else "中" if "中" in lv else ""
            rows.append(dict(report=d["reportDatetime"][:16].replace("T", " "), target=t[:10], area=nm,
                             text=re.sub(r"\s+", " ", x), heavy=heavy))
    old = {(r["report"], r["target"], r["area"], r["heavy"]) for r in read("snow_fc_log.csv")}
    add("snow_fc_log.csv", FC, [r for r in rows if (r["report"], r["target"], r["area"], r["heavy"]) not in old])


def infos(codes=("210000", "250000", "010400", "010600"), save=True):
    """岐阜県・滋賀県・東海地方・近畿地方の、雪の気象情報(降雪量の見込みが文章で載る)"""
    B = "https://www.jma.go.jp/bosai/information/data/r8/"      # r8 のない古い場所は2026-05で更新が止まっている
    old = {r["id"] for r in read("snow_info_log.csv")} if save else set(); rows = []
    for x in J.get(B + "information.json"):
        if "雪" not in x["headTitle"] or x["jsonName"] in old or not set(codes) & set(x.get("areaCodes") or [x["areaCode"]]): continue
        t = J.get(B + "denbun/" + x["jsonName"] + ".json")
        body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (t.get("headlineText") or "") + " " + (t.get("commentText") or ""))).strip()
        body = body.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
        rows.append(dict(id=x["jsonName"], report=x["reportDatetime"][:16].replace("T", " "), title=x["headTitle"],
                         amounts=" / ".join(re.findall(r"[^ 。]{0,25} ?\d+(?:から\d+)?センチ", body)), text=body[:3000]))
    if save: add("snow_info_log.csv", ["id", "report", "title", "amounts", "text"], rows)
    return rows


def analysis(t, el, rid):
    bt = t.astimezone(timezone.utc).strftime("%Y%m%d%H%M%S")
    s = J.summarize(bt, bt, el, J.RESORTS[rid][1])
    return J.label(s["max"]) if s else None


def daily(now):
    done = {(r["date"], r["resort"]) for r in read("snow_check.csv")}
    fc, log, snow = read("snow_fc_log.csv"), read("jma_snow_log.csv"), read("snow_log.csv")
    old = [dict(report=r["forecast_report"], text=re.sub(r"\s+", " ", r["tomorrow_text"]), area="美濃", heavy="不明",
                target=(datetime.strptime(r["forecast_report"][:10], "%Y-%m-%d") + timedelta(1)).strftime("%Y-%m-%d"))
           for r in read("jma_log.csv") if r["forecast_report"] and r["tomorrow_text"]]
    rows = []; day = datetime(2026, 12, 13, tzinfo=JST)
    while day + timedelta(1, hours=1) <= now:
        ds, nxt = day.strftime("%Y-%m-%d"), day + timedelta(1)
        def pick(area):         # 前の日のうちに出た、一番新しい予報
            c = [r for r in fc + old if r["target"] == ds and r["area"] == area and r["report"][:10] < ds]
            return max(c, key=lambda r: (r["report"], r["heavy"] != "不明"), default=None)
        for rid in J.RESORTS:
            f = pick(AREA(rid))
            if (ds, rid) in done or not f: continue
            act = src = None
            if now - nxt < timedelta(days=4): act, src = analysis(nxt, "snowf24h", rid), "0〜24時"
            if act is None:     # 古くて取れない日は、翌朝いちばん早い記録(前の24時間)で代える
                c = [r for r in log if r["resort"] == rid and r["analysis_time"][:10] == nxt.strftime("%Y-%m-%d") and r["analysis_time"][11:13] < "09"]
                if c: r = min(c, key=lambda r: r["analysis_time"]); act, src = r["fall24h_max"], "翌朝" + r["analysis_time"][11:] + "までの24時間"
            v = low(act)
            if v is None:
                if now - nxt < timedelta(days=4): continue      # 次の回でもう一度
                act, src = "", "取れず"
            def depth(d):       # 公式発表の積雪(その日の朝9時台まで)
                c = [r for r in snow if r["id"] == rid and r["snow_cm"] and r["generated"][:10] == d.strftime("%Y-%m-%d") and r["generated"][11:13] < "10"]
                return float(c[-1]["snow_cm"]) if c else None
            a, b = depth(day), depth(nxt)
            said = "雪" in f["text"]
            res = "" if v is None else ("当たり(雪)" if v else "空振り") if said else ("見逃し" if v else "当たり(雪なし)")
            heavy = f["heavy"] in ("高", "中")
            big = "" if v is None or f["heavy"] == "不明" else {(1, 1): "当たり", (1, 0): "空振り", (0, 1): "見逃し", (0, 0): "なし"}[heavy, v >= BIG]
            h = pick("飛騨")
            rows.append(dict(date=ds, resort=rid, area=AREA(rid), report=f["report"], text=f["text"], hida_text=h["text"] if h and rid != "okuibuki" else "",
                             heavy=f["heavy"], actual24h=act, source=src, official_diff_cm="" if a is None or b is None else round(b - a), result=res, result_big=big))
        day = nxt
    add("snow_check.csv", CH, rows)


def six(now):
    done = {(r["base"], r["resort"]) for r in read("snow_check6h.csv")}; rows = []
    for r in read("jma_snow_log.csv"):
        t = datetime.strptime(r["analysis_time"], "%Y-%m-%d %H:%M").replace(tzinfo=JST); v = t + timedelta(hours=6)
        if (r["analysis_time"], r["resort"]) in done or not v + timedelta(minutes=40) < now < v + timedelta(days=3): continue
        f, act = low(r["next6h_max"]), analysis(v, "snowf06h", r["resort"])
        if f is None or low(act) is None: continue
        k = STEPS[f] - STEPS[low(act)]
        res = "雪なし" if not f and not low(act) else "見逃し" if not f else "空振り" if not low(act) else "同じ段" if k == 0 else "予報が多め" if k > 0 else "予報が少なめ"
        rows.append(dict(base=r["analysis_time"], valid=v.strftime("%Y-%m-%d %H:%M"), resort=r["resort"], forecast=r["next6h_max"], actual=act, diff_steps=k, result=res))
    add("snow_check6h.csv", C6, rows)


W = "https://www.jma.go.jp/bosai/jmatile/data/wdist"
S3 = [((0, 65, 255), (6, None)), ((33, 140, 255), (3, 5)), ((160, 210, 255), (1, 2))]     # 気象庁の凡例(3時間、cm)。2026-12-23確認
FM = ["report", "target", "resort", "steps", "lo", "hi", "label"]
CM = ["date", "resort", "report", "forecast", "actual24h", "result"]


def rng(lo, hi): return "0" if not lo else f"{lo}cm以上" if hi is None else f"{lo}〜{hi}cm"


def mesh(day, rids=None):
    """day の前日17時の発表から、day の0〜24時の降雪量(3時間×8回)を足す。まだ/もう無いときは None。
    画像は1画素約2kmの粗い段(1枚で9か所が入り、古い発表も残りやすい)。5km四方の平均なので、リフトの端を含むマスのうち合計が一番多い所を使う"""
    import io
    from PIL import Image
    bt = (day - timedelta(hours=7)).astimezone(timezone.utc).strftime("%Y%m%d%H%M%S"); z = 6; n = 2 ** z; tiles, out = {}, {}
    for rid in rids or J.RESORTS:
        best = None
        for la, lo in J.RESORTS[rid][1]:
            x, y = (lo + 180) / 360 * n, (1 - J.math.asinh(J.math.tan(J.math.radians(la))) / J.math.pi) / 2 * n; st = []
            for h in range(3, 25, 3):
                k = ((day + timedelta(hours=h)).astimezone(timezone.utc).strftime("%Y%m%d%H%M%S"), int(x), int(y))
                if k not in tiles:
                    try: tiles[k] = Image.open(io.BytesIO(J.get(f"{W}/{bt}/none/{k[0]}/surf/s3/{z}/{k[1]}/{k[2]}.png", raw=True))).convert("RGBA")
                    except J.urllib.error.HTTPError as e:
                        if e.code == 404: return None
                        raise
                q = tiles[k].getpixel((int(x % 1 * 256), int(y % 1 * 256)))
                if q[3] < 128: st.append((0, 0)); continue
                c = min(S3, key=lambda c: sum((a - b) ** 2 for a, b in zip(q, c[0])))
                if sum((a - b) ** 2 for a, b in zip(q, c[0])) > 600: raise ValueError(f"凡例にない色 {q}")
                st.append(c[1])
            t = (sum(a for a, _ in st), None if any(b is None for _, b in st) else sum(b for _, b in st), st)
            if best is None or (t[0], t[1] is None, t[1] or 0) > (best[0], best[1] is None, best[1] or 0): best = t
        out[rid] = best
    return out


def tomorrow(now):
    done = {r["target"] for r in read("snow_fc_mesh.csv")}; rows = []
    for d in range(-4, 2):
        day = (now + timedelta(d)).replace(hour=0, minute=0, second=0, microsecond=0); ds = day.strftime("%Y-%m-%d")
        if ds in done or now < day - timedelta(hours=6, minutes=50): continue
        for rid, (lo, hi, st) in (mesh(day) or {}).items():
            rows.append(dict(report=(day - timedelta(hours=7)).strftime("%Y-%m-%d %H:%M"), target=ds, resort=rid, steps=" ".join("0" if not a else f"{a}+" if b is None else f"{a}-{b}" for a, b in st),
                             lo=lo, hi="" if hi is None else hi, label=rng(lo, hi)))
    add("snow_fc_mesh.csv", FM, rows)
    act = {(r["date"], r["resort"]): r["actual24h"] for r in read("snow_check.csv") if r["actual24h"]}; seen = {(r["date"], r["resort"]) for r in read("snow_check_mesh.csv")}; rows = []
    for r in read("snow_fc_mesh.csv"):
        k = (r["target"], r["resort"])
        if k in seen or k not in act: continue
        a = act[k]; al = low(a); m = re.search(r"〜(\d+)", a); ah = 0 if not al else 10 if "未満" in a else int(m.group(1)) if m else None
        fl, fh = int(r["lo"]), int(r["hi"]) if r["hi"] else None
        res = "雪なし" if not fl and not al else "見逃し" if not fl else "空振り" if not al else "予報が少なめ" if fh is not None and fh < al else "予報が多め" if ah is not None and fl >= ah else "幅が合う"
        rows.append(dict(date=k[0], resort=k[1], report=r["report"], forecast=r["label"], actual24h=a, result=res))
    add("snow_check_mesh.csv", CM, rows)


def summary(now):
    A = [r for r in read("snow_check.csv") if r["result"]]; B = read("snow_check6h.csv")
    nm = {k: v[0] for k, v in J.RESORTS.items()}; cnt = lambda rs, k="result": collections.Counter(r[k] for r in rs)
    o = ["# 雪の予報の答え合わせ", "", f"{now:%Y-%m-%d %H:%M} 更新。予報・実際とも気象庁の発表(加工して作成)。実際=解析降雪量(推定値)、リフトの端で一番多い所。",
         "**同じ雪を9か所で数えているので、件数より「日数」で見る。** 雪の降った日が10日になるまでは傾向を言わない。",
         "Aの天気予報は「美濃地方」全体(平野を含む)のもの。山だけ雪の日は「見逃し」になるが、予報が外れたという意味ではない。", "",
         "## A 前日の天気予報に「雪」があったか", "", f"日数 {len({r['date'] for r in A})}日、うちどこかで雪が積もった日 {len({r['date'] for r in A if low(r['actual24h'])})}日", "",
         "| スキー場 | 当たり(雪) | 当たり(雪なし) | 空振り | 見逃し |", "|---|---|---|---|---|"]
    for k in nm:
        c = cnt([r for r in A if r["resort"] == k]); o.append(f"| {nm[k]} | " + " | ".join(str(c[x]) for x in ("当たり(雪)", "当たり(雪なし)", "空振り", "見逃し")) + " |")
    H = [r for r in A if r["hida_text"]]
    ok = lambda k: sum(("雪" in r[k]) == bool(low(r["actual24h"])) for r in H)
    o += ["", f"奥美濃は、美濃地方と飛騨地方のどちらの予報が合うか:美濃 {ok('text')}/{len(H)}、飛騨 {ok('hida_text')}/{len(H)}", "",
          f"## 大雪(警報級の可能性「高」「中」)と、24時間{BIG}cm以上", "", "、".join(f"{k} {v}" for k, v in cnt([r for r in A if r["result_big"]], "result_big").items()) or "まだなし", "",
          "## 日ごと", "", "| 日 | 前日の予報(美濃) | 一番多かった所 |", "|---|---|---|"]
    for d in sorted({r["date"] for r in A}, reverse=True)[:30]:
        rs = [r for r in A if r["date"] == d]; m = max(rs, key=lambda r: low(r["actual24h"])); t = next((r["text"] for r in rs if r["area"] == "美濃"), "")
        o.append(f"| {d} | {t} | {'雪なし' if not low(m['actual24h']) else nm[m['resort']] + ' ' + m['actual24h']} |")
    c = cnt(B); n = sum(v for k, v in c.items() if k != "雪なし")
    o += ["", "## B 6時間先までの降雪予報", "", f"雪が予報された、または降った回 {n}回(ほかに雪なし {c['雪なし']}回)", ""] + [f"- {k}:{c[k]}回" for k in ("同じ段", "予報が多め", "予報が少なめ", "空振り", "見逃し")]
    M = read("snow_check_mesh.csv"); c = cnt(M)
    o += ["", "## C 前日17時の「明日の降雪量」(天気分布予報)", "", "予報は5km四方の平均、実際は1km四方で一番多い所なので、実際のほうが多く出やすい。「幅が合う」=予報の幅と実際の幅が重なる。", "",
          f"日数 {len({r['date'] for r in M})}日、うち雪が予報された、または降った日 {len({r['date'] for r in M if r['result'] != '雪なし'})}日", ""] + [f"- {k}:{c[k]}回" for k in ("幅が合う", "予報が多め", "予報が少なめ", "空振り", "見逃し", "雪なし")]
    if c.total() - c["雪なし"]: o += ["", "| 日 | スキー場 | 予報 | 実際 | 結果 |", "|---|---|---|---|---|"] + [f"| {r['date']} | {nm[r['resort']]} | {r['forecast']} | {r['actual24h']} | {r['result']} |" for r in reversed(M) if r["result"] != "雪なし"][:60]
    open(os.path.join(D, "snow_check_summary.md"), "w", encoding="utf-8").write("\n".join(o) + "\n")


if __name__ == "__main__":
    now = datetime.now(JST); bad = 0
    for f in (forecasts, infos, lambda: daily(now), lambda: six(now), lambda: tomorrow(now), lambda: summary(now)):
        try: f()
        except Exception as e: bad = 1; print("失敗", type(e).__name__, str(e)[:150])
    raise SystemExit(bad)
