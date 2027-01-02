(()=>{
'use strict';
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
})();

// The policy comparisons use common draws. Keep the measured values intact.
(() => {
  'use strict';
  const source=document.getElementById('a-source'), labels=document.getElementById('a-labels');
  const cutoff=document.getElementById('a-threshold');
  const data=window.L5LAudit;
  if (!source || !data) return;
  for(let i=60;i<=95;i+=5) cutoff.add(new Option(i+'%',String(i)));
  const names={random:'Random',disputes_first:'Most disputed first',disputes_last:'Least disputed first',
    most_stable:'Most stable votes first',least_stable:'Fewest stable votes first'};
  const fmt=v=>(Math.round((v+1e-10)*100)/100).toFixed(2);
  function refresh(){
    const selected=data.filter(([set,order,b,t])=>set===source.value && labels.value===b && cutoff.value===t);
    const rows=document.getElementById('a-rows');
    rows.replaceChildren();
    for(const [,order,,,pass,fail,pending] of selected){
      const row=rows.insertRow(), heading=document.createElement('th');
      heading.scope='row';
      heading.textContent=names[order];
      row.append(heading);
      if(order==='most_stable') row.className='wash';
      for(const v of [pass,fail,pending]) row.insertCell().textContent=fmt(v);
    }
    const count=source.value==='all'?102:93;
    document.getElementById('a-caption').textContent=labels.value+' of '+count+' labels restored · '+cutoff.value+'% cutoff · mean over 2,000 draws';
    const pending=k=>selected.find(r=>r[1]===k)[6];
    const baseline=pending('random'), gain=baseline-pending('most_stable');
    document.getElementById('a-summary').textContent=gain===0?
      'The two policies leave the same mean number of decisions pending at this cutoff.':
      'Restoring labels with the most stable votes first left '+fmt(Math.abs(gain))+
      (gain>0?' fewer':' more')+' decisions pending than random review'+
      (baseline>0?' ('+(100*Math.abs(gain)/baseline).toFixed(1)+'% '+(gain>0?'lower':'higher')+').':'.');
  }
  function reset(){
    source.value='all';labels.value='51';cutoff.value='75';refresh();
  }
  for(const input of [source,labels,cutoff]) input.addEventListener('change',refresh);
  document.getElementById('a-reset').addEventListener('click',reset);
  reset();
  document.getElementById('audit-controls').hidden=false;
})();
