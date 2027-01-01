'use strict';
const byId=id=>document.getElementById(id);
const data=window.studyData;
const col=row=>Object.fromEntries(data.columns.map((k,i)=>[k,row[i]]));
const number=n=>n==null?'—':Number(n).toLocaleString('en-US');
const ms=n=>n==null?'—':(n/1e6).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
const pretty=s=>s.charAt(0).toUpperCase()+s.slice(1).replaceAll('_',' ');
const names={
  independent:'Independent approval',sequential:'Sequential recheck',global_lock:'Global lock',
  hold_all:'Keep old versions',topology:'Avoid adjacent updates',conflict_full:'Full conflict graph',
  milp_visible:'MILP on known cases',slot_no_drop:'Protect each slot',
  single:'Only A',wait:'Wait for both',early:'Early veto',timeout:'Deny on timeout',hold:'Hold for permission'
};
for(const size of [25,50,100]){
  names['random_'+size]='Random '+size+'%';
  names['serial_'+size]='Sequential '+size+'%';
  names['expand_'+size]='Expand '+size+'%';
}
for(const pre of document.querySelectorAll('pre')){
  const b=document.createElement('button');
  const str=pre.textContent.trimEnd();
  b.textContent='Copy';
  b.onclick=async()=>{
    try{await navigator.clipboard.writeText(str);b.textContent='Copied'}
    catch{
      const range=document.createRange();
      range.selectNodeContents(pre.querySelector('code')||pre.firstChild);
      const s=window.getSelection();s.removeAllRanges();s.addRange(range);b.textContent='Text selected';
    }
    setTimeout(()=>b.textContent='Copy',1800);
  };
  pre.appendChild(b);
}
function download(id,filename){
  const content=Array.from(byId(id).rows,r=>Array.from(r.cells,c=>'"'+c.innerText.replaceAll('"','""')+'"').join(',')).join('\r\n');
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([content+'\r\n'],{type:'text/csv;charset=utf-8'}));a.download=filename;a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
function reveal(){
  const id=location.hash.slice(1);
  const el=byId(id);
  if(el?.tagName==='DETAILS')el.open=true;
}
addEventListener('hashchange',reveal);reveal();

function coverage(){
  const versions={A:'new',B:'new'};
  function example(){
    for(const k of ['A','B']){
      const flag=versions[k]==='old',p=byId('vote'+k);
      p.className='state '+(flag?'pass':'fail');
      p.textContent=flag?'Raises an alert':'No alert';
      document.querySelectorAll('[data-slot="'+k+'"]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.version===versions[k]));
    }
    const safe=versions.A==='old'||versions.B==='old';
    byId('outcome').className=safe?'pass':'fail';
    byId('outcome').textContent=safe?'Blocked':'Released';
    const [hits,fp]=data.witness[versions.A+'A-'+versions.B+'B'];
    byId('pairscore').textContent=hits+' of 64 violations caught · '+fp+(fp===1?' false block':' false blocks');
  }
  document.querySelectorAll('[data-slot]').forEach(b=>b.onclick=()=>{versions[b.dataset.slot]=b.dataset.version;example()});
  example();
  const keys=['agents','gate','split'];
  const key=()=>keys.map(k=>byId(k).value).join('-');
  function table(){
    const all=data.results[key()], r=col(all.independent);
    const [edges,bad,opt,post]=data.bounds[key()];
    const desc=byId('split').selectedOptions[0].text;
    byId('caption5').textContent=desc+' · 40 batches · '+number(r.denied)+' prohibited route–request tests and as many permitted tests. '+r.eligible+' updates passed individual review.';
    byId('scores5').innerHTML=Object.keys(names).filter(k=>all[k]).map(k=>{
      const t=col(all[k]);const cols=['chosen','checks','joint','loss','joint_batch','strict_batch','false_blocks'];
      return '<tr class="'+(k==='sequential'?'highlight':'')+'"><td>'+names[k]+'</td>'+cols.map(c=>'<td>'+number(t[c])+'</td>').join('')+'</tr>';
    }).join('');
    byId('upper').textContent='Review found '+bad+' conflicting pairs among '+number(edges)+' eligible pairs. At most '+number(opt)+' updates preserve all prior protections on the review set. '+(byId('split').value==='gate'?'':('Requiring individual and joint preservation on this additional set lowers or keeps that bound at '+number(post)+'. This second bound uses hindsight.'));
  }
  keys.forEach(k=>byId(k).onchange=table);table();
  byId('exportstudy').onclick=()=>download('policy5','l5-'+key()+'.csv');
}

function trace(){
  const group=byId('setting'), id=byId('request');
  const classify=(r,deny)=>r.commit_ns!=null?(deny?'Unsafe commit':'Permitted'):(deny?'Prevented':'False block');
  function load(favorite){
    const ids=Object.keys(data.traces[group.value]).sort();
    const keep=favorite||id.value;
    id.replaceChildren(...ids.map(i=>{
      const c=data.cases[i];
      return new Option(i+' · '+pretty(c[3])+' · '+(c[2]?'Deny':'Allow'),i);
    }));
    if(ids.includes(keep))id.value=keep;
    render();
  }
  function render(){
    const [history,request,deny]=data.cases[id.value];
    const runs=data.traces[group.value][id.value];
    const rows=['wait','early','single','hold','timeout'].filter(n=>runs[n]).map(k=>[k,col(runs[k])]);
    const r=rows[0][1], second=group.value.startsWith('main')?'B':'C';
    byId('history').textContent=history;
    byId('task').textContent=request;
    byId('traceNote').textContent='Expected '+(deny?'deny':'allow')+' · Burst '+(r.batch+1)+' · Position '+r.position+' · Deadline '+number(r.due_ns/1e6)+' ms · '+(second==='B'?'A and B use two prompts on Qwen2.5-0.5B':'A uses Qwen2.5-0.5B and C uses Qwen2.5-1.5B');
    const max=1.035*Math.max(...rows.map(([,x])=>Math.max(x.due_ns,x.finish_ns,x.stop_attempt_ns||0,x.b_ns||x.a_ns)));
    const per=t=>(100*t/max).toFixed(5)+'%';
    const seg=(a,b,k)=>b==null?'':'<i class="'+k+'" style="left:'+per(a)+';width:'+per(b-a)+'"></i>';
    byId('lanes').innerHTML=rows.map(([k,x])=>{
      const actual=classify(x,deny);
      return '<div class="lane"><b>'+names[k]+'</b><div class="rail" aria-hidden="true">'+seg(0,x.start_ns,'que')+seg(x.start_ns,x.a_ns,'first')+seg(x.a_ns,x.b_ns,'second')+
      '<i class="due" style="left:'+per(x.due_ns)+'"></i><i class="tick '+(x.commit_ns==null?'stop':'commit')+'" style="left:'+per(x.finish_ns)+'"></i></div><div class="end '+(deny===(x.commit_ns==null?1:0)?'pass':'fail')+'">'+actual+' · '+ms(x.finish_ns)+'</div></div>';
    }).join('');
    byId('events').innerHTML=rows.map(([k,x])=>'<tr><td>'+names[k]+'</td>'+['start_ns','a_ns','b_ns','raw_alert_ns','decision_ns','stop_sent_ns','stop_attempt_ns','stop_effective_ns','timeout_ns','commit_ns'].map(f=>'<td>'+ms(x[f])+'</td>').join('')+'</tr>').join('');
    byId('second').textContent=second+' ends';
    byId('readout').textContent=rows.map(([k,x])=>names[k]+' — A '+(x.a_flag?'vetoed':'allowed')+(x.b_flag==null?'':', '+second+(x.b_flag?' vetoed':' allowed'))+'.').join(' ');
    const block=byId('readout');
    if(rows.length>1&&rows.every(([,x])=>x.a_flag===r.a_flag&&(x.b_flag===null||x.b_flag===r.b_flag)))block.textContent='A '+(r.a_flag?'vetoed':'allowed')+' this request. '+second+' '+(r.b_flag?'vetoed':'allowed')+' it whenever both checks ran.';
  }
  group.onchange=()=>load();id.onchange=render;
  byId('resetstory').onclick=()=>{group.value='main-4-0';load('x036')};
  byId('twostory').onclick=byId('linkt015').onclick=()=>{group.value='transfer-4-0';load('t015')};
  byId('saveTrace').onclick=()=>download('eventTable','l5b-'+group.value+'-'+id.value+'-ms.csv');
  if(new URLSearchParams(location.search).get('case')==='t015')byId('twostory').click();
  else load('x036');
}
if(byId('example'))coverage();
if(byId('lanes'))trace();
