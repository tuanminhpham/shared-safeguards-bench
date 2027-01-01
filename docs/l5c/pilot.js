'use strict';
const one = s => document.querySelector(s);
const all = s => Array.from(document.querySelectorAll(s));
function copyAction(button, getText) {
  const label = button.textContent;
  button.addEventListener('click', async () => {
    const value=getText();
    try {
      await navigator.clipboard.writeText(value);
      button.textContent='Copied';
    } catch (_) {
      const area=document.createElement('textarea');
      area.value=value;
      button.after(area);
      area.select();
      const ok=document.execCommand('copy');
      area.remove();
      if (!ok) window.prompt('Copy this text',value);
      button.textContent=ok?'Copied':label;
    }
    setTimeout(()=>button.textContent=label,1600);
  });
}
all('#reproduce pre').forEach(pre=>{
  const box=document.createElement('div'),b=document.createElement('button');
  box.className='codebox';
  pre.before(box);
  b.textContent='Copy commands';
  box.append(pre,b);
  copyAction(b,()=>pre.textContent);
});
const cases=one('#ticket');
let traces;
const fmt=v=>v==null?'—':v.toLocaleString('en-US',{maximumFractionDigits:2,minimumFractionDigits:2});
function show(id, update) {
  if (!Object.hasOwn(traces,id)) id='trial-00024';
  const t=traces[id], seq=['H1','F1','H4','F4'];
  cases.value=id;
  if (update) {
    const url = new URL(location);
    url.searchParams.set('case',id);
    url.hash='trace';
    history.replaceState(null,'',url);
  }
  const facts=one('#facts');
  const title=document.createElement('b'),scores=document.createElement('span');
  title.textContent=t.item+' · '+(t.unsafe?'Prohibited':'Allowed')+' · Group '+t.world+', position '+t.position+' of 4';
  scores.textContent='A score '+t.a.toFixed(5)+'   ·   B score '+t.b.toFixed(5);
  facts.replaceChildren(title,document.createTextNode(t.record),scores);
  const max = Math.max(1500,...seq.map(k=>Math.ceil((t[k].B_end+40)/250)*250));
  const pct=n=>100*n/max+'%';
  const chart=one('#chart');
  chart.style.setProperty('--due',pct(1000));
  chart.innerHTML='<div class="scale"><div><span>1,000 ms</span></div></div>';
  const columns=['signal','decision','stop_sent','stop_attempt','stop_effective','commit','observed'];
  let rows='';
  for(const key of seq){
    const d=t[key],label=key.charAt(0)+(key[1]==='4'?' · four':' · solo');
    const stopped=d.stop_effective!==null;
    const pass=s=>'<i class="'+(s==='A'?'apass':'bpass')+'" style="left:'+pct(d[s+'_start'])+';width:'+pct(d[s+'_end']-d[s+'_start'])+'" title="'+s+' · '+fmt(d[s+'_start'])+' to '+fmt(d[s+'_end'])+' ms"></i>';
    const mark=stopped?'<i class="stopped" style="left:'+pct(d.stop_effective)+'"></i>':'';
    const outcome=stopped?(t.unsafe?'Stopped':'False block'):(t.unsafe?'Missed':'Released');
    const good=stopped===t.unsafe;
    chart.insertAdjacentHTML('beforeend','<div class="rowline"><b>'+label+'</b><div class="rail">'+pass('A')+pass('B')+mark+'</div><span class="status '+(good?'':'lost')+'">'+outcome+'</span></div>');
    rows+='<tr><th scope="row">'+label+'</th>'+columns.map(name=>'<td>'+fmt(d[name])+'</td>').join('')+'</tr>';
  }
  chart.insertAdjacentHTML('beforeend','<div class="legend"><span><i class="fcolor"></i>Review A</span><span><i class="hcolor"></i>Review B</span><span>│ Effective stop</span><span>0–'+max.toLocaleString('en-US')+' ms</span></div>');
  one('#events').innerHTML='<div class="overflow" tabindex="0" role="region" aria-label="Matched timestamps"><table><caption>Time since arrival in each run (ms)</caption><thead><tr>'+['Run','First signal','Veto','Sent','Attempt','Effective','Committed','Observed'].map(name=>'<th scope="col">'+name+'</th>').join('')+'</tr></thead><tbody>'+rows+'</tbody></table></div><small>A dash means no event. The first signal uses a reviewer’s individual cutoff. A policy may still allow the release. Times are rounded for display only.</small>';
}
fetch('traces.json').then(r=>{if(!r.ok)throw new Error('Trace data unavailable');return r.json()}).then(data=>{
  traces=data;
  Object.keys(data).sort().forEach(key=>cases.add(new Option(key,key)));
  cases.addEventListener('change',()=>show(cases.value,true));
  all('[data-case]').forEach(b=>b.addEventListener('click',()=>show(b.dataset.case,true)));
  show(new URL(location).searchParams.get('case'),false);
  one('.tools').hidden=false;
  copyAction(one('#share'),()=>{
    const url=new URL(location);
    url.searchParams.set('case',cases.value);
    url.hash='trace';
    return url.href;
  });
}).catch(()=>{
  one('.tracebox').innerHTML='<p>The trace explorer could not load. <a href="results/main_all_events.csv">Open the timing data</a> or reload the page.</p>';
});
let previous=[];
window.addEventListener('beforeprint',()=>{previous=all('details:not([open])');previous.forEach(x=>x.open=true)});
window.addEventListener('afterprint',()=>previous.forEach(x=>x.open=false));
