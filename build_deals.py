# -*- coding: utf-8 -*-
"""奥美濃・奥伊吹のイベント・お得情報カレンダーを作る。
元データ: data/deals.csv(公式サイトで確かめて手で書く)
出力: docs/stats/deals_calendar.html(GitHub Pages。記事に iframe で埋め込む。高さは postMessage tsos)
"""
import csv, json, datetime as dt, os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'data', 'deals.csv')
OUT = os.path.join(HERE, 'docs', 'stats', 'deals_calendar.html')

START, END = dt.date(2026, 12, 1), dt.date(2027, 4, 11)
RESORTS = [  # 表示順と色(地図の並びに合わせる)
    ('takasu', '高鷲スノーパーク', '#1f6fd1'), ('dyna', 'ダイナランド', '#0f9d8a'),
    ('washi', '鷲ヶ岳', '#7b4fd6'), ('whitepia', 'ホワイトピア', '#d9488f'),
    ('hirugano', 'ひるがの高原', '#e07a10'), ('meiho', 'めいほう', '#5a8f1f'),
    ('wing', 'ウイングヒルズ', '#c0392b'), ('swp', '白鳥高原', '#2c7fb8'),
    ('okuibuki', '奥伊吹', '#8a6d1f'),
    ('shop', '名古屋のショップ・展示会', '#55606e'),  # 2026-12-17〜 スキー場とは別の欄に出す
]
# 2026-27シーズンの祝日(内閣府)。1/11成人の日、3/22は春分の日の振替休日
HOLIDAYS = {'2027-01-01', '2027-01-11', '2027-02-11', '2027-02-23', '2027-03-21', '2027-03-22'}
WD = '月火水木金土日'


def dates_of(spec):
    out = set()
    for part in filter(None, (spec or '').split(';')):
        if '..' in part:
            a, b = (dt.date.fromisoformat(x) for x in part.split('..'))
            while a <= b:
                out.add(a); a += dt.timedelta(days=1)
        elif part != '祝日':
            out.add(dt.date.fromisoformat(part))
    return out


def expand(r):
    days = dates_of(r['dates'])
    w = r['weekdays']
    if w:
        a = dt.date.fromisoformat(r['start']); b = dt.date.fromisoformat(r['end'])
        want = set(range(5)) if w == '平日' else {WD.index(c) for c in w}
        d = a
        while d <= b:
            if d.weekday() in want and not (w == '平日' and d.isoformat() in HOLIDAYS):
                days.add(d)
            d += dt.timedelta(days=1)
    ex = dates_of(r['except'])
    if '祝日' in (r['except'] or ''):
        ex |= {dt.date.fromisoformat(x) for x in HOLIDAYS}
    return sorted(d for d in days - ex if START <= d <= END)


def main():
    rows = list(csv.DictReader(open(SRC, encoding='utf-8')))
    items = []
    for i, r in enumerate(rows):
        ds = expand(r)
        runs = []  # 曜日で決まらないもので4日以上続く期間は、初日(または今日)に「〜M/D」と1回だけ出す
        if not r['weekdays']:
            for x in ds:
                if runs and (x - runs[-1][1]).days == 1: runs[-1][1] = x
                else: runs.append([x, x])
            long = [[a.isoformat(), b.isoformat()] for a, b in runs if (b - a).days >= 3]
            short = [x.isoformat() for a, b in runs if (b - a).days < 3 for x in ds if a <= x <= b]
        else:
            long, short = [], [x.isoformat() for x in ds]
        items.append(dict(r=r['resort'], c=r['cat'], t=r['title'], d=r['detail'], u=r['src'],
                          w=r['weekdays'], days=short, runs=long))
    checked = max(r['checked'] for r in rows)
    data = dict(items=items, resorts=RESORTS, holidays=sorted(HOLIDAYS), start=START.isoformat(),
                end=END.isoformat(), checked=checked)
    html = TEMPLATE.replace('/*DATA*/', json.dumps(data, ensure_ascii=False))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write(html)
    print('wrote', OUT, len(items), 'items')


TEMPLATE = r'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>奥美濃・奥伊吹 イベント・お得情報カレンダー</title>
<style>
:root{--navy:#283c6e;--line:#dee4ee;--band:#f2f5fa;--gray:#6e788c;--sub:#96a0b4;--today:#e0245e;--sat:#145fc8;--sun:#d23c3c}
*{box-sizing:border-box}body{margin:0;font-family:"Noto Sans JP","Hiragino Kaku Gothic ProN","Hiragino Sans",Meiryo,sans-serif;color:#1d2433;background:#fff}
.wrap{max-width:760px;margin:0 auto;padding:12px 10px 16px}
h2{font-size:18px;margin:0 0 4px;color:var(--navy)}
.note{font-size:12px;color:var(--gray);line-height:1.6;margin:0 0 10px}
.bar{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px}
.chip{border:1px solid var(--line);background:#fff;border-radius:999px;padding:5px 10px;font-size:12.5px;cursor:pointer;color:#1d2433;font-family:inherit;line-height:1.2}
.chip[aria-pressed=true]{background:var(--navy);border-color:var(--navy);color:#fff}
.chip .dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:5px;vertical-align:1px}
.weekly{border:1px solid var(--line);border-radius:10px;overflow:hidden;margin:0 0 14px}
.weekly h3{margin:0;padding:8px 10px;font-size:14px;background:var(--band);color:var(--navy)}
.wrow{display:grid;grid-template-columns:52px 1fr;border-top:1px solid var(--line);font-size:13px}
.wrow .wd{padding:8px 0;text-align:center;font-weight:700;color:var(--navy);background:#fafbfd}
.wrow .wl{padding:6px 8px;display:flex;flex-direction:column;gap:4px}
.day{display:grid;grid-template-columns:58px 1fr;border-top:1px solid var(--line)}
.day .dd{padding:8px 4px;text-align:center;font-size:13px;font-weight:700;line-height:1.2}
.day .dd small{display:block;font-weight:400;font-size:11px;color:var(--gray)}
.day.sat .dd{color:var(--sat)}.day.sun .dd,.day.hol .dd{color:var(--sun)}
.day.today{background:#fff5f8}.day.today .dd::after{content:"今日";display:block;margin:3px auto 0;width:34px;font-size:10px;color:#fff;background:var(--today);border-radius:4px}
.day .dl{padding:6px 8px;display:flex;flex-direction:column;gap:4px;min-width:0}
.it{font-size:13px;line-height:1.45;border-left:4px solid #999;padding:2px 0 2px 7px}
.it b{font-weight:700}.it .rs{font-size:11.5px;color:var(--gray);margin-right:4px}
.it .tag{display:inline-block;font-size:10.5px;border-radius:3px;padding:0 4px;margin-right:4px;color:#fff;vertical-align:1px}
.tag.割引{background:#e07a10}.tag.イベント{background:#7b4fd6}.tag.営業{background:#2c7fb8}.tag.ショップ{background:#55606e}
.shops{border:1px solid var(--line);border-radius:10px;overflow:hidden;margin:16px 0 0}
.shops h3{margin:0;padding:8px 10px;font-size:14px;background:var(--band);color:var(--navy)}
.shops .sl{padding:6px 8px;display:flex;flex-direction:column;gap:6px}
.it .dt{display:block;font-size:12px;color:#4a5468}
.it a{color:inherit;font-size:11px;color:var(--sub)}
.month{font-size:15px;font-weight:700;color:var(--navy);padding:14px 2px 6px}
.list{border-bottom:1px solid var(--line)}
.more{display:block;margin:12px auto 0;font-size:13px}
.empty{font-size:13px;color:var(--gray);padding:14px 4px}
.foot{font-size:11.5px;color:var(--gray);line-height:1.6;margin-top:12px}
</style></head><body><div class="wrap">
<h2>奥美濃・奥伊吹 イベント・お得情報カレンダー</h2>
<p class="note">各スキー場の公式サイト・公式SNSで確かめた割引・イベント・営業時間の延長をまとめています(<span id="chk"></span>時点)。内容は変わることがあるので、出かける前に公式の情報を確かめてください。</p>
<div class="bar" id="rbar"></div>
<div class="bar" id="cbar"></div>
<div class="weekly"><h3>毎週のお得(曜日で決まっているもの)</h3><div id="weekly"></div></div>
<div id="list"></div>
<button class="chip more" id="more">もっと先の日を表示</button>
<div class="shops" id="shopbox"><h3>名古屋のショップ・展示会(セール・早割リフト券の販売など)</h3><div class="sl" id="shops"></div></div>
<p class="foot">「休」は祝日。毎週のお得は、日ごとの一覧では説明を省いています。数日続くものは初日に「〜終わりの日」で表示しています。除外日(年末年始など)はカレンダーに表示していません。タイトル横の「公式」から元のページを開けます。<br>作成:東海地方スキー・スノボ情報局</p>
</div>
<script>
const D=/*DATA*/;
const RS={};D.resorts.forEach(([id,n,c])=>RS[id]={n,c});
const HOL=new Set(D.holidays);const WD='日月火水木金土';
let selR=new Set(),selC=new Set(),limit=21;
const today=(()=>{const n=new Date(Date.now()+9*3600e3);return n.toISOString().slice(0,10)})();
document.getElementById('chk').textContent=D.checked.replace(/^(\d+)-0?(\d+)-0?(\d+)$/,'$1年$2月$3日');
function chip(label,on,click,color){const b=document.createElement('button');b.className='chip';b.setAttribute('aria-pressed',on);b.innerHTML=(color?'<span class="dot" style="background:'+color+'"></span>':'')+label;b.onclick=click;return b}
function bars(){const rb=document.getElementById('rbar');rb.innerHTML='';rb.append(chip('すべてのスキー場',selR.size==0,()=>{selR.clear();render()}));
 D.resorts.forEach(([id,n,c])=>{if(id=='shop'||!D.items.some(i=>i.r==id))return;rb.append(chip(n,selR.has(id),()=>{selR.has(id)?selR.delete(id):selR.add(id);render()},c))});
 const cb=document.getElementById('cbar');cb.innerHTML='';cb.append(chip('すべての種類',selC.size==0,()=>{selC.clear();render()}));
 ['割引','イベント','営業'].forEach(c=>cb.append(chip(c=='営業'?'営業時間の延長':c,selC.has(c),()=>{selC.has(c)?selC.delete(c):selC.add(c);render()})))}
function ok(i){if(i.r=='shop')return selR.has('shop');return (selR.size==0||selR.has(i.r))&&(selC.size==0||selC.has(i.c))}
function shops(){const el=document.getElementById('shops');const its=D.items.filter(i=>i.r=='shop').map(i=>{const ds=i.days.concat(...i.runs.map(r=>r)).sort();return {i,a:ds[0],b:ds[ds.length-1]}}).filter(x=>x.b>=today).sort((x,y)=>x.a<y.a?-1:1);
 el.innerHTML=its.length?its.map(x=>'<div class="it" style="border-left-color:#55606e"><span class="rs">'+md(x.a)+(x.b!=x.a?'〜'+md(x.b):'')+'</span><b>'+x.i.t+'</b> <a href="'+x.i.u+'" target="_blank" rel="noopener">公式</a>'+(x.i.d?'<span class="dt">'+x.i.d+'</span>':'')+'</div>').join(''):'<div class="empty">これから先の予定は、まだ登録していません。</div>'}
function md(d){return (+d.slice(5,7))+'/'+(+d.slice(8))}
function itemHTML(i,compact,until){const r=RS[i.r]||{n:i.r,c:'#999'};
 return '<div class="it" style="border-left-color:'+r.c+'"><span class="tag '+i.c+'">'+(i.c=='営業'?'営業':i.c)+'</span><span class="rs">'+r.n+'</span><b>'+i.t+'</b>'+(until?' <span class="rs">〜'+md(until)+'</span>':'')+' <a href="'+i.u+'" target="_blank" rel="noopener">公式</a>'+(i.d&&!compact?'<span class="dt">'+i.d+'</span>':'')+'</div>'}
function weekly(){const el=document.getElementById('weekly');el.innerHTML='';
 const order=['月','火','水','木','金','土','日','平日'];const rows={};
 D.items.filter(i=>i.w&&i.c=='割引'&&ok(i)).forEach(i=>{const ks=i.w=='平日'?['平日']:i.w.split('');ks.forEach(k=>(rows[k]=rows[k]||[]).push(i))});
 const ks=order.filter(k=>rows[k]);if(!ks.length){el.innerHTML='<div class="empty">選んだ条件では、曜日で決まっているお得はありません。</div>';return}
 ks.forEach(k=>{const d=document.createElement('div');d.className='wrow';d.innerHTML='<div class="wd">'+(k=='平日'?'平日<br>毎日':k)+'</div><div class="wl">'+rows[k].map(i=>itemHTML(i)).join('')+'</div>';el.append(d)})}
function list(){const el=document.getElementById('list');el.innerHTML='';
 const byDay={};const add=(d,x)=>(byDay[d]=byDay[d]||[]).push(x);
 D.items.filter(ok).forEach(i=>{i.days.forEach(d=>{if(d>=today)add(d,{i})});i.runs.forEach(([a,b])=>{if(b>=today)add(a>=today?a:today,{i,until:b})})});
 const days=Object.keys(byDay).sort();const shown=days.slice(0,limit);let lastM='',box=null;
 if(!shown.length){el.innerHTML='<div class="empty">選んだ条件では、これから先の予定はありません。</div>'}
 shown.forEach(d=>{const m=d.slice(0,7);if(m!=lastM){lastM=m;const h=document.createElement('div');h.className='month';h.textContent=(+d.slice(0,4))+'年'+(+d.slice(5,7))+'月';el.append(h);box=document.createElement('div');box.className='list';el.append(box)}
  const wd=new Date(d+'T12:00:00').getDay();
  const row=document.createElement('div');row.className='day'+(wd==6?' sat':'')+(wd==0?' sun':'')+(HOL.has(d)?' hol':'')+(d==today?' today':'');
  const its=byDay[d].sort((a,b)=>(!!a.i.w-!!b.i.w)||(D.resorts.findIndex(x=>x[0]==a.i.r)-D.resorts.findIndex(x=>x[0]==b.i.r)));
  row.innerHTML='<div class="dd">'+(+d.slice(5,7))+'/'+(+d.slice(8))+'<small>('+WD[wd]+(HOL.has(d)?'・休':'')+')</small></div><div class="dl">'+its.map(x=>itemHTML(x.i,!!x.i.w,x.until)).join('')+'</div>';box.append(row)});
 document.getElementById('more').style.display=days.length>limit?'block':'none'}
function render(){bars();weekly();list();shops();post()}
document.getElementById('more').onclick=()=>{limit+=30;render()};
function post(){try{parent.postMessage({tsdc:Math.ceil(document.querySelector('.wrap').getBoundingClientRect().height)+8},'*')}catch(e){}}
window.addEventListener('resize',post);render();
</script></body></html>'''

if __name__ == '__main__':
    main()
