"""Build docs/index.html - a single-file interactive dashboard (no server, works on GitHub Pages)."""
import json

import pandas as pd

from src import analysis as A
from src.config import COMPANY, DOCS

TEMPLATE = r'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__COMPANY__ - Executive Analytics Dashboard</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=Newsreader:wght@500;600&display=swap" rel="stylesheet">
<style>
:root{--bg:#EDF1F4;--panel:#fff;--ink:#12212B;--muted:#5B6B76;--line:#D3DCE2;--teal:#0E7C6B;--red:#C2362B;--amber:#B7791F;--soft:#E3EAEE;
--serif:"Newsreader",Georgia,serif;--sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif}
@media (prefers-color-scheme:dark){:root{--bg:#0F1A21;--panel:#16252E;--ink:#E7EEF2;--muted:#9FB0BA;--line:#2B3D48;--teal:#3FB8A3;--red:#F0695C;--amber:#E0A94A;--soft:#20323C}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 var(--sans)}
.wrap{max-width:1120px;margin:0 auto;padding:28px 20px 60px}
h1{font:600 clamp(28px,4.4vw,46px)/1.1 var(--serif);margin:0 0 10px;letter-spacing:-.01em;max-width:22ch}
h2{font:600 24px/1.2 var(--serif);margin:36px 0 12px}
h3{font:600 16px/1.3 var(--sans);margin:0 0 6px}
.lede{color:var(--muted);max-width:68ch;margin:0 0 18px}
.bar{position:sticky;top:0;z-index:5;background:var(--bg);padding:10px 0;border-bottom:1px solid var(--line);display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin:0 0 18px}
.bar label{font-size:13px;color:var(--muted)}
select{font:inherit;padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--ink);margin-left:6px}
select:focus-visible,summary:focus-visible,button:focus-visible{outline:2px solid var(--teal);outline-offset:2px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:18px}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:12px 14px}
.kpi b{display:block;font:600 26px/1.15 var(--serif)}.kpi span{font-size:12.5px;color:var(--muted)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:14px 16px;min-width:0}
.card.wide{grid-column:1/-1}
.card h3{margin-bottom:2px}.card p.sub{margin:0 0 8px;color:var(--muted);font-size:13px}
svg{width:100%;height:auto;display:block;overflow:visible}svg text{font:11px var(--sans);fill:var(--muted)}
.ins{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--teal);border-radius:6px;padding:14px 18px;margin-bottom:12px}
.ins.plan{border-left-color:var(--amber)}
.ins h3{font:600 19px/1.25 var(--serif);margin-bottom:6px}
.impact{display:inline-block;background:var(--soft);padding:4px 10px;border-radius:4px;font-weight:600;margin:6px 0}
details{margin-top:6px;font-size:14px}summary{cursor:pointer;color:var(--teal);font-weight:600}
details ul{margin:6px 0 0;padding-left:18px;color:var(--muted)}
.note{background:var(--soft);border-radius:6px;padding:12px 16px;font-size:13.5px;color:var(--muted);margin-top:26px}
.leg{display:flex;gap:14px;font-size:12px;color:var(--muted);margin-bottom:4px;flex-wrap:wrap}.leg i{display:inline-block;width:10px;height:10px;margin-right:5px;border-radius:2px}
@media (max-width:520px){.grid{grid-template-columns:1fr}.wrap{padding:18px 14px 50px}}
</style></head><body><div class="wrap">
<h1 id="headline"></h1>
<p class="lede" id="lede"></p>
<div class="bar" role="group" aria-label="Filters">
<label>Year<select id="fy"></select></label><label>Region<select id="fr"></select></label><label>Category<select id="fc"></select></label>
<span style="color:var(--muted);font-size:13px">Filters apply to the KPIs and the four charts below.</span></div>
<div class="kpis" id="kpis"></div>
<div class="grid">
<div class="card wide"><h3>Net revenue and profit margin by month</h3><p class="sub">Bars: net revenue (returns excluded). Line: profit margin.</p><div id="c_month"></div></div>
<div class="card"><h3>Profit margin by discount level</h3><p class="sub">Red = 20% or deeper.</p><div id="c_disc"></div></div>
<div class="card"><h3>Profit margin by region</h3><p class="sub">Lowest region highlighted.</p><div id="c_reg"></div></div>
<div class="card"><h3>Return rate by category</h3><p class="sub">Share of revenue refunded.</p><div id="c_cat"></div></div>
<div class="card"><h3>Six-month revenue forecast</h3><p class="sub">Company-wide, not filtered. Shaded band = 80% back-test error range.</p><div id="c_fc"></div></div>
</div>
<h2>Five insights that change a decision</h2><div id="insights"></div>
<h2>Combined impact</h2>
<div class="card"><p class="sub" id="imp_sub"></p><div id="c_imp"></div></div>
<div class="note" id="note"></div>
</div>
<script>
const D=__DATA__;
const $=s=>document.querySelector(s);
const MN=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const money=v=>{const a=Math.abs(v),s=a>=1e6?(a/1e6).toFixed(2)+"M":a>=1e3?(a/1e3).toFixed(a>=1e5?0:1)+"K":a.toFixed(0);return(v<0?"-$":"$")+s};
const pct=(v,d=1)=>(v*100).toFixed(d)+"%";
const mlabel=m=>{const[y,mm]=m.split("-");return MN[+mm-1]+" "+y.slice(2)};
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const st={year:"All",region:"All",category:"All"};
const rows=()=>D.cube.filter(r=>(st.year==="All"||String(r.year)===st.year)&&(st.region==="All"||r.region===st.region)&&(st.category==="All"||r.category===st.category));
function grp(rs,key){const m=new Map();for(const r of rs){const k=key(r);let a=m.get(k);if(!a){a={orders:0,gross:0,ret_rev:0,ret_orders:0,net_rev:0,net_profit:0};m.set(k,a)}for(const f in a)a[f]+=r[f]}return m}
const sum=(rs,f)=>rs.reduce((s,r)=>s+r[f],0);

function bars(el,items,o={}){ // items: {label,value,color}; fmt formats values
 if(!items.length){$(el).innerHTML='<p class="sub">No matching orders for current filters.</p>';return}
 const W=480,H=o.h||240,m={t:18,r:10,b:o.rot?52:34,l:o.l||46},fmt=o.fmt||pct;
 const vs=items.map(i=>i.value);let lo=Math.min(0,...vs),hi=Math.max(0,...vs);if(hi===lo)hi=lo+1;
 const pad=(hi-lo)*.1;if(hi>0)hi+=pad;if(lo<0)lo-=pad;
 const iw=W-m.l-m.r,bw=iw/items.length,y=v=>m.t+(H-m.t-m.b)*(hi-v)/(hi-lo);
 let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${o.label||"bar chart"}">`;
 for(let t=0;t<=4;t++){const v=lo+(hi-lo)*t/4;s+=`<line x1="${m.l}" x2="${W-m.r}" y1="${y(v)}" y2="${y(v)}" stroke="${css("--line")}"/><text x="${m.l-6}" y="${y(v)+4}" text-anchor="end">${fmt(v)}</text>`}
 items.forEach((it,i)=>{const x=m.l+bw*i+bw*.18,w=bw*.64,y0=y(0),y1=y(it.value);
  s+=`<rect x="${x}" y="${Math.min(y0,y1)}" width="${w}" height="${Math.max(1,Math.abs(y1-y0))}" fill="${it.color||css("--teal")}" rx="2"><title>${it.label}: ${fmt(it.value)}</title></rect>`;
  s+=`<text x="${x+w/2}" y="${(it.value>=0?y1-5:y1+13)}" text-anchor="middle" style="fill:${css("--ink")}">${fmt(it.value)}</text>`;
  const lx=x+w/2,ly=H-m.b+16;s+=o.rot?`<text transform="translate(${lx},${ly-4}) rotate(-28)" text-anchor="end">${it.label}</text>`:`<text x="${lx}" y="${ly}" text-anchor="middle">${it.label}</text>`});
 $(el).innerHTML=s+"</svg>"}

function monthChart(rs){
 const g=[...grp(rs,r=>r.month)].sort((a,b)=>a[0]<b[0]?-1:1);
 if(!g.length){$("#c_month").innerHTML="";return}
 const W=1000,H=270,m={t:16,r:46,b:34,l:56},iw=W-m.l-m.r,bw=iw/g.length;
 const maxR=Math.max(...g.map(x=>x[1].net_rev))*1.1,mg=g.map(x=>x[1].net_rev?x[1].net_profit/x[1].net_rev:0);
 const lo=Math.floor(Math.min(...mg)*20)/20-.02,hi=Math.ceil(Math.max(...mg)*20)/20+.02;
 const yr=v=>m.t+(H-m.t-m.b)*(1-v/maxR),ym=v=>m.t+(H-m.t-m.b)*(1-(v-lo)/(hi-lo));
 let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Monthly net revenue and profit margin">`;
 for(let t=0;t<=4;t++){const v=maxR*t/4;s+=`<line x1="${m.l}" x2="${W-m.r}" y1="${yr(v)}" y2="${yr(v)}" stroke="${css("--line")}"/><text x="${m.l-6}" y="${yr(v)+4}" text-anchor="end">${money(v)}</text>`;
  const pv=lo+(hi-lo)*t/4;s+=`<text x="${W-m.r+6}" y="${ym(pv)+4}" style="fill:${css("--red")}">${pct(pv,0)}</text>`}
 g.forEach(([k,a],i)=>{const x=m.l+bw*i+bw*.15;s+=`<rect x="${x}" y="${yr(a.net_rev)}" width="${bw*.7}" height="${H-m.b-yr(a.net_rev)}" fill="${css("--soft")}" stroke="${css("--line")}"><title>${mlabel(k)}: ${money(a.net_rev)}, margin ${pct(mg[i])}</title></rect>`;
  if(i%Math.ceil(g.length/12)===0)s+=`<text x="${x+bw*.35}" y="${H-12}" text-anchor="middle">${mlabel(k)}</text>`});
 s+=`<polyline fill="none" stroke="${css("--red")}" stroke-width="2.5" points="${g.map((x,i)=>`${m.l+bw*i+bw/2},${ym(mg[i])}`).join(" ")}"/>`;
 $("#c_month").innerHTML=s+"</svg>"}

function fcChart(){
 const h=D.history.slice(-18),f=D.forecast,all=h.concat(f.map(x=>({month:x.month,v:x.base}))),n=all.length;
 const W=480,H=240,m={t:16,r:10,b:30,l:50},iw=W-m.l-m.r;
 const mx=Math.max(...f.map(x=>x.high),...h.map(x=>x.v))*1.08,mn=0;
 const x=i=>m.l+iw*i/(n-1),y=v=>m.t+(H-m.t-m.b)*(1-(v-mn)/(mx-mn));
 let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Revenue forecast">`;
 for(let t=0;t<=4;t++){const v=mx*t/4;s+=`<line x1="${m.l}" x2="${W-m.r}" y1="${y(v)}" y2="${y(v)}" stroke="${css("--line")}"/><text x="${m.l-6}" y="${y(v)+4}" text-anchor="end">${money(v)}</text>`}
 const o=h.length,up=f.map((p,i)=>`${x(o+i)},${y(p.high)}`),lw=f.map((p,i)=>`${x(o+i)},${y(p.low)}`).reverse();
 s+=`<polygon points="${up.concat(lw).join(" ")}" fill="${css("--amber")}" opacity=".25"/>`;
 s+=`<polyline fill="none" stroke="${css("--ink")}" stroke-width="2.2" points="${h.map((p,i)=>`${x(i)},${y(p.v)}`).join(" ")}"/>`;
 s+=`<polyline fill="none" stroke="${css("--amber")}" stroke-width="2.2" stroke-dasharray="5 4" points="${[`${x(o-1)},${y(h[o-1].v)}`].concat(f.map((p,i)=>`${x(o+i)},${y(p.base)}`)).join(" ")}"/>`;
 all.forEach((p,i)=>{if(i%3===0||i===n-1)s+=`<text x="${x(i)}" y="${H-10}" text-anchor="middle">${mlabel(p.month)}</text>`});
 $("#c_fc").innerHTML=s+"</svg>"}

function impChart(){
 const it=D.insights.filter(i=>i.impact).map(i=>({l:i.id+". "+i.short,v:i.impact})).concat([{l:"Combined",v:D.total,c:1}]);
 const W=800,H=44*it.length+34,m={l:150,r:150,t:6,b:26},mx=D.total.high*1.05,x=v=>m.l+(W-m.l-m.r)*v/mx;
 let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Impact ranges">`;
 for(let t=0;t<=4;t++){const v=mx*t/4;s+=`<line x1="${x(v)}" x2="${x(v)}" y1="${m.t}" y2="${H-m.b}" stroke="${css("--line")}"/><text x="${x(v)}" y="${H-8}" text-anchor="middle">${money(v)}</text>`}
 it.forEach((r,i)=>{const y=m.t+i*44+8;
  s+=`<text x="${m.l-10}" y="${y+14}" text-anchor="end" style="fill:${css("--ink")}">${r.l}</text>`;
  s+=`<rect x="${x(r.v.low)}" y="${y}" width="${x(r.v.high)-x(r.v.low)}" height="24" rx="3" fill="${r.c?css("--ink"):css("--teal")}" opacity=".9"/>`;
  s+=`<line x1="${x(r.v.base)}" x2="${x(r.v.base)}" y1="${y-3}" y2="${y+27}" stroke="${css("--panel")}" stroke-width="3"/>`;
  s+=`<text x="${x(r.v.high)+8}" y="${y+16}">${money(r.v.low)}-${money(r.v.high)}</text>`});
 $("#c_imp").innerHTML=s+"</svg>"}

function render(){
 const rs=rows(),net=sum(rs,"net_rev"),prof=sum(rs,"net_profit"),ord=sum(rs,"orders"),gross=sum(rs,"gross");
 const deep=sum(rs.filter(r=>r.disc>=.2),"orders");
 $("#kpis").innerHTML=[["Net revenue",money(net)],["Net profit",money(prof)],["Profit margin",net?pct(prof/net):"-"],["Orders",ord.toLocaleString()],
  ["Return rate",gross?pct(sum(rs,"ret_rev")/gross):"-"],["Orders at 20%+ discount",ord?pct(deep/ord,0):"-"]].map(k=>`<div class="kpi"><b>${k[1]}</b><span>${k[0]}</span></div>`).join("");
 monthChart(rs);
 const gd=[...grp(rs,r=>r.disc)].sort((a,b)=>a[0]-b[0]);
 bars("#c_disc",gd.map(([k,a])=>({label:pct(k,0),value:a.net_rev?a.net_profit/a.net_rev:0,color:k>=.2?css("--red"):css("--teal")})),{label:"Margin by discount"});
 const gr=[...grp(rs,r=>r.region)].filter(x=>x[0]!=="Unknown").map(([k,a])=>({label:k,value:a.net_rev?a.net_profit/a.net_rev:0}));
 const minv=Math.min(...gr.map(x=>x.value));gr.forEach(x=>x.color=x.value===minv?css("--red"):css("--teal"));
 bars("#c_reg",gr,{label:"Margin by region"});
 const gc=[...grp(rs,r=>r.category)].map(([k,a])=>({label:k.replace(" & ","/"),value:a.gross?a.ret_rev/a.gross:0}));
 const maxv=Math.max(...gc.map(x=>x.value));gc.forEach(x=>x.color=x.value===maxv?css("--red"):css("--teal"));
 bars("#c_cat",gc,{label:"Return rate by category",rot:true});
}
function init(){
 const t=D.kpi;
 $("#headline").textContent=`Revenue is up ${pct(t.rev_growth,0)}, but profit margin fell ${Math.abs(t.margin_pts).toFixed(1)} points`;
 $("#lede").textContent=`${D.company}, last 12 months to ${D.asof}: ${money(t.rev)} net revenue and ${money(t.profit)} profit. Five findings below show where the margin went, what to do, and what it could be worth - with ranges, assumptions and limits stated.`;
 const opts=(id,vals)=>{$(id).innerHTML=["All"].concat(vals).map(v=>`<option>${v}</option>`).join("")};
 opts("#fy",D.years);opts("#fr",D.regions);opts("#fc",D.categories);
 $("#fy").onchange=e=>{st.year=e.target.value;render()};$("#fr").onchange=e=>{st.region=e.target.value;render()};$("#fc").onchange=e=>{st.category=e.target.value;render()};
 $("#insights").innerHTML=D.insights.map(i=>{const r=i.impact?`${money(i.impact.low)} to ${money(i.impact.high)} per year (base ${money(i.impact.base)})`:`${money(i.forecast_range.low)} to ${money(i.forecast_range.high)} net revenue over 6 months (base ${money(i.forecast_range.base)})`;
  return `<div class="ins ${i.impact?"":"plan"}"><h3>${i.id}. ${i.title}</h3><p style="margin:0 0 6px">${i.finding}</p><p style="margin:0 0 4px"><b>Action:</b> ${i.recommendation}</p><div class="impact">${r}</div>
  <details><summary>Assumptions and limitations</summary><ul>${i.assumptions.map(a=>`<li>${a}</li>`).join("")}${i.limitations.map(a=>`<li><i>Limitation:</i> ${a}</li>`).join("")}</ul></details></div>`}).join("");
 $("#imp_sub").textContent=`Insights 1-4 combined after a ${pct(D.overlap,0)} overlap haircut on 1+2: ${money(D.total.low)} to ${money(D.total.high)} a year (base ${money(D.total.base)}, about ${pct(D.total.pct.base,0)} of current profit). Insight 5 is a planning forecast and is not counted.`;
 $("#note").innerHTML="<b>About this data.</b> The dataset is synthetic and describes a fictional company; it demonstrates the method end to end. Impact figures are estimates built on stated assumptions and should be validated with a pilot before commitment. Source code and tables are in the repository.";
 impChart();fcChart();render();
}
init();
matchMedia("(prefers-color-scheme: dark)").addEventListener("change",()=>{impChart();fcChart();render()});
</script></body></html>'''


def build(df, insights, total, fc, info, ltm_profit):
    cube = (df.assign(month_str=df.month.dt.strftime("%Y-%m"),
                      ret_rev=df.revenue.where(df.returned, 0), ret_orders=df.returned.astype(int),
                      net_rev=df.revenue.where(~df.returned, 0), net_profit=df.profit.where(~df.returned, 0))
              .groupby(["month_str", "year", "region", "category", "discount"], as_index=False)
              .agg(orders=("order_id", "count"), gross=("revenue", "sum"), ret_rev=("ret_rev", "sum"),
                   ret_orders=("ret_orders", "sum"), net_rev=("net_rev", "sum"), net_profit=("net_profit", "sum"))
              .rename(columns={"month_str": "month", "discount": "disc"}))
    for c in ("gross", "ret_rev", "net_rev", "net_profit"):
        cube[c] = cube[c].round(0).astype(int)
    kt = A.kpi_table(df)
    mon = A.monthly(df)
    data = {
        "company": COMPANY, "asof": f"{df.order_date.max():%B %Y}",
        "cube": cube.to_dict("records"),
        "years": sorted(int(y) for y in df.year.unique()), "regions": sorted(r for r in df.region.unique() if r != "Unknown"),
        "categories": sorted(df.category.unique()),
        "kpi": {"rev": kt.loc["Net revenue", "Last 12 months"], "profit": kt.loc["Net profit", "Last 12 months"],
                "rev_growth": kt.loc["Net revenue", "Change"],
                "margin_pts": (kt.loc["Profit margin", "Last 12 months"] - kt.loc["Profit margin", "Prior 12 months"]) * 100},
        "insights": insights,
        "total": {**{k: total[k] for k in ("low", "base", "high")}, "pct": total["pct_of_ltm_profit"]},
        "overlap": 0.20,
        "history": [{"month": m.strftime("%Y-%m"), "v": float(v)} for m, v in zip(mon.month, mon.net_revenue)],
        "forecast": [{"month": m.strftime("%Y-%m"), "base": float(b), "low": float(l), "high": float(h)}
                     for m, b, l, h in zip(fc.month, fc.base, fc.low, fc.high)],
    }
    js = json.dumps(data, default=lambda o: o.item() if hasattr(o, "item") else str(o), separators=(",", ":"))
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(TEMPLATE.replace("__DATA__", js).replace("__COMPANY__", COMPANY), encoding="utf-8")
