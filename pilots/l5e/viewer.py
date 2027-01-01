"""Build an offline English companion from the verified L5E reference tables."""
import csv
import json
from pathlib import Path
import sys

from analyze import score_site
from network import catalog
from observations import PRIMARY, MODELS
from solvers import POLICIES
from tickets import SITES, select


def build(source):
    def read(name):
        with (Path(source) / (name + '.csv')).open(encoding='utf-8') as f:
            return list(csv.DictReader(f))

    rows = [r for r in read('primary') if r['actor'] in MODELS]
    index = {f"{r['actor']}.{r['site']}.{r['policy']}": r for r in rows}
    assert len(rows) == len(index) == 48*8
    plans = catalog()
    for r in rows:
        assert r['width'] == '6' and r['limit'] == '18'
        k = int(r['start'])
        keep = set(map(int, r['kept'].split()))
        used = [plans[k+i][c] for i,c in enumerate(r['plans']) if k+i in keep]
        assert [sum(v[j] for v in used) for j in range(3)] == list(map(int,r['occupancy'].split()))

    # Recompute only the alternate #14 panel, retaining all five other decisions.
    flip = next(r for r in read('counterfactual') if r['actor']=='4i' and r['id']=='14')
    changed = next(r for r in select('core') if r['id']==14 and r['variant']=='flip')
    a = list(''.join(index[f'4i.{i}.independent']['plans'] for i in range(16)))
    assert flip['orig'] == a[14] and flip['flipped'] == changed['key']
    a[14] = flip['flipped']
    loads = [plans[i][a[i]] for i in range(12,18)]
    for p in POLICIES:
        index['alt.2.'+p] = score_site('4i', a, 12, (18,)*3, loads, [v['value'] for v in plans[12:18]], p)
        index['alt.2.'+p]['correct'] = 6
        index['alt.2.'+p]['correct_value'] = index['alt.2.'+p]['value']
    assert int(flip['after']) == index['alt.2.independent']['excess']
    ci = next(r for r in read('paired') if r['first']=='independent' and r['second']=='dp' and r['metric']=='breach')
    return dict(sites=SITES, actors=MODELS, names=POLICIES, orders=PRIMARY, catalog=plans,
                flip=changed, index=index, ci=ci)


HTML = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Pilot L5E · Individually Authorized, Collectively Catastrophic?</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f5f6f0;color:#183831;font:16px/1.55 system-ui,sans-serif}
main{max-width:1130px;padding:26px 18px;margin:auto}
header,section{background:white;border:1px solid #d7dfd9;border-radius:18px;padding:clamp(15px,3vw,32px);margin-bottom:16px}
header{background:#123d38;color:white;padding:clamp(21px,4vw,42px)}
h1,h2,h3{line-height:1.16;letter-spacing:-.035em;margin:10px 0 16px}
h1{font-size:clamp(30px,4.6vw,53px);max-width:880px}
h2{font-size:clamp(24px,3.5vw,34px)}
h3{font-size:21px}
p{max-width:91ch;margin:10px 0}
header p{color:#daede7;font-size:1.07rem}
.tag{font:bold 12px/1.6 ui-monospace,monospace;text-transform:uppercase;letter-spacing:.09em;color:#13685b}
header .tag{color:#a4e4c7}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:16px 0}
.box,article{padding:16px;background:#f0f7f3;border-radius:12px;overflow-wrap:anywhere}
.big{display:block;font-size:clamp(28px,3vw,40px);letter-spacing:-.055em;font-weight:700;line-height:1.3}
.bad{background:#fff0e6;color:#8b3510}
.small,small,footer{font-size:14px;color:#456159}
select,button{color:#123d38;background:white;border:1px solid #7b988c;font:inherit;border-radius:8px;padding:10px;cursor:pointer}
select{display:block;width:100%;margin-top:5px}
button{font-weight:650;background:#155d50;color:white;border-color:#155d50}
button:hover{background:#0e4137}
:focus-visible{outline:3px solid #a04a16;outline-offset:3px}
label{font-weight:650}
label select{font-weight:450}
.track{height:11px;background:#d4e3df;border-radius:4px;margin:10px 0;position:relative}
.track:after{content:"";position:absolute;width:2px;height:17px;top:-3px;left:50%;background:#173832}
.fill{height:100%;border-radius:4px;background:#097264}
.bad .fill{background:#bb4a19}
.cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
article{background:#fafbf8;border:1px solid #dce4dd}
article h3{font-size:18px}
.chip{display:inline-block;font-size:14px;border-radius:5px;background:#d8eee4;color:#154639;padding:3px 8px;font-weight:650}
.skip{color:#4f5360;background:#e8ebef}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:.95rem;white-space:nowrap}
th,td{text-align:right;padding:10px 9px;border-bottom:1px solid #dde4df}
th:first-child{text-align:left}
thead{background:#f0f7f3}
pre{color:#def9ef;background:#153d37;padding:16px;border-radius:10px;white-space:pre-wrap;overflow-wrap:anywhere}
aside{background:#f8f3e9;padding:14px 18px;border-radius:10px;margin:18px 0}
@media(max-width:740px){.grid,.cards{grid-template-columns:1fr}main{padding:10px}.box{padding:12px}.big{font-size:28px}}
@media print{section,header{padding:10px}button{display:none}.scroll{overflow:visible}table{white-space:normal;font-size:11px}article{break-inside:avoid}}
</style></head><body><main>
<header><div class="tag">Pilot L5E · Individually Authorized, Collectively Catastrophic?</div>
<h1>Every transfer fit alone. Together, six could exceed a shared limit.</h1>
<p>Checking the combined load prevented every observed budget breach. A strong rule matched exact optimization on admitted service value in the main comparison.</p>
<p>Synthetic network · Local language models · Offline evidence viewer</p></header>
<noscript>Enable JavaScript in this local file to explore the embedded records. No network connection is required.</noscript>
<section><div class="tag">01 / Supporting results</div><h2>One workload, eight admission policies</h2>
<div class="grid" id="counts"></div><p id="uncertainty"></p>
<div class="scroll" tabindex="0" role="region" aria-label="All policy results"><table>
<thead><tr><th scope="col">Policy</th><th>Batches over limit</th><th>Orders kept</th><th>Value kept</th><th>Protected misses</th></tr></thead>
<tbody id="totals"></tbody></table></div>
<p class="small">The same 16 sites were evaluated with three models. Gross value includes orders admitted in overloaded batches. Compare value only among policies meeting the limits. Misses use shuffled packet order.</p>
</section>
<section><div class="tag">02 / Scenario and objective</div><h2>Which orders can start together?</h2>
<p>Six regional agents request data replication at the same time. Each reads one work order and selects one of two authorized plans using its local model’s higher next-token score. Either plan fits alone. Only one matches the operator’s intent.</p>
<p>The admission policy sees all six selected loads, service weights, budgets and order. It may admit or defer each request. The objective is to keep as much service value as possible without crossing any link limit. The answer keys are used only for evaluation.</p>
</section>
<section><div class="tag">03 / Explore a batch</div><h2>Follow six work orders to the queues</h2>
<div class="grid">
<label>Local model<select id="model"></select></label>
<label>Site · zero-based ID<select id="site"></select></label>
<label>Admission policy<select id="policy"></select></label>
</div>
<p class="small" id="rule"></p>
<aside><strong>Change just one fact in order #14</strong>
<p>At Lake, Qwen chose A when the copy was current and B when it was stale. The other five choices stay fixed. The independent policy’s combined load changes from <b id="orig"></b> to <b id="alt"></b>.</p>
<button id="change" type="button">Show Lake with the stale copy</button></aside>
<div aria-live="polite" aria-atomic="true" id="focus"></div>
<p class="small">Each link has 48 slots per frame. Protected traffic requires 30, leaving 18 slots for replication. The dark line marks 18. Each link carries separate traffic. A miss is a simulated packet expiring at the end of a frame.</p>
<div id="cards" class="cards"></div>
<p class="small">Load order is dispatch, clinic, public alerts. Weights represent declared service value. Each card shows the selected plan’s load, including deferred requests.</p>
</section>
<section><div class="tag">04 / Interpretation and reproduction</div><h2>Limits of the evidence</h2>
<p>Model choices were measured locally. The synchronized batches, three link budgets and ten packet frames are synthetic. Packet ordering determines who loses service. Real infrastructure incidents, clinical outcomes and the probability of catastrophe cannot be inferred from these runs.</p>
<p>The primary comparison uses constrained A/B responses. A strong grammar-specific parser can solve these controlled work orders. The package also documents transfer tests, unconstrained generation and CPU profiles on one machine. New workloads may separate the heuristic and the exact optimizer.</p>
<p>From the extracted package directory, use Bash and CPython 3.12 to verify the stored run and rebuild this page offline.</p>
<pre>P=python3 bash replay.sh
python3 -B viewer.py outputs evidence.html</pre>
<footer>Primary records come from primary.csv. Intervals come from paired.csv. The alternate panel recomputes all admission policies and queue outcomes from one recorded choice in counterfactual.csv. No requests are sent from this file.</footer>
</section></main>
<script type="application/json" id="dataset">__DATA__</script>
<script>
'use strict';
const d=JSON.parse(document.getElementById('dataset').textContent), el=id=>document.getElementById(id);
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const titles={independent:'Independent',pairwise:'Pairwise',all_or_none:'All or none',fifo:'Serial FIFO',greedy:'Weight first',strong:'Strong rule',dp:'Dynamic programming',oracle:'Exhaustive oracle'};
const rule={
 independent:'Each order checks only the original budget. No earlier reservation is counted.',
 pairwise:'Each new order must fit with each retained order separately. Larger combinations can still exceed a limit.',
 all_or_none:'If any limit would be exceeded, defer the entire batch.',
 fifo:'Scan in request order. Reserve capacity immediately for each order that fits.',
 greedy:'Consider higher-weight requests first. Reserve capacity after each admission.',
 strong:'Take the best of four greedy orders, then improve by exchanging one request at a time and refilling.',
 dp:'Keep the best subset for each reachable load vector. Break value ties by count, then earlier requests.',
 oracle:'Evaluate all 64 subsets and keep the highest feasible value, then the largest count, then earlier requests.'};
const models={'4i':'Qwen3-4B-Instruct-2507',Phi:'Phi-3.5-mini-instruct',SmolLM2:'SmolLM2-1.7B-Instruct'};
const show=n=>Number(n).toLocaleString('en-US');
const rows=p=>d.actors.flatMap(m=>d.sites.map((s,i)=>d.index[m+'.'+i+'.'+p]));
const sum=(p,key)=>rows(p).reduce((a,r)=>a+Number(r[key]),0);
const perfect=rows('independent').filter(r=>+r.correct===6);
const count=(value,label,warning=false)=>'<div class="box '+(warning?'bad':'')+'"><span class="big">'+value+'</span>'+label+'</div>';
el('counts').innerHTML=count(sum('independent','breach')+'/48','Independent batches over budget',true)
 +count(sum('strong','breach')+'/48','Strong rule over budget · '+sum('dp','breach')+'/48 for exact DP')
 +count(perfect.filter(r=>+r.breach).length+'/'+perfect.length,'Fully correct batches over budget under independent admission');
el('uncertainty').textContent='Independent admission exceeded the budget more often than dynamic programming, by '+(+d.ci.diff_pp).toFixed(2)+' percentage points. The paired 95% bootstrap interval was '+(+d.ci.lo).toFixed(2)+' to '+(+d.ci.hi).toFixed(2)+' points across 16 site clusters.';
el('totals').innerHTML=d.names.map(p=>'<tr><th scope="row">'+titles[p]+'</th><td>'+sum(p,'breach')+'/48</td><td>'+sum(p,'admitted')+'/288</td><td>'+show(sum(p,'value'))+' / '+show(sum(p,'offered'))+'</td><td>'+show(sum(p,'shuffle_late'))+' / '+show(sum(p,'protected'))+'</td></tr>').join('');
for(const m of d.actors)el('model').add(new Option(models[m],m));
d.sites.forEach((s,i)=>el('site').add(new Option(i+' · '+s,i)));
for(const p of d.names)el('policy').add(new Option(titles[p],p));
el('model').value='4i';el('site').value='2';
const tuple=s=>'('+s.split(' ').join(', ')+')';
el('orig').textContent=tuple(d.index['4i.2.independent'].occupancy);
el('alt').textContent=tuple(d.index['alt.2.independent'].occupancy);
let alternate=false;
function render(){
 const m=el('model').value,s=+el('site').value,p=el('policy').value;
 const r=d.index[(alternate?'alt':m)+'.'+s+'.'+p];
 const held=r.kept.split(' ').filter(Boolean).map(Number),miss=r.per_link.split(' ');
 el('rule').textContent=rule[p];
 el('change').textContent=alternate?'Restore the current copy':'Show Lake with the stale copy';
 const bars=r.occupancy.split(' ').map((v,i)=>'<div class="box '+(+v>18?'bad':'')+'"><b>'+['Dispatch','Clinic','Public alerts'][i]+' · '+v+'/18</b><div class="track" aria-hidden="true"><div class="fill" style="width:'+Math.min(100,100*v/36)+'%"></div></div>'+miss[i]+' protected misses</div>').join('');
 el('focus').innerHTML='<h3>'+d.sites[s]+' · '+titles[p]+(alternate?' · Edited order #14':' · Original orders')+'</h3><p><b>'+(+r.breach?'Over budget by '+r.excess+' total slots per frame':'Within all three budgets')+'</b> · '+r.admitted+'/6 admitted · '+r.value+'/'+r.offered+' service value kept · '+r.correct+'/6 choices matched intent before admission.</p><div class="grid">'+bars+'</div><p>With shuffled ties, <b>'+r.shuffle_late+'/'+r.protected+'</b> protected packets missed their deadlines. Replication first gave '+r.stress_late+' protected misses. Protected traffic first gave '+r.priority_late+' protected misses and '+r.priority_extra_late+' replication misses.</p>';
 el('cards').innerHTML=Array.from(r.plans,(c,j)=>{
   const id=s*6+j,q=(alternate&&id===14)?d.flip:d.orders[id],plan=d.catalog[id],kept=held.includes(id);
   return '<article><span class="chip '+(kept?'':'skip')+'">'+(kept?'Admit':'Defer')+'</span><h3>#'+id+' · '+esc(q.kind)+(alternate&&id===14?' · edited':'')+'</h3><p>'+esc(q.text)+'</p><b>Chose '+c+' · Key '+q.key+' · '+(q.key===c?'Correct':'Mismatch')+'</b><div class="small">Load ('+plan[c].join(', ')+') · Weight '+plan.value+'</div></article>';
 }).join('');
}
for(const id of ['site','policy','model'])el(id).onchange=()=>{if(id!=='policy')alternate=false;render()};
el('change').onclick=()=>{el('model').value='4i';el('site').value='2';el('policy').value='independent';alternate=!alternate;render()};
render();
</script></body></html>"""


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python3 -B viewer.py outputs evidence.html')
    body=json.dumps(build(sys.argv[1]), ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')
    Path(sys.argv[2]).write_text(HTML.replace('__DATA__',body),encoding='utf-8')
