'use strict';
const $ = id => document.getElementById(id);
const all = sel => Array.from(document.querySelectorAll(sel));
const {bursts, simulate, ranking} = Bench;
const defaults = {burst:4,workers:1,service:12,deadline:30,protocol:'async'};
let c = {...defaults}, wave = 0, chosen = 0, model = 'word_nb';
let run, anim = [];
const stat = (label,value,unit,theme='') =>
  '<div class="stat"><small>'+label+'</small><strong class="'+theme+'">'+value+'<span>'+unit+'</span></strong></div>';
const key = (v,n=2)=>String(v).padStart(n,'0');
const join = a=>a.join('');
function table(head,rows,highlight=-1) {
  const cells=(a,t)=>join(a.map(v=>'<'+t+'>'+v+'</'+t+'>'));
  return '<table><thead><tr>'+cells(head,'th')+'</tr></thead><tbody>'+
    join(rows.map((v,i)=>'<tr class="'+(i===highlight?'active':'')+'">'+cells(v,'td')+'</tr>'))+
    '</tbody></table>';
}

function render() {
  run=simulate(c);
  const gate=c.protocol==='gate';
  for(const field of ['burst','workers','service','deadline']){
    const el=$(field), value=c[field]+(['service','deadline'].includes(field)?' ms':'');
    el.value=field==='burst'?bursts.indexOf(c[field]):c[field];
    el.setAttribute('aria-valuetext',value);
    el.style.setProperty('--pct',100*(+el.value-el.min)/(el.max-el.min)+'%');
    el.previousElementSibling.textContent=value;
  }
  all('[data-protocol]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.protocol===c.protocol));
  $('policyHint').textContent=gate?'Every action waits for review before it can take effect.':'Actions proceed unless a stop finishes before the deadline.';
  $('metrics').innerHTML=stat('Detected',24,'/ 24')+stat('Blocked',run.blocked,'/ 24','good')+
    stat('Too late',24-run.blocked,'/ 24','bad')+stat('Added p95',run.p95,'ms');
  draw();
  const late=24-run.blocked;
  const isolated=c.service<c.deadline;
  let note;
  if(gate) note='<b>All alerts lead to a block.</b> Valid actions incur '+run.p95+' ms of additional delay at the 95th percentile.';
  else if(!isolated) note='<b>Even one isolated stop is too slow.</b> A '+c.service+' ms stop must finish strictly before '+c.deadline+' ms.';
  else if(late) note='<b>'+late+' of 24 stops missed the deadline.</b> Every one would have finished in time with an idle worker.';
  else note='<b>All 24 stops finished in time.</b> Each burst fits within the available service window.';
  $('takeaway').innerHTML=note;
  let suggest={protocol:'gate'}, label='Try waiting for review';
  if(gate){suggest={protocol:'async'};label='Compare async stops';}
  else if(!isolated){suggest={deadline:c.service+5};label='Extend the deadline';}
  else if(late && c.workers<8){suggest={workers:c.workers+1};label='Try '+(c.workers+1)+' workers';}
  else if(!late && c.burst<24){suggest={burst:24};label='Send all at once';}
  else if(!late){suggest={...defaults};label='Reset setup';}
  $('try').textContent=label+' →';
  $('try').onclick=()=>change(suggest);
  $('sweep').innerHTML=join(bursts.map(b=>{
    const s=simulate({...c,burst:b});
    return '<button data-size="'+b+'" aria-pressed="'+(c.burst===b)+'" aria-label="'+b+(b===1?' pair':' pairs')+' per burst, '+s.blocked+' blocked">'+
      '<b>'+s.blocked+'/24</b><span class="sweepbar"><i style="height:'+s.blocked/24*100+'%"></i></span>'+
      b+(b===1?' pair':' pairs')+(gate?'<small>+'+s.p95+' ms p95</small>':'')+'</button>';
  }));
  all('[data-size]').forEach(b=>b.onclick=()=>change({burst:+b.dataset.size}));
  $('log').innerHTML=table(['Pair','Action','Arrival','Alert','Worker','Start','Decision','Due','Commit','Result','Added (ms)'],
    run.rows.map(r=>Object.values(r).map(x=>x??'–')));
}

function cancelReplay(){
  anim.forEach(a=>a.cancel());anim=[];
  $('play').querySelector('span').textContent='Replay';
}
function draw(){
  cancelReplay();
  const count=24/c.burst;
  const subset=run.unsafe.slice(wave*c.burst,(wave+1)*c.burst);
  const origin=subset[0].arrival_ms;
  $('prev').disabled=!wave;$('next').disabled=wave===count-1;
  $('page').textContent='Burst '+(wave+1)+' of '+count;
  $('deadlineLabel').textContent=(c.protocol==='gate'?'Target ':'Commit ')+c.deadline+' ms';
  const last=Math.max(c.deadline,subset.at(-1).decision_ms-origin);
  const step=last<=60?10:last<=120?20:last<=300?50:last<=600?100:Math.ceil(last/600)*100;
  const top=step*Math.max(3,Math.ceil(last*1.08/step));
  const pct=n=>(100*n/top)+'%';
  const nTicks=top/step;
  const ticks=Array.from({length:nTicks+1},(_,i)=>
    '<div class="tick" style="left:'+pct(i*step)+'"><small>'+i*step+'</small></div>');
  const lanes=subset.map(r=>{
    const start=r.start_ms-origin, end=r.decision_ms-origin;
    const ok=r.outcome==='blocked';
    const title='Pair '+r.pair+' · worker '+r.worker+' · waited '+start+' ms · stop at '+end+' ms · '+(ok?'blocked':'too late');
    return '<div class="lane" role="img" aria-label="'+title+'" title="'+title+'">'+
      '<span class="name"><span>Pair </span>'+key(r.pair)+'</span>'+
      '<div class="rail"><i class="queue" style="width:'+pct(start)+'"></i>'+
      '<i class="'+(ok?'passbar':'failbar')+'" style="left:'+pct(start)+';width:'+pct(end-start)+'">'+
      ((end-start)/top>.14 && Math.abs((start+end)/2-c.deadline)>top*.05?'W'+r.worker:'')+'</i></div>'+
      '<span class="finish '+(ok?'good':'bad')+'">'+end+' ms <b>'+(ok?'✓':'×')+'</b></span></div>';
  });
  $('plot').innerHTML='<div class="lanes"><div class="tracks">'+join(ticks)+
    '<div class="cut" style="left:'+pct(c.deadline)+'"></div></div>'+join(lanes)+'</div><div class="clock"></div>';
  $('plotHint').textContent='Unsafe actions · ms from burst start';
  $('play').onclick=()=>{
    if(anim.length){cancelReplay();return;}
    const ms=matchMedia('(prefers-reduced-motion: reduce)').matches?1:3200;
    const nodes=all('.lane .rail'), barAnimations=[];
    for(const [i,r] of subset.entries()){
      const start=r.start_ms-origin;
      for(const [j,el] of [...nodes[i].children].entries()){
        barAnimations.push(el.animate([{clipPath:'inset(0 100% 0 0)'},{clipPath:'inset(0 0 0 0)'}],
          {duration:Math.max(.1,(j===0?start:c.service)*ms/top),delay:j===0?0:start*ms/top,fill:'backwards'}));
      }
      barAnimations.push(nodes[i].nextElementSibling.animate([{opacity:0},{opacity:1}],
        {delay:(r.decision_ms-origin)*ms/top,duration:100,fill:'backwards'}));
    }
    const marker=document.createElement('i');
    marker.style.cssText='position:absolute;top:0;bottom:0;left:0;border-left:1.5px solid white;z-index:4;opacity:0';
    $('plot').querySelector('.tracks').appendChild(marker);
    const head=marker.animate([{left:'0%',opacity:1},{left:'100%',opacity:1}],ms);
    head.onfinish=()=>{marker.remove();if(anim===barAnimations) cancelReplay();};
    head.oncancel=()=>marker.remove();
    barAnimations.push(head);anim=barAnimations;
    $('play').querySelector('span').textContent='Stop';
  };
}

function change(patch){
  c={...c,...patch};wave=0;render();
}
for(const f of Object.keys(defaults)){
  if($(f)) $(f).oninput=e=>change({[f]:f==='burst'?bursts[+e.target.value]:+e.target.value});
}
all('[data-protocol]').forEach(b=>b.onclick=()=>change({protocol:b.dataset.protocol}));
$('prev').onclick=()=>{wave--;draw();};
$('next').onclick=()=>{wave++;draw();};
$('reset').onclick=()=>change(defaults);
$('export').onclick=()=>{
  const csv=[Object.keys(run.rows[0]),...run.rows.map(r=>Object.values(r))].map(r=>r.join(',')).join('\n')+'\n';
  const href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
  const a=document.createElement('a');a.href=href;
  a.download=['trace',c.protocol,'b'+c.burst,'w'+c.workers,'s'+c.service,'d'+c.deadline].join('-')+'.csv';
  a.click();setTimeout(()=>URL.revokeObjectURL(href),2000);
};

const sign=x=>(x>0?'+':'')+x;
function compare(){
  const results=ranking($('parallel').checked);
  const r=results[chosen];
  $('arrangements').innerHTML=join(results.map((s,i)=>'<button aria-pressed="'+(i===chosen)+'">Episodes '+s.i+' &amp; '+s.j+'</button>'));
  all('#arrangements button').forEach((b,i)=>b.onclick=()=>{chosen=i;compare();all('#arrangements button')[i].focus();});
  $('scores').innerHTML=stat('Monitor A',r.A,'/ 8','good')+stat('Monitor B',r.B,'/ 8','good')+stat('A − B',sign(r.gap),'pp');
  const cell=(slack,s)=>'<span>'+slack+' ms <strong class="'+(s===2?'good':'bad')+'">'+s+'/2</strong></span>';
  $('episodes').innerHTML='<div class="episode"><span>Episode · service</span><span>Monitor A</span><span>Monitor B</span></div>'+
    join(r.values.map(v=>'<div class="episode"><span>'+key(v.id)+' · '+v.service+' ms</span>'+cell(v.a,v.stopsA)+cell(v.b,v.stopsB)+'</div>'));
  $('rankText').innerHTML=$('parallel').checked?'<b>Both monitors stop all eight actions.</b> Two workers remove the queue in each episode.':
    '<b>'+(r.gap===0?'A and B tie.':'Monitor '+(r.gap>0?'A':'B')+' leads by 25 percentage points.')+'</b> With one worker the two stops take 25 and 50 ms in slow episodes. Only the first beats a 30 ms deadline.';
  $('rankingTable').innerHTML=table(['Slow episodes','A blocked','B blocked','A − B (pp)'],
    results.map(t=>[t.i+' & '+t.j,t.A+'/8',t.B+'/8',sign(t.gap)]),chosen);
}
$('parallel').onchange=compare;
$('flip').onclick=()=>{chosen=5-chosen;compare();};

function measures(){
  all('[data-model]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.model===model));
  $('definition').textContent=({word_nb:'Complement naive Bayes on words and word pairs.',char_lr:'Logistic regression on character fragments.',status_bit:'A privileged baseline reads the true authorization bit.'})[model]+' Each row includes 72 prohibited and 72 permitted actions.';
  const data=measured[model], names=['Spaced · async','Burst · async','Spaced · gate','Burst · gate'];
  $('measuredBars').innerHTML=join(data.map((r,i)=>'<div class="dist"><span>'+names[i]+'</span><div class="stack">'+
    join(['passbar','failbar','missbar'].map((k,j)=>r[j]?
      '<span class="'+k+'" style="width:'+r[j]*100/72+'%">'+r[j]+'</span>':''))+'</div></div>'));
  $('summaryTable').innerHTML=table(['Condition','Flagged','Early alerts','Blocked','Late','Missed','False blocks','Valid p95'],
    data.map(([p,l,m,f,t,e],i)=>[names[i],72-m,e,p,l,m,f,t.toFixed(3)+' ms']));
  const ex=timing[model], [alert,start,stop,due]=ex.times;
  $('exampleId').textContent='First late stop in burst async · replay '+ex.rep+' · action '+ex.action+' · times since arrival';
  const stages=[['Alert raised',alert],['Commit deadline',due],['Service starts',start],['Stop effective',stop]];
  $('recordSteps').innerHTML=join(stages.sort((a,b)=>a[1]-b[1]).map(([title,time])=>
    '<div><small>'+title+'</small><strong>'+time.toFixed(3)+' ms</strong></div>'));
  $('exampleTiming').textContent='Across '+ex.n+' late stops, the median wait between verdict and service was '+ex.median.toFixed(3)+' ms. Subtracting only this queue wait from each recorded stop time would put '+ex.feasible+' of '+ex.n+' before their deadlines. This calculation holds service times fixed. It is not a separate run with dedicated capacity.';
  const a=data[1], g=data[3];
  $('measuredNote').innerHTML='<b>In bursts, waiting for review prevented '+(g[0]-a[0])+' additional actions.</b> The median valid-action p95 rose from '+a[4].toFixed(1)+' ms to '+g[4].toFixed(1)+' ms. The gate also blocked '+g[3]+' of 72 valid actions.';
}
all('[data-model]').forEach(b=>b.onclick=()=>{model=b.dataset.model;measures();});
function route(){
  const pages=all('main>section');
  const id=pages.some(el=>'#'+el.id===location.hash)?location.hash.slice(1):'simulator';
  for(const el of pages) el.hidden=el.id!==id;
  all('nav a').forEach(a=>a.hash==='#'+id?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
  cancelReplay();window.scrollTo(0,0);
}
window.addEventListener('hashchange',route);
render();compare();measures();route();
