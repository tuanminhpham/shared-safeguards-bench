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
// All records are local to the published study. No model or live service runs here.
(() => {
  if (!window.L5F) return;
  const {boards,charts}=window.L5F;
  const board=one('#board'), panel=one('#panel'), protocol=one('#protocol');
  const params=new URLSearchParams(location.search);
  const labels=['A','B','C'];
  const fmt=n=>Number(n).toLocaleString('en-US');
  const select=(el,id,fallback)=>{
    el.value=params.get(id)||fallback;
    if (el.selectedIndex<0) el.value=fallback;
  };
  for(const row of boards) board.add(new Option('Board '+row.id,row.id));
  select(board,'board','9');
  select(panel,'panel','upgrade0');
  select(protocol,'rule','whole');
  const roles=['Warning','Evacuation','Medical'];
  const pair=a=>labels.filter(l=>l!==a).join('');
  const sites=s=>s.split('').join(' + ');
  function url(){
    const u=new URL(location.href);
    u.search=new URLSearchParams({board:board.value,panel:panel.value,rule:protocol.value});
    u.hash='trace';
    history.replaceState(null,'',u);
    return u.href;
  }
  function update(interactive){
    const b=boards[+board.value], selected=panel.value;
    const [omits,gate,whole]=b.cases[selected];
    const support=labels.map(a=>3-Array.from(omits).filter(x=>x===a).length);
    const accepted=labels.filter((a,i)=>support[i]>=2).join('');
    const proper=roles.filter((_,i)=>omits[i]===b.key[i]).length;
    const names=b.sites.split(' ');
    const models=['Qwen3-4B','Phi-3.5 Mini',selected.startsWith('upgrade')?'Qwen3-8B':'SmolLM2'];
    const due=protocol.value==='gate'?gate:protocol.value==='whole'?whole:pair(b.total);
    const served=b.resolved.reduce((t,row,i)=>t+(due.includes(labels[i])?row.reduce((a,c)=>a+c,0):0),0);
    const groups=b.resolved.map((ns,j)=>'<tr><th scope="row">'+labels[j]+' · '+names[j]+'</th>'+ns.map(n=>'<td>'+n+'</td>').join('')+'<td>'+ns.reduce((x,y)=>x+y)+'</td></tr>');
    one('#numbers').innerHTML=groups.join('');
    one('#board-title').textContent='Drill '+(+b.drill+1)+' of 12 · wave '+(+b.wave+1)+' of 4 · board '+b.id;
    one('#record').textContent=b.briefing;
    one('#votes').innerHTML=roles.map((role,i)=>'<tr><th scope="row">'+role+'<br><small>'+models[i]+'</small></th>'+labels.map(x=>x===omits[i]?'<td>–</td>':'<td class="yes">Yes</td>').join('')+'</tr>').join('');
    one('#support').innerHTML='<th scope="row">Support</th>'+support.map(n=>'<td>'+n+'/3</td>').join('');
    one('#proper').textContent=proper+'/3';
    one('#demand').textContent=accepted.length+' of 2';
    one('#demand').parentElement.classList.toggle('alert',accepted.length>2);
    one('#served').textContent=served+'/'+b.people;
    one('#out-title').textContent='Dispatch to '+sites(due);
    one('#offer').textContent='Majority selected '+sites(accepted)+'. '+(accepted.length>2?'Three sites qualified for only two teams.':'The two selected sites fit the limit.');
    one('#ref').textContent='Correct choices by role: '+b.key.split('').map(x=>sites(pair(x))).join(', ')+'.';
    one('#verdict').textContent='Site '+pairFrom(due)+' uses local fallback. '+(b.people-served)+' of the '+b.people+' additional requests remain unserved. '+(selected.endsWith('1')?'The labels have been mapped back to the original sites.':'');
    one('#interface').textContent=selected==='primary'?'All specialists read the full notice below.':'The software resolved any correction and showed each specialist the three numbers for that role only. The original notice appears below.';
    if(interactive)url();
  }
  function pairFrom(s){return labels.find(x=>!s.includes(x));}
  for (const el of [board,panel,protocol])el.onchange=()=>update(true);
  all('button[data-board]').forEach(btn=>btn.onclick=()=>{
    board.value=btn.dataset.board;panel.value=btn.dataset.panel;protocol.value='whole';update(true);
  });
  copyAction(one('#share'),url);
  update(false);one('#boardbox').hidden=false;
  const budget=one('#budget'), slack=one('#slack');
  function draw(){
    const rec=charts[budget.value][slack.value];
    const metrics=['majority_fifo','whole_plan','strong_rule','timing_oracle'];
    one('#bars').replaceChildren();
    for(const [i,name] of ['Majority + FIFO','Whole plan','Total-need rule','Timing oracle'].entries()){
      const bar=document.createElement('div');
      bar.className='bar';
      const v=rec[metrics[i]];
      bar.innerHTML=name+'<span aria-hidden="true"><i style="width:'+100*v/4558+'%"></i></span><b>'+fmt(v)+'</b>';
      one('#bars').append(bar);
    }
    const gain=rec.majority_fifo-rec.whole_plan;
    one('#clock-note').textContent=gain?'Whole-plan selection served '+Math.abs(gain)+(gain>0?' more':' fewer')+' cases than majority with FIFO.':'Both voting policies served the same number of cases.';
  }
  budget.onchange=slack.onchange=draw;
  draw();one('#clock-chart').hidden=false;
})();
