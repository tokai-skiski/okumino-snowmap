"""気象庁「今後の雪」(解析積雪深・解析降雪量・降雪短時間予報)を、スキー場の場所ごとに読み取る(2026-12-12 試作)。

気象庁のタイル画像(1km四方ごとの色)を、スキー場のリフトの乗り場・降り場の位置で読み、凡例の色から量の範囲に直す。
私たちの予想ではなく、気象庁の発表をスキー場ごとに読み替えたもの(気象業務法。独自の予想は出さない)。
出典:気象庁「今後の雪」https://www.jma.go.jp/bosai/snow/

出力:docs/jma_snow.json(最新)、data/jma_snow_log.csv(毎回追記)
"""
import csv, io, json, math, os, sys, urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://www.jma.go.jp/bosai/jmatile/data/snow"
JST = timezone(timedelta(hours=9))
Z = 10                      # 気象庁のタイルの一番細かい段(1画素 約125m。データは1km四方)
UA = {"User-Agent": "Mozilla/5.0 (okumino-snowmap)"}

# スキー場ごとのリフトの乗り場・降り場(OpenStreetMap。データ/動画/map_*/ から取り出したもの)
RESORTS = {
    "takasu": ("高鷲スノーパーク", [(35.99783, 136.87596), (35.99746, 136.84873), (35.99366, 136.86717), (35.99829, 136.84953)]),
    "dyna": ("ダイナランド", [(35.98979, 136.8706), (35.99142, 136.85635)]),
    "washi": ("鷲ヶ岳スキー場", [(35.9444, 136.9196), (35.945, 136.93465)]),
    "whitepia": ("ホワイトピアたかす", [(35.95544, 136.93546), (35.95241, 136.93993)]),
    "hirugano": ("ひるがの高原スキー場", [(36.00515, 136.90864), (36.00642, 136.9187)]),
    "meiho": ("めいほうスキー場", [(35.94235, 137.04249), (35.95107, 137.03146)]),
    "wing": ("ウイングヒルズ白鳥リゾート", [(35.96568, 136.80344), (35.98095, 136.81891)]),
    "swp": ("スノーウェーブパーク白鳥高原", [(35.95746, 136.8046), (35.9499, 136.799)]),
    "okuibuki": ("グランスノー奥伊吹", [(35.52147, 136.38652), (35.52058, 136.38914)]),
}
_ends = os.path.join(HERE, "sns", "_lift_ends.json")
if os.path.exists(_ends):           # 全部のリフトの端(あれば)
    for k, pts in json.load(open(_ends, encoding="utf-8")).items():
        if k in RESORTS and pts:
            RESORTS[k] = (RESORTS[k][0], [tuple(p) for p in pts])

# 凡例(気象庁 images/legend_normal_*.svg、2026-12-12確認)。色 → (下限, 上限)。上限 None は「以上」
C = [(180, 0, 104), (255, 40, 0), (255, 153, 0), (255, 245, 0), (0, 65, 255), (33, 140, 255), (160, 210, 255), (240, 240, 248)]
LEGEND = {
    "snowd": [200, 150, 100, 50, 20, 5, 0],                 # 積雪の深さ(cm)
    "snowf03h": None, "snowf06h": [40, 30, 25, 20, 15, 10, 5, 0], "snowf12h": None,
    "snowf24h": [70, 60, 50, 40, 30, 20, 10, 0], "snowf48h": None, "snowf72h": None,
}


def get(url, raw=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        b = r.read()
    return b if raw else json.loads(b)


def legend(el):
    """凡例の段の値を気象庁のSVGから読む(なければ手で書いた値)"""
    if LEGEND.get(el):
        return LEGEND[el]
    import re
    s = get(f"https://www.jma.go.jp/bosai/snow/images/legend_normal_{el}.svg", raw=True).decode("utf-8")
    v = [int(x) for x in re.findall(r">(\d+)</text", s)]
    LEGEND[el] = v + [0]
    return LEGEND[el]


_tiles = {}


def pixel(bt, vt, el, lat, lon):
    n = 2 ** Z
    fx = (lon + 180) / 360 * n
    fy = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n
    key = (bt, vt, el, int(fx), int(fy))
    if key not in _tiles:
        from PIL import Image
        try:
            b = get(f"{BASE}/{bt}/none/{vt}/surf/{el}/{Z}/{int(fx)}/{int(fy)}.png", raw=True)
            _tiles[key] = Image.open(io.BytesIO(b)).convert("RGBA")
        except Exception:
            _tiles[key] = None
    im = _tiles[key]
    if im is None:
        return None
    return im.getpixel((min(255, int((fx % 1) * 256)), min(255, int((fy % 1) * 256))))


def value(px, el):
    """画素の色 → (下限, 上限)。透明は0(雪なし・降らない)"""
    if px is None:
        return None
    if px[3] < 128:
        return (0, 0)
    lv = legend(el)
    cols = C[:len(lv)]
    d = [sum((a - b) ** 2 for a, b in zip(px[:3], c)) for c in cols]
    i = min(range(len(cols)), key=lambda k: d[k])
    if d[i] > 600:                 # 凡例にない色(境界の線など)
        return None
    lo = lv[i]
    hi = lv[i - 1] if i > 0 else None
    return (lo, hi)


def label(v, unit="cm"):
    if v is None:
        return "—"
    lo, hi = v
    if hi == 0:
        return "0"
    if hi is None:
        return f"{lo}{unit}以上"
    if lo == 0:
        return f"{hi}{unit}未満"
    return f"{lo}〜{hi}{unit}"


def summarize(bt, vt, el, pts):
    """リフトの端のうち、一番多い所と少ない所"""
    vs = [v for v in (value(pixel(bt, vt, el, la, lo), el) for la, lo in pts) if v is not None]
    if not vs:
        return None
    key = lambda v: (v[0], v[1] if v[1] is not None else 9999)
    return {"min": min(vs, key=key), "max": max(vs, key=key)}


# 早期注意情報(警報級の可能性)。奥美濃8か所=岐阜県美濃地方(郡上市)、奥伊吹=滋賀県北部
PROB_AREAS = [("210000", "210010", "岐阜県美濃地方(奥美濃)"), ("250000", "250020", "滋賀県北部(奥伊吹)")]


def probability():
    """雪の警報級の可能性(高・中)を、期間ごとに。空欄はなし(気象庁は［高］［中］のときだけ書く)"""
    res = []
    for office, code, nm in PROB_AREAS:
        try:
            D = get(f"https://www.jma.go.jp/bosai/probability/data/probability/r8/{office}.json")
        except Exception as e:
            res.append({"area": nm, "error": str(e)[:80]}); continue
        items, text, rep = [], "", D[0].get("reportDatetime", "")
        for blk in D:
            for ts in blk["timeSeries"]:
                tds = ts.get("timeDefineArray") or [{"dateTime": t, "duration": ""} for t in ts["timeDefines"]]
                for a in ts["areas"]:
                    if a.get("code") != code:
                        continue
                    text = a.get("text") or text
                    for pr in a.get("properties", []):
                        if pr.get("type", "").startswith("雪の警報級"):
                            for td, v in zip(tds, pr.get("probabilities", [])):
                                items.append({"time": td["dateTime"][:16].replace("T", " "), "duration": td.get("duration", ""), "level": v})
        res.append({"area": nm, "report": rep[:16].replace("T", " "), "text": text, "snow": items,
                    "url": f"https://www.jma.go.jp/bosai/probability/#area_type=offices&area_code={office}"})
    return res


def main():
    T = get(f"{BASE}/targetTimes.json")
    ana = max((x for x in T if x["basetime"] == x["validtime"]), key=lambda x: x["validtime"])
    bt = ana["basetime"]
    fc = [x for x in T if x["basetime"] == bt and x["validtime"] > bt]
    fc6 = max(fc, key=lambda x: x["validtime"]) if fc else None
    utc = lambda s: datetime.strptime(s, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).astimezone(JST)
    out = {"source": "気象庁「今後の雪」(解析積雪深・解析降雪量・降雪短時間予報)を各スキー場のリフトの位置で読み取り",
           "source_url": "https://www.jma.go.jp/bosai/snow/",
           "analysis_time": utc(bt).strftime("%Y-%m-%d %H:%M"),
           "forecast_until": utc(fc6["validtime"]).strftime("%Y-%m-%d %H:%M") if fc6 else None,
           "resorts": {}}
    rows = []
    for rid, (nm, pts) in RESORTS.items():
        r = {"name": nm}
        for el, key, b, v in (("snowd", "depth", bt, bt), ("snowf24h", "fall24h", bt, bt), ("snowf72h", "fall72h", bt, bt),
                              ("snowf06h", "next6h", bt, fc6["validtime"] if fc6 else None)):
            if v is None:
                continue
            s = summarize(b, v, el, pts)
            r[key] = {"min": label(s["min"]), "max": label(s["max"]), "raw": [s["min"], s["max"]]} if s else None
        out["resorts"][rid] = r
        rows.append([out["analysis_time"], rid] + [(r.get(k) or {}).get(m, "") for k in ("depth", "fall24h", "fall72h", "next6h") for m in ("min", "max")])
        print(nm, " / ".join(f"{k}:{(r.get(k) or {}).get('min')}〜{(r.get(k) or {}).get('max')}" for k in ("depth", "fall24h", "next6h")))
    out["probability"] = probability()
    json.dump(out, open(os.path.join(HERE, "docs", "jma_snow.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log = os.path.join(HERE, "data", "jma_snow_log.csv")
    new = not os.path.exists(log)
    seen = set()
    if not new:
        seen = {(x[0], x[1]) for x in csv.reader(open(log, encoding="utf-8"))}
    with open(log, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["analysis_time", "resort", "depth_min", "depth_max", "fall24h_min", "fall24h_max", "fall72h_min", "fall72h_max", "next6h_min", "next6h_max"])
        for x in rows:
            if (x[0], x[1]) not in seen:
                w.writerow(x)


if __name__ == "__main__":
    main()
