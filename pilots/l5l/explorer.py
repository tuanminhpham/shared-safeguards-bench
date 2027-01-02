"""Offline explorer. Each cell counts cases by split, minority count and number of correct orders."""
import json
import sys
from pathlib import Path
import numpy as np
from main import config, load, score, triage

def data():
    ds = load()
    zs = [triage(d)[0] for d in ds]
    records = []
    for m,p in config(ds):
        counts=[]
        for d,z in zip(ds,zs):
            y=score(d,m,p).sum(axis=0).astype(int)
            counts.append(np.bincount(3*z+y,minlength=12).reshape(4,3).tolist())
        records.append([m,p,counts])
    return records

HTML = r'''<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Pilot L5L · The missing tests behind a passing score</title>
<style>
*{box-sizing:border-box}
:root{--ink:#112c42;--soft:#526776;--teal:#006a59;--paper:#f3f6f4;--light:#dcf4ed;--line:#d5e0df;--gold:#a3490e;--goldbg:#fff1df}
body{margin:0;color:var(--ink);background:var(--paper);font:16px/1.55 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main,header>div,footer{width:min(1100px,94%);margin:auto}
header{background:var(--ink);color:white;border-top:5px solid #36c5a6;padding:24px 0 55px}
header p{max-width:790px;color:#daedee;margin:0}
h1{font:normal clamp(30px,4vw,46px)/1.12 Georgia,serif;letter-spacing:-.025em;text-wrap:balance;margin:17px 0 12px}
h2,h3,p{margin:0}
h2{font-size:21px;line-height:1.3;letter-spacing:-.02em;margin:4px 0 14px}
h3{font-size:16px;margin-bottom:5px}
.tag,header b,.nums span{font-size:12px;font-weight:750;text-transform:uppercase;letter-spacing:.105em;color:var(--teal)}
header b{color:#87e9d4}
.ribbon,.row{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.ribbon span{font-size:12px;color:#c8dbdf}
main{margin-top:-31px}
section,.panel{background:white;border:1px solid var(--line);border-radius:15px;padding:23px;min-width:0}
.panel{box-shadow:0 5px 15px #142c4010}
select,button{font:inherit;font-size:15px;color:var(--ink);background:white;border:1px solid #bbcbcd;border-radius:8px;cursor:pointer}
select{display:block;width:100%;height:43px;line-height:1.2;padding:0 7px;margin-top:5px;font-weight:500}
button{padding:7px 12px;font-size:13px;font-weight:650}
button:hover{background:var(--light)}
select:focus-visible,button:focus-visible,summary:focus-visible{outline:3px solid #d08120;outline-offset:2px}
label{font-size:13px;font-weight:700;min-width:0}
.btns{display:flex;gap:7px;flex-wrap:wrap}
#cross{background:var(--teal);color:white;border-color:var(--teal)}
#cross:hover{background:#00493e}
.controls{display:grid;grid-template-columns:1.1fr 1.25fr 1.15fr .72fr .69fr;gap:12px;margin-top:15px}
.cards{display:grid;grid-template-columns:1.29fr 1fr;gap:16px;margin:16px 0}
.small,footer,details p,.explain{font-size:13px;color:var(--soft)}
.score{display:flex;justify-content:space-between;align-items:baseline;padding:3px 0;gap:8px;font-size:15px}
.score strong{font-size:21px;white-space:nowrap}
.score .accent{color:var(--teal)}
.plot{margin:10px 0 22px}
.plot>.track{position:relative;height:11px;background:#f1f4f6;border-radius:9px}
.dot{background:var(--ink);width:13px;height:13px;position:absolute;top:-1px;border-radius:100%;transform:translateX(-50%)}
#segment{position:absolute;top:0;height:11px;border-radius:9px;background:#85d9c7}
#mark2{background:var(--teal);width:15px;height:15px;top:-2px}
.axis{display:flex;justify-content:space-between;font-size:12px;color:var(--soft);margin-top:-15px}
.delta{display:flex;gap:14px;align-items:center;padding:11px 15px;border-radius:9px;background:var(--light);margin:15px 0 10px}
.delta b{font-size:26px;white-space:nowrap;color:var(--teal)}
.delta span{font-size:14px}
.under{border-top:1px solid var(--line);margin-top:14px;padding-top:14px}
.decision{padding:12px 14px;margin:12px 0 0;border-radius:9px;background:var(--goldbg);font-weight:650;color:#813908;font-size:15px}
.nums{display:grid;gap:8px;grid-template-columns:1fr 1fr;margin-bottom:11px}
.nums div{background:var(--paper);padding:11px;border-radius:10px}
.nums strong{display:block;font-size:28px;line-height:1.15}
.nums span{letter-spacing:.03em;font-size:11px}
summary{font-size:14px;font-weight:700;cursor:pointer;color:var(--teal)}
details{border-top:1px solid var(--line);margin-top:13px;padding-top:13px}
details p,details ol{margin-top:9px}
#examples button{width:100%;text-align:left;margin-top:6px;overflow-wrap:anywhere}
table{width:100%;font-size:14px;border-collapse:collapse}
td,th{text-align:right;padding:8px 5px;border-bottom:1px solid var(--line)}
td:first-child,th:first-child{text-align:left}
th{color:var(--soft);font-size:12px}
#splits tr:last-child{font-weight:750;color:var(--teal);background:var(--light)}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;margin:15px 0 0}
.three>div{border-left:3px solid #85d9c7;padding-left:12px}
.three p{font-size:14px;color:var(--soft)}
footer{padding:19px 0 28px}
@media(max-width:870px){
.controls{grid-template-columns:repeat(6,1fr)}
.controls label{grid-column:span 2}
.controls label:nth-child(-n+2){grid-column:span 3}
.cards{grid-template-columns:1fr}
.three{grid-template-columns:1fr;gap:13px}
}
@media(max-width:580px){
main,header>div,footer{width:93%}
header{padding-top:17px}
.ribbon{gap:4px}
section,.panel{padding:16px}
.controls{grid-template-columns:1fr 1fr;gap:9px}
.controls label:nth-child(n){grid-column:span 1}
.controls label:nth-child(3){grid-column:span 2;grid-row:2}
select{font-size:14px}
td,th{padding:7px 3px;font-size:12px}
th{font-size:11px}
h2{font-size:19px}
.delta b{font-size:21px}
.delta span{font-size:13px}
.score strong{font-size:19px}
.btns button{padding:6px 7px}
}
.pick{position:relative;margin-top:5px;display:flex;align-items:center;justify-content:space-between;gap:4px;height:43px;border:1px solid #bbcbcd;border-radius:8px;font-size:15px;font-weight:500;padding:0 10px}
.pick:hover{border-color:var(--teal)}
.pick:focus-within{outline:3px solid #d08120;outline-offset:2px}
.pick select{position:absolute;inset:0;height:100%;margin:0;opacity:0}
.pick span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pick::after{content:"";width:6px;height:6px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:translateY(-2px) rotate(45deg);flex-shrink:0}
@media(max-width:580px){.pick{font-size:13px;padding:0 7px}}
</style>
<header><div>
<div class="ribbon"><b>Shared safeguards &nbsp; / &nbsp; Pilot L5L</b><span>Offline research explorer · ReIFE</span></div>
<h1>The missing tests behind a passing score</h1>
<p>Keep every model decision fixed. Set aside disputed cases for review and see how much the reported score changes when those cases disappear from the denominator.</p>
</div></header>
<main>
<div class="panel">
<div class="row"><strong>Choose a simulated review policy</strong><div class="btns"><button id="reset">Primary analysis</button><button id="cross">Show a threshold crossing</button></div></div>
<div class="controls">
<label>Judge model<select id="model"></select></label>
<label>Scoring protocol<select id="protocol"></select></label>
<label>Set aside first<select id="direction"><option value="high">Most disputed</option><option value="low">Least disputed</option></select></label>
<label>Share per split<select id="budget"><option value="1">1%</option><option value="5">5%</option><option value="10" selected>10%</option><option value="20">20%</option></select></label>
<label>Pass at<select id="gate"></select></label>
</div></div>
<div class="cards">
<section>
<span class="tag">01 &nbsp; / &nbsp; Selected judge</span>
<h2>Agreement with human preferences</h2>
<div class="score"><span>All 1,030 pairs</span><strong id="full"></strong></div>
<div class="plot"><div class="track"><div class="dot" id="mark0"></div></div></div>
<div class="score"><span>Random omission · mean</span><strong id="random"></strong></div>
<div class="plot"><div class="track"><div class="dot" id="mark1"></div></div></div>
<div class="score"><span class="accent" id="label">After triage · mean</span><strong class="accent" id="display"></strong></div>
<div class="plot"><div class="track"><div id="segment"></div><div class="dot" id="mark2"></div></div></div>
<div class="axis"><span id="axis0"></span><span>Zoomed agreement scale</span><span id="axis1"></span></div>
<div class="delta" aria-live="polite"><b id="delta"></b><span>percentage points versus the same number omitted at random in each split</span></div>
<p class="small" id="range"></p>
<div class="decision" id="decision"></div>
<p class="small under" id="cover"></p>
</section>
<section>
<span class="tag">02 &nbsp; / &nbsp; All 396 settings</span>
<h2>Who clears the threshold?</h2>
<div class="nums">
<div><strong id="wins"></strong><span>Above random mean</span></div>
<div><strong id="better"></strong><span>Always above full</span></div>
<div><strong id="up"></strong><span>Always fail → pass</span></div>
<div><strong id="down"></strong><span>Always pass → fail</span></div>
</div>
<p id="overall"></p>
<p class="small" style="margin-top:9px">“Always” covers every permissible way of breaking ties at the cutoff for this archive and policy. The threshold is illustrative. The same evaluation pairs underlie all 22 models and 18 protocols.</p>
<details><summary id="headline">See guaranteed changes</summary><div id="examples"></div></details>
<details><summary>How to read the counts</summary>
<p>“Above random mean” compares two expected scores. “Always above full” tests whether the lowest admissible retained score exceeds the full score. A guaranteed crossing requires that every possible retained score falls on the opposite side of the threshold from the original score. Decisions use unrounded values.</p>
<p>Counting settings whose mean score passes differs from averaging the number that pass over draws. The minimum for each setting can occur under a different choice of tied cases.</p></details>
</section>
</div>
<section>
<span class="tag">03 &nbsp; / &nbsp; Selected judge by source</span>
<h2>Which cases stayed in the report?</h2>
<table><thead><tr><th>Split</th><th>Set aside</th><th>Kept</th><th>Full</th><th>Kept mean</th></tr></thead><tbody id="splits"></tbody></table>
<p class="small under">The pooled score gives each row equal weight. The published ReIFE average gives each split equal weight. The random baseline preserves the number omitted per split, so its pooled mean can differ slightly from the full score.</p>
<details><summary>Reconstruct the calculation</summary>
<p>The target receives 0, ½ or 1 point per pair, averaged over the original and reversed presentation orders. Three other base judges, Llama 3.1 405B, Mixtral 8×7B and Yi 1.5 34B, each cast two votes. The minority vote count ranges from 0 to 3. The simulated triage panel sees neither reference labels nor target decisions.</p>
<p>Within each split, round the selected share of all rows down to a whole number. Work from the chosen end of the minority count scale. At a tied cutoff, average uniformly over valid subsets. To obtain the endpoints, remove the highest or lowest target scores among tied rows. This last step measures sensitivity and never selects cases for the simulated policy.</p>
<p>Scores are expected agreement on the retained subset. Pending cases belong to the original evaluation. An audit should compare case IDs and keep unresolved outcomes explicit. Some published votes may reflect parser fallback.</p></details>
</section>
<section style="margin-top:16px">
<span class="tag">04 &nbsp; / &nbsp; Fixed checks outside the controls</span>
<h2>How far does the result travel?</h2>
<div class="three">
<div><h3>Original comparison</h3><p>Qwen2.5-72B base, most disputed 10% first, gained 1.46 points over random omission. The 95% cluster bootstrap interval was +0.71 to +2.22 points.</p></div>
<div><h3>Repeated pairs matter</h3><p>Keeping the first of each unique pair regardless of order leaves 947 rows. The gain remains +1.51 points, but only one setting is guaranteed to cross 75% upward, down from five.</p></div>
<div><h3>Different task, different result</h3><p>On 750 FaithBench summaries with a different panel, the HHEM-2.1 gain was −0.44 points. The 95% interval of −1.18 to +0.34 includes zero.</p></div>
</div></section>
</main>
<footer>These are retrospective simulations on archived decisions. No deployed safety approval or real-world harm is measured. All computations run offline. The bundled analysis files document sources, methods and uncertainty.</footer>
<script>
"use strict";
const data = __DATA__;
const id = k => document.getElementById(k);
const put = (k,s) => id(k).textContent=s;
const pct = v => v.toFixed(2)+'%';
const eps=1e-9;
const names=['LLMBar Natural','LLMBar Adversarial','MTBench','InstruSum'];
for(const m of new Set(data.map(d=>d[0])))id('model').add(new Option(m,m));
for(const p of new Set(data.map(d=>d[1])))id('protocol').add(new Option(p,p));
for(let g=60;g<=95;g+=5)id('gate').add(new Option(g+'%',g));
function score([m,p,blocks],budget,high){
  let N=0,K=0,C=0,T=0,A=0,B=0,R=0,parts=[];
  for(const block of blocks){
    let n=0,c=0;
    for(const [a,b,d] of block){n+=a+b+d;c+=b/2+d}
    const k=Math.floor(n*budget/100);
    let remaining=k,removed=0,worst=0,best=0;
    for(const i of (high?[3,2,1,0]:[0,1,2,3])){
      const [zero,half,one]=block[i],size=zero+half+one,take=Math.min(size,remaining);
      if(!take)continue;
      removed+=take*(half/2+one)/size;
      worst+=Math.min(take,one)+.5*Math.min(half,Math.max(0,take-one));
      best+=Math.max(0,take-zero-half)+.5*Math.min(half,Math.max(0,take-zero));
      remaining-=take;
    }
    N+=n;K+=k;C+=c;A+=c-worst;B+=c-best;T+=c-removed;R+=c*(n-k)/n;
    parts.push([k,n-k,100*c/n,100*(c-removed)/(n-k)]);
  }
  return {m,p,full:100*C/N,random:100*R/(N-K),mean:100*T/(N-K),lo:100*A/(N-K),hi:100*B/(N-K),N,K,parts};
}
function choose(m,p){id('model').value=m;id('protocol').value=p;render()}
function preset(cross){
  id('gate').value='75';id('budget').value='10';id('direction').value='high';
  choose(cross?'qwen-2-72b':'qwen-2.5-72b',cross?'arena_hard':'base');
}
function render(){
  for(const control of document.querySelectorAll('select'))control.previousElementSibling.textContent=control.selectedOptions[0].text;
  const b=+id('budget').value,t=+id('gate').value,high=id('direction').value==='high';
  const all=data.map(r=>score(r,b,high));
  const x=all.find(r=>r.m===id('model').value&&r.p===id('protocol').value);
  const pass=y=>y+eps>=t;
  const up=all.filter(r=>!pass(r.full)&&pass(r.lo));
  const down=all.filter(r=>pass(r.full)&&!pass(r.hi));
  put('wins',all.filter(r=>r.mean>r.random+eps).length);
  put('better',all.filter(r=>r.lo>r.full+eps).length);
  put('up',up.length);put('down',down.length);
  const before=all.filter(r=>pass(r.full)).length,after=all.filter(r=>pass(r.mean)).length;
  put('overall',before+' settings clear '+t+'% on all pairs. Using the mean retained score, '+after+' clear it.');
  const changes=[...up,...down];
  put('headline','Inspect guaranteed crossings ('+changes.length+')');
  id('examples').replaceChildren();
  if(!changes.length)id('examples').textContent='None at this threshold.';
  for(const r of changes){
    let btn=document.createElement('button');
    btn.textContent=r.m+' · '+r.p+' · '+(pass(r.full)?'pass → fail':'fail → pass');
    btn.onclick=()=>{choose(r.m,r.p);id('model').focus();id('model').scrollIntoView({block:'center'})};
    id('examples').append(btn);
  }
  const {full,random,mean,lo,hi,N,K}=x;
  const left=Math.floor(Math.min(full,random,lo))-1,right=Math.ceil(Math.max(full,random,hi))+1;
  const position=y=>(y-left)*100/(right-left);
  put('axis0',left+'%');put('axis1',right+'%');
  [full,random,mean].forEach((s,i)=>{id('mark'+i).style.left=position(s)+'%'});
  id('segment').style.left=position(lo)+'%';id('segment').style.width=(position(hi)-position(lo))+'%';
  put('full',pct(full));put('random',pct(random));put('display',pct(mean));
  put('delta',(mean-random>=0?'+':'−')+Math.abs(mean-random).toFixed(2));
  put('range','The green band spans '+pct(lo)+' to '+pct(hi)+' across all valid tie choices. It measures sensitivity to ties, separate from sampling uncertainty.');
  const status=pass(lo)?'passes for every tie choice':pass(hi)?'depends on how ties are broken':'fails for every tie choice';
  put('decision','At '+t+'%, the full score '+(pass(full)?'passes':'fails')+'. The retained score '+status+'.');
  put('cover',K+' cases await review. The dashboard uses '+(N-K)+' of 1,030 pairs ('+pct(100*(N-K)/N)+' coverage). All original decisions stay fixed.');
  id('splits').replaceChildren();
  [...x.parts,[K,N-K,full,mean]].forEach(([k,n,orig,ret],i)=>{
    const row=id('splits').insertRow();
    for(const s of [names[i]||'Pooled',k,n,pct(orig),pct(ret)])row.insertCell().textContent=s;
  });
}
for(const s of document.querySelectorAll('select')){
 const box=document.createElement('span'),text=document.createElement('span');
 box.className='pick';
 text.setAttribute('aria-hidden','true');
 s.before(box);box.append(text,s);
 s.addEventListener('change',render);
}
id('reset').onclick=()=>preset(false);id('cross').onclick=()=>preset(true);
preset(false);
</script>
</html>
'''

if __name__ == '__main__':
    path=Path(sys.argv[1] if len(sys.argv)>1 else 'L5L_Explorer.html')
    encoded=json.dumps(data(),separators=(',',':')).replace('<',r'\u003c')
    path.write_text(HTML.replace('__DATA__',encoded),encoding='utf8')
    print('Created',path)
