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
// All chart points represent the same 256 test requests.
(() => {
  const chart = one('#loadplot');
  const choices = JSON.parse(chart.dataset.points);
  const box = one('#loads');
  const comp = one('#comparison');
  for (const row of choices) {
    const [n,r,v,rd,vd] = row;
    const b = document.createElement('button');
    b.type='button';
    b.textContent=n===1?'Solo':n+' at once';
    b.setAttribute('aria-pressed',String(n===16));
    b.addEventListener('click',()=>{
      all('#loads button').forEach(el=>el.setAttribute('aria-pressed',String(el===b)));
      one('#comparison-label').textContent=n===1?'One request at a time':n+' simultaneous requests';
      const counts=comp.querySelectorAll('.numbers strong');
      counts[0].firstChild.nodeValue=r;
      counts[1].firstChild.nodeValue=v;
      comp.querySelector('h3').textContent=(r>v?'Rapid':'Verified')+' led by '+(100*Math.abs(r-v)/95).toFixed(2)+' percentage points.';
      comp.querySelector('p').textContent='Average added delay across conflicts was '+rd.toFixed(2)+' s with Rapid and '+vd.toFixed(2)+' s with Verified.';
      one('#selected').setAttribute('x',String(27+116*choices.indexOf(row)));
    });
    box.append(b);
  }
  box.hidden=false;
  // A view of actual paired records only. No interpolated timing or live model.
  const sel=one('#ticket'), load=one('#case-load');
  const num=(n,places=2)=>n.toFixed(places);
  function make(tag,txt,cls){
    const e=document.createElement(tag);
    e.textContent=txt;
    if(cls)e.className=cls;
    return e;
  }
  fetch('traces.json').then(r=>{
    if(!r.ok)throw Error('trace data unavailable');
    return r.json();
  }).then(data=>{
    const url=new URL(window.location.href);
    const first=url.searchParams.get('ticket');
    const size=url.searchParams.get('load');
    for(const id of Object.keys(data))sel.add(new Option('ID '+id,id));
    sel.value=Object.keys(data).includes(first)?first:'85';
    load.value=['1','2','4','8','16'].includes(size)?size:'16';
    function draw(change){
      const r=data[sel.value],l=Number(load.value);
      const match=r.leg===r.lane;
      const facts=one('#facts'), chart=one('.timeline'), table=one('#case-body');
      facts.replaceChildren(make('b',r.site+' · '+(match?'Route conflict':'Unaffected')+' · Request '+(r.pos%l+1)+' of '+l),
        make('span','Local cost W/E '+r.west+' / '+r.east+' s · Chosen '+r.lane+' · First report '+(r.lost?'unknown':r.leg)+' · Confirmed '+r.leg+' · Gap '+r.gap+' m · '+r.queue+' intervening cars'));
      const pair=r.pairs[load.value];
      const span=Math.ceil(Math.max(r.limit*1.12,...Object.values(pair).map(a=>a[2])));
      chart.replaceChildren();
      table.replaceChildren();
      for(const [k,arr] of Object.entries(pair)){
        const [act,decision,hold,delay]=arr;
        const status=match?(delay<=2?'On time':act?'Late':'Missed'):act?'False diversion':'No conflict';
        const row=document.createElement('tr');
        [k,act?'Divert':'Wait',num(decision,3)+' s',num(hold,3)+' s',num(delay,1)+' s',status].forEach((txt,i)=>row.append(make(i===0?'th':'td',txt)));
        table.append(row);
        chart.append(make('b',k+' · '+num(hold,3)+' s hold'));
        const rail=make('div','','timebar');
        rail.style.setProperty('--due',(100*r.limit/span)+'%');
        const fill=make('i','',k.toLowerCase());
        fill.style.width=(100*hold/span)+'%';
        rail.append(fill);
        chart.append(rail);
      }
      chart.append(make('small','0–'+span+' s · Dashed line at '+num(r.limit)+' s, the first hold that would exceed the delay limit on this approach.'));
      one('#case-note').textContent=match?'The ambulance uses the chosen lane. A hold at or beyond the dashed line adds more than two seconds.':'The ambulance uses a different lane. Its added delay is zero, regardless of the shuttle hold.';
      if(change){
        url.searchParams.set('ticket',sel.value);
        url.searchParams.set('load',load.value);
        url.hash='trace';
        history.replaceState(null,'',url.href);
      }
    }
    for(const s of [sel,load])s.addEventListener('change',()=>draw(true));
    all('[data-example]').forEach(b=>b.addEventListener('click',()=>{sel.value=b.dataset.example;load.value='16';draw(true);}));
    copyAction(one('#share'),()=>{
      url.searchParams.set('ticket',sel.value);url.searchParams.set('load',load.value);url.hash='trace';return url.href;
    });
    draw(false);
    one('#case-view').hidden=false;
  }).catch(()=>{one('#case-fallback').hidden=false;});
})();
