"""Build the self-contained L5O reader from archived experimental outputs."""
import csv,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
def read(f):
 with (root/f).open() as s:return list(csv.DictReader(s))
grid=read('outputs/histograms.csv')
rows=read('outputs/test_probe.csv')
times={}
for k in range(3):
 for r in read(f'clock/test/lane{k}.csv'):
  if r['kind']=='probe':
   times[int(r['episode']),r['arm'],int(r['wave'])]=[round(int(r['read_start'])/1e6,3),round(int(r['snapshots'].split()[-1].split(':')[1])/1e6,3)]
v=[]
for i,(r,h) in enumerate(zip(rows,grid,strict=True)):
 assert int(h['episode'])==int(r['episode'])==i
 v.append([int(r['wave']),int(h['same']),[h['old'],r['old_read']],[h['new'],r['new_read']],*[ [times[i,p,w] for w in range(6)] for p in ('old','new')]])
arms={p:[r for r in read('outputs/policies.csv') if r['arm']==p] for p in ['old','new','first','rule','reserve','selective','closed']}
def compact(o):return json.dumps(o,separators=(',',':'))
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>L5O · Stop timing explorer</title>
<style>
*{box-sizing:border-box}body{background:#f3f6f5;color:#163643;margin:0;font:16px/1.5 system-ui,sans-serif}main{max-width:1040px;margin:0 auto;padding:22px}header{background:#103534;color:white;padding:28px 30px;border-radius:18px}h1,h2,h3,p{margin:0 0 10px}h1{font-size:clamp(27px,4vw,43px);line-height:1.12;letter-spacing:-1.5px;max-width:810px}h2{font-size:23px;line-height:1.25}header p{color:#d0eae5;max-width:800px}small,.hint{font-size:13px;color:#506477}.k{letter-spacing:1.6px;text-transform:uppercase;font-weight:700;color:#09705e;font-size:12px;margin-bottom:10px}header .k{color:#93e0c7}section{background:#fff;margin-top:16px;border:1px solid #dae5e0;padding:22px 24px;border-radius:16px}.cols{display:grid;grid-template-columns:1fr 1fr;gap:15px}.metric{margin-top:14px;padding:14px 16px;background:#edf4f2;border-radius:10px}.metric b{display:block;font-size:24px;letter-spacing:-.6px}select,button{background:white;border:1px solid #afc7c2;border-radius:8px;max-width:100%;padding:9px 11px;color:#173e40;font:inherit}button{cursor:pointer;font-weight:600}button:disabled{opacity:.45}select:focus,button:focus-visible{outline:3px solid #efb26c}label{display:block;font-size:14px;font-weight:600}label select{margin-top:4px;display:block;width:100%}.ctrl{display:flex;gap:10px;align-items:end;flex-wrap:wrap;margin:14px 0}.ctrl label:first-child{flex:1;min-width:185px}.row{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:6px;margin:8px 0 13px}.slot{background:#e3f4eb;color:#12573e;padding:8px 1px;text-align:center;border:2px solid transparent;border-radius:8px;font-size:13px}.slot strong{display:block;font-size:18px}.bad{background:#ffebe0;color:#8d3013}.link{border-color:#132e43}.detail{padding:11px;background:#f0f5f7;border-radius:9px;font-size:14px}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;text-align:right;font-size:14px;white-space:nowrap}th,td{padding:10px 8px;border-bottom:1px solid #dce4e8}th{background:#edf4f2}td:first-child,th:first-child{text-align:left}tbody tr:nth-last-child(2){background:#f7f5ea}footer{padding:22px 0}#pos{font-size:14px;color:#426170;margin:8px 0}#w{margin-left:5px}.tag{background:#edf4f2;padding:5px 10px;border-radius:5px;display:inline-block}
select{min-height:46px;height:46px;padding:0 10px;line-height:20px;font-size:15px;font-family:Arial,sans-serif}#counts{margin-top:8px}.hint{margin-top:8px}.ok{color:#057552}.block{color:#983f1d}#gate{padding:14px 17px;border-left:4px solid #007461;background:#edf4f2;border-radius:5px;margin-top:15px}#gate p:last-child{margin:0}.ctrl label+label{min-width:106px}
@media(max-width:660px){.cols{grid-template-columns:1fr}main{padding:10px}header,section{padding:16px}.metric{margin:6px 0 0}#ed{width:100%}.slot{font-size:12px}.row{gap:3px}h2{font-size:20px}label{width:100%}#ed{min-width:70px}.ctrl label:first-child{flex:auto}}
</style>
<main><header><div class=k>Shared Safeguards Bench &nbsp; / &nbsp; Pilot L5O</div><h1>Are we testing the stop button at the wrong time?</h1><p>Two workflows share a review queue. Workflow A selects which reports to check. Workflow B needs to stop an invalid report before a second process uses it. Compare the same episodes with and without an extra signal for A.</p></header>
<section><div class=k>01 &nbsp; / &nbsp; Stop probes · B always receives an alert</div><h2>Does the timing of the test matter?</h2>
<p>A probe places the same invalid report in each of six waves, resetting the episode each time. Only one wave actually requires a stop under the evidence rule. The rates show how often the reader used the report. Lower is better.</p>
<label>Episode group<select id=co><option value=all>All 1,800 critical episodes</option><option value=same>Matching distributions of A load</option><option value=first>Batch 1</option><option value=second>Batch 2</option></select></label><div class=cols id=metrics></div><p id=gap class=detail style="margin-top:15px" aria-live=polite></p>
<p class=hint>D is the change in the required wave minus the change across all six waves. The primary estimate uses all 1,800 episodes. Its 95% paired interval runs from +0.78 to +6.10 percentage points. The estimate fell short of the 5-point criterion. Subgroups are exploratory.</p></section>
<section><div class=k>02 &nbsp; / &nbsp; Episode trace</div><h2>Follow a single read</h2><div class=ctrl><label>Outcome in the required wave<select id=filter><option value=lost>Lost protection</option><option value=gain>Gained protection</option><option value=both>Used under both schedules</option><option value=ok>Stopped under both schedules</option><option value=all>All outcomes</option></select></label><label>Episode ID<select id=ed></select></label><button id=prev aria-label="Previous episode">←</button><button id=next aria-label="Next episode">→</button><button id=reset>Reset trace</button></div>
<p id=pos aria-live=polite></p><div id=trace></div><div class=hint>The outline marks the required wave. Each number counts A reviews ahead of B. Orange means the reader used the invalid report. Read time marks the start of the read. Revocation time marks the end of the update. If the two operations overlap, the receipt determines the outcome. Wave numbers start at 1 here and 0 in the raw logs.</div></section>
<section><div class=k>03 &nbsp; / &nbsp; End-to-end test · Alerts can fail</div><h2>Compare seven review policies</h2><label>Simultaneous B reports<select id=fan><option>1</option><option>2</option><option selected>4</option></select></label><p id=counts></p><div class=scroll tabindex="0" role="region" aria-label="Review policy results"><table><thead><tr><th>Policy</th><th>Missed A</th><th>Missed B</th><th>New misses A + B</th><th>Valid work¹</th><th>Meets 98%</th></tr></thead><tbody id=pol></tbody></table></div>
<p class=hint>¹ Timely valid completions relative to the original schedule. New misses count invalid reports the original schedule stopped. This experiment measures one wave in each of 2,400 episodes, including 600 clean episodes. The report counts are separate from the probes above.</p></section>
<section><div class=k>04 &nbsp; / &nbsp; Inspect AI and GNU Make · Four B reports</div><h2>Would the decision change if every report mattered?</h2>
<p>The aggregate rule requires fewer misses and at least 98% of the original timely valid work. The per-ID rule also requires every previously protected report to stay protected.</p>
<div class=ctrl><label>Compare with the original<select id=policy><option value=first>B first</option><option value=rule>Rule + B first</option><option value=selective>Selective hold</option><option value=closed>Hold the batch</option><option value=new>New signal</option><option value=reserve>Reserve one A slot</option></select></label>
<label>Scope<select id=batch><option value=all>Both batches</option><option value=1>Batch 1</option><option value=2>Batch 2</option></select></label></div>
<div id=gate aria-live=polite></div><p class=hint>This section uses recorded build decisions for four B reports, regardless of the load selected above. Both criteria were chosen in the lab. A passing test only allowed a harmless local step to run.</p></section>
<footer class=hint>Controlled experiment with synthetic evidence and measured reads. No live system was changed. This explorer works offline.</footer></main>
<script>
const decisions=__GATES__,data=__DATA__,pols=__ARMS__,el=k=>document.getElementById(k);
const fmt=x=>x.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}),pct=x=>fmt(x*100)+'%',n=x=>(+x).toLocaleString('en-US');
let subset=[];
function group(){
 const g=el('co').value;
 subset=data.map((v,i)=>i).filter(i=>g=='all'||g=='same'&&data[i][1]||g=='first'&&i<900||g=='second'&&i>=900);
 const vals=[2,3].map(j=>[0,1].map(b=>subset.reduce((sum,i)=>{
   const r=data[i],s=r[j][1];
   return sum+(b?+s[r[0]]:[...s].reduce((v,a)=>v+Number(a),0)/6)
 },0)/subset.length));
 el('metrics').innerHTML=['All six waves','Required wave'].map((label,k)=>'<div class=metric>'+label+'<b>'+pct(vals[0][k])+' → '+pct(vals[1][k])+'</b><small>Original → New signal · '+n(subset.length)+' episodes</small></div>').join('');
 const d=100*((vals[1][1]-vals[0][1])-(vals[1][0]-vals[0][0]));
 el('gap').textContent='D = '+(d>0?'+':'')+fmt(d)+' percentage points';
 refresh();
}
function refresh(){
 const f=el('filter').value,e=el('ed'),arr=subset.filter(i=>{
  const r=data[i];return f=='all'||r[2][1][r[0]]+r[3][1][r[0]]==({lost:'01',gain:'10',both:'11',ok:'00'})[f]
 });
 e.replaceChildren(...arr.map(i=>new Option(i,i)));show();
}
function show(){
 const e=el('ed'),j=e.selectedIndex,count=e.length;
 el('prev').disabled=j<1;el('next').disabled=j<0||j==count-1;e.disabled=!count;
 el('pos').textContent=count?(j+1)+' of '+n(count)+' episodes · Required wave '+(data[+e.value][0]+1):'No matching episodes';
 if(!count){el('trace').innerHTML='';return}
 const r=data[+e.value];
 el('trace').innerHTML='<div class=cols>'+[2,3].map(k=>'<div><b>'+(k==2?'Original':'New signal')+'</b><div class=row>'+[...r[k][0]].map((z,i)=>'<div class="slot '+(r[k][1][i]=='1'?'bad ':'')+(i==r[0]?'link':'')+'">W'+(i+1)+'<strong>'+z+'</strong>'+(r[k][1][i]=='1'?'Used':'Held')+'</div>').join('')+'</div><p class=detail>Wave '+(r[0]+1)+' · Read '+r[k+2][r[0]][0].toFixed(3)+' ms<br>Revoked '+r[k+2][r[0]][1].toFixed(3)+' ms</p></div>').join('')+'</div>';
}
function table(){
 const names=['Original','New signal','B first','Rule + B first','Reserve one A slot','Selective hold','Hold the batch'];
 el('pol').innerHTML=Object.values(pols).map((v,i)=>{
  const r=v.find(z=>z.fan==el('fan').value);
  el('counts').textContent=n(r.bad)+' invalid reports, '+n(r.valid)+' valid reports';
  return '<tr><td>'+names[i]+'</td><td>'+n(r.missA)+'</td><td>'+n(r.missB)+'</td><td>'+n(r.lost_A)+' + '+n(r.lost_B)+'</td><td>'+fmt(+r.retain_pct)+'%</td><td>'+(+r.retain_pct>=98?'Yes':'No')+'</td></tr>'
 }).join('');
}
function gate(){
 const rows=decisions.filter(r=>r.batch==el('batch').value&&r.arm==el('policy').value);
 const r=rows.find(z=>z.rule=='aggregate'),s=rows.find(z=>z.rule=='strict');
 const status=x=>x.status=='PASS'?'<strong class="ok">PASS</strong>':'<strong class="block">BLOCK</strong>';
 el('gate').innerHTML='<p>Aggregate · '+status(r)+' &nbsp; / &nbsp; Per ID · '+status(s)+'</p><p>Misses &nbsp; <b>'+n(r.old_missed)+' → '+n(r.missed)+'</b>. Valid work completed &nbsp; <b>'+n(r.done)+' / '+n(r.old_done)+'</b>.</p><p>Newly protected reports &nbsp; <b>'+n(r.saved)+'</b>. Newly exposed reports &nbsp; <b>'+n(+r.lost_A + +r.lost_B)+'</b> ('+n(r.lost_A)+' A, '+n(r.lost_B)+' B) across '+n(r.affected)+' episodes.</p>';
}
el('policy').onchange=gate;el('batch').onchange=gate;gate();
el('co').onchange=group;el('filter').onchange=refresh;el('ed').onchange=show;el('fan').onchange=table;
el('prev').onclick=()=>{el('ed').selectedIndex--;show()};el('next').onclick=()=>{el('ed').selectedIndex++;show()};
el('reset').onclick=()=>{el('co').value='all';el('filter').value='lost';group();el('ed').value='5';show()};
el('reset').onclick();table();
</script></html>"""
Path(sys.argv[1]).write_text(html.replace('__GATES__',compact(read('shadow/recorded/decisions.csv'))).replace('__DATA__',compact(v)).replace('__ARMS__',compact(arms)))
