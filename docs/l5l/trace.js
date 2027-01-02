(() => {
"use strict";
const data = window.L5L;
const root = document.getElementById('study-interactive');
if(!root || !data) return;
const id = k => document.getElementById('x-'+k);
const put = (k,s) => id(k).textContent=s;
const pct = v => v.toFixed(2)+'%';
const eps=1e-9;
// Split order follows the archived arrays. Each group stores counts with 0, 1 or 2 correct votes.
const names=['LLMBar Natural','LLMBar Adversarial','MTBench','InstruSum'];
for(const m of new Set(data.map(d=>d[0])))id('model').add(new Option(m,m));
for(const p of new Set(data.map(d=>d[1])))id('protocol').add(new Option(p,p));
for(let g=60;g<=95;g+=5)id('gate').add(new Option(g+'%',g));
function score([m,p,blocks],budget,high){
  // Pool split counts. R is the expected correct total under stratified random omission.
  let N=0,K=0,C=0,T=0,A=0,B=0,R=0,parts=[];
  for(const block of blocks){
    let n=0,c=0;
    for(const [a,b,d] of block){n+=a+b+d;c+=b/2+d}
    const k=Math.floor(n*budget/100);
    let remaining=k,removed=0,worst=0,best=0;
    for(const i of (high?[3,2,1,0]:[0,1,2,3])){
      const [zero,half,one]=block[i],size=zero+half+one,take=Math.min(size,remaining);
      if(!take)continue;
      // Average over cutoff ties and separately keep both attainable extremes.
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
  put('overall','At a '+t+'% threshold, '+before+' of 396 settings qualify on the full evaluation. Using the mean retained score, '+after+' qualify.');
  const changes=[...up,...down];
  put('headline','Inspect guaranteed crossings ('+changes.length+')');
  id('examples').replaceChildren();
  if(!changes.length)id('examples').textContent='None at this threshold.';
  for(const r of changes){
    let btn=document.createElement('button');
    btn.type='button';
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
  id('delta').parentElement.parentElement.classList.toggle('x-negative',mean < random-eps);
  put('range',hi-lo<eps ? 'All tie choices give the same score.' : 'The green band shows how ties affect the retained score. It ranges from '+pct(lo)+' to '+pct(hi)+'.');
  const status=pass(lo)?'passes for every tie choice':pass(hi)?'depends on how ties are broken':'fails for every tie choice';
  put('decision','At '+t+'%, the full score '+(pass(full)?'passes':'fails')+'. The retained score '+status+'.');
  put('cover',K+' pairs await review. The reported score uses '+(N-K).toLocaleString('en-US')+' of 1,030 pairs ('+pct(100*(N-K)/N)+' coverage). All recorded choices stay fixed.');
  id('splits').replaceChildren();
  [...x.parts,[K,N-K,full,mean]].forEach(([k,n,orig,ret],i)=>{
    const row=id('splits').insertRow();
    const first=document.createElement('th');
    first.scope='row';
    first.textContent=names[i]||'Pooled';
    row.append(first);
    if(i===x.parts.length)row.className='wash';
    for(const s of [k,n,pct(orig),pct(ret)])row.insertCell().textContent=s;
  });
}
for(const s of root.querySelectorAll('select')) s.addEventListener('change',render);
id('reset').onclick=()=>preset(false);
id('cross').onclick=()=>preset(true);
preset(false);
root.hidden=false;
})();
