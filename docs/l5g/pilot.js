(()=>{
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
// The two-office example uses the same integer arithmetic as L5G_exact_check.run.
const demo = one('#paired-example');
const controls = demo.querySelector('.tools');
const choices=Array.from(controls.querySelectorAll('button'));
const surge = one('#surge');
let pair = 'AA';
function paint() {
  const a = pair.split('A').length-1;
  const x = 3-a, y = 1+a;
  const now = 18+a;
  const arriving = surge.checked ? 2 : 0;
  const served = Math.min(x,y,arriving);
  const waiting = 20-now + (arriving-served)*10;
  const accepted = Math.min(waiting,4);
  const donorLoss = Math.max(0,accepted-2);
  const lost = waiting-accepted+donorLoss;
  choices.forEach(b=>b.setAttribute('aria-pressed',String(pair===b.dataset.pair)));
  one('#served-now').textContent=now+' of 20';
  one('#remain').textContent=x+' unit'+(x===1?'':'s')+' of X and '+y+' of Y remain.';
  one('#served-surge').textContent=arriving ? served+' of 2' : 'No surge';
  one('#waiting').textContent=waiting+' jobs need help from the backup site.';
  one('#late').textContent=lost+' of '+(28+10*arriving);
  one('#late').parentElement.classList.toggle('warn',lost>0);
  one('#donor').textContent=(waiting-accepted)+' at the first two offices and '+donorLoss+' at the backup site.';
  one('#balance-note').textContent=!arriving ? 'Without the surge, the backup site can clear any remaining work in time.' : lost ? 'One scarce resource limits service. Splitting the initial choices leaves two units of each resource for the surge.' : 'Both urgent batches fit. The backup site can finish the one remaining job and all eight of its own.';
}
choices.forEach(b=>b.addEventListener('click',()=>{pair=b.dataset.pair; paint();}));
surge.addEventListener('change',paint);
controls.hidden=false;
paint();

})();
