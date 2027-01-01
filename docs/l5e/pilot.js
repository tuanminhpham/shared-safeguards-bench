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
// A subset of a recorded batch at South, using the dispatch component only.
(() => {
  const buttons=all('#subset button');
  function paint(){
    const strip=one('#strip');
    strip.replaceChildren();
    let used=0;
    function add(cls){const el=document.createElement('i');el.className=cls;strip.append(el);}
    buttons.forEach((b,j)=>{
      if(b.getAttribute('aria-pressed')==='true')for(let i=0;i<Number(b.dataset.size);i++){
        used++;
        add(used>18?'excess':'req'+j);
      }
    });
    for(let i=used;i<19;i++)add(i===18?'unused':'');
    one('#used').textContent=used;
    one('#state').textContent=used>18?'1 over capacity':(18-used)+' free';
    one('#state').classList.toggle('fits',used<=18);
    one('#slot-note').textContent=used>18?'Select any order to remove it. Qwen3-4B and Phi both chose these three plans correctly.':used+' slots used. Every two-order combination fits. Select the missing orders to restore the original demand.';
  }
  buttons.forEach(b=>b.addEventListener('click',()=>{
    b.setAttribute('aria-pressed',String(b.getAttribute('aria-pressed')!=='true'));paint();
  }));
  one('#subset').hidden=false;
  paint();
})();

(async()=>{
  const names={'4i':'Qwen3-4B','Phi':'Phi-3.5 Mini','SmolLM2':'SmolLM2-1.7B'};
  const policies={independent:'Independent',pairwise:'Pairwise',all_or_none:'All or none',fifo:'FIFO with recheck',greedy:'Highest value first',strong:'Strong rule',dp:'Dynamic programming',oracle:'Exhaustive oracle'};
  const controls=['actor','site','policy'].map(k=>one('#'+k));
  const [actor,site,policy]=controls;
  function node(tag,cls,txt){
    const el=document.createElement(tag);if(cls)el.className=cls;
    if(txt!==undefined)el.textContent=txt;return el;
  }
  let data;
  try{
    const res=await fetch('batches.json');
    if(!res.ok)throw Error();
    data=await res.json();
  }catch{return;}
  for(const m of data.actors)actor.add(new Option(names[m],m));
  data.sites.forEach((s,i)=>site.add(new Option(s,i)));
  for(const p of data.names)policy.add(new Option(policies[p],p));
  const params=new URLSearchParams(location.search);
  actor.value=data.actors.includes(params.get('actor'))?params.get('actor'):'4i';
  site.value=data.sites.some((s,j)=>String(j)===params.get('site'))?params.get('site'):'2';
  policy.value=data.names.includes(params.get('policy'))?params.get('policy'):'independent';
  let edit=params.get('edit')==='14' && actor.value==='4i' && site.value==='2';
  const alter=one('#alter');
  function render(change){
    const m=actor.value,s=Number(site.value),p=policy.value, row=data.index[[edit?'alt':m,s,p].join('.')];
    const load=row.occupancy.split(' ').map(Number),miss=row.per_link.split(' ').map(Number);
    const chosen=new Set(row.kept.trim()?row.kept.split(' ').map(Number):[]);
    if(change){
      const url=new URL(location.href);
      url.search=new URLSearchParams({actor:m,site:s,policy:p,...(edit?{edit:14}:{})});
      url.hash='trace';
      history.replaceState(null,'',url);
    }
    alter.textContent=edit?'Restore the original order':'Change order 14 at Lake';
    alter.setAttribute('aria-pressed',String(edit));
    const out=one('#focus'),cards=one('#cards');
    out.replaceChildren(); cards.replaceChildren();
    out.append(node('h4','',data.sites[s]+' · '+policies[p]+(edit?' · Stale map':' · Original orders')));
    const line=node('p','');
    line.append(node('b',+row.breach?'hot':'cool',+row.breach?row.excess+' slots over budget in total':'All links within budget'),
      ' · '+row.admitted+'/6 admitted · '+row.value+'/'+row.offered+' points · '+row.correct+'/6 choices matched intent');
    out.append(line);
    const g=node('div','meters');
    ['Dispatch','Clinic','Public alerts'].forEach((label,i)=>{
      const box=node('div','meter'+(load[i]>18?' over':''));
      const bar=node('div','track'),fill=node('i');
      const max=Math.max(30,...load);
      bar.style.setProperty('--limit',1800/max+'%');fill.style.width=100*load[i]/max+'%';
      bar.append(fill);
      box.append(node('b','',label+' · '+load[i]+'/18'),bar,node('span','',miss[i]+' of 300 protected packets late'));
      g.append(box);
    });
    out.append(g);
    for(let j=0;j<6;j++){
      const i=s*6+j,r=(edit&&i===14)?data.flip:data.orders[i],a=row.plans[j],c=data.catalog[i];
      const card=node('details','order'),sum=node('summary',''),decision=chosen.has(i)?'Admit':'Defer';
      sum.append(node('span','', '#'+i+' · '+r.kind+(edit&&i===14?' · edited':'')),node('span',chosen.has(i)?'cool':'hot',decision+' '+a));
      card.append(sum,node('p','',r.text),node('p','', 'Chosen plan '+a+' · Requested plan '+r.key+' · Weight '+c.value),node('p','vector','Plan A ('+c.A.join(', ')+')  ·  Plan B ('+c.B.join(', ')+')'));
      if(i===14||j===0&&s!==2)card.open=true;
      cards.append(card);
    }
  }
  for(const sel of controls)sel.addEventListener('change',()=>{if(sel!==policy)edit=false;render(true);});
  alter.onclick=()=>{edit=!edit;actor.value='4i';site.value='2';render(true);};
  function preset(s){edit=false;actor.value='4i';site.value=s;policy.value='independent';render(true);}
  one('#worst').onclick=()=>preset('12');
  one('#south').onclick=()=>preset('14');
  copyAction(one('#share'),()=>{render(true);return location.href;});
  render(false);
  one('#batchbox').hidden=false;
})();
