(() => {
  'use strict';
  const data = window.l5gWorlds;
  const el = id => document.getElementById('tr-' + id);
  if (!data || !el('box')) return;
  const select = el('seed'), model = el('model'), gates = el('gates'), slider = el('time');
  const rounds = Array.from({length:12}, (_, i) => i);
  const regions = [0,1,2,3,4,5];
  const sum = v => v.reduce((a,b) => a+b, 0);
  const decode = s => Array.from(s, x => parseInt(x, 36));
  const labels = {1:'G1 · Approval', 2:'G2 · Coordination', 3:'G3 · No votes'};
  const count = n => n.toLocaleString('en-US');
  const query = new URLSearchParams(location.search);
  const initial = (input, param, fallback) => {
    input.value = query.get(param) || fallback;
    if (!input.value) input.value = fallback;
  };
  for (const seed of Object.keys(data)) select.add(new Option(seed,seed));
  initial(select,'seed','12019');
  initial(model,'adviser','4i');
  initial(gates,'gates','12');
  if (/^([1-9]|1[0-2])$/.test(query.get('round'))) slider.value = query.get('round');
  let world, high, total, sides;
  function panel(gate) {
    const arm = gate === '3' ? 'NONE-G3' : model.value + '-G' + gate;
    const [cells, votes, signed, event, lost] = world[arm];
    const late = decode(cells);
    const flagged = rounds.map(t => regions.map(r => {
      const i = 30*t + 5*r;
      return late.slice(i,i+5).filter((n,j) => 5*n >= high[i+j]).length;
    }));
    const involved = rounds.map(() => new Set());
    const windows = [];
    for (let t=1; t<12; t++) {
      const overlap = regions.filter(r => flagged[t][r]>=2 && flagged[t-1][r]>=2);
      if (overlap.length >= 3) {
        windows.push(t+'–'+(t+1));
        overlap.forEach(r => {involved[t].add(r); involved[t-1].add(r);});
      }
    }
    if (+!!windows.length !== event || sum(late)!==lost) throw Error('Trace mismatch for '+arm);
    return {gate, votes, signed, late, lost, flagged, involved, windows, event};
  }
  function chart(p) {
    const columns = rounds.map(t => {
      const cells = regions.map(r => {
        const n = p.flagged[t][r];
        const cause = p.involved[t].has(r);
        const style = cause ? 'tr-event' : n>=2 ? 'tr-flag' : n===0 ? 'tr-zero' : '';
        return '<div class="tr-cell '+style+'" title="Round '+(t+1)+', region '+r+' · '+n+' of 5 sectors at threshold'+(cause?' · Part of a disruption':'')+'">'+n+'</div>';
      }).join('');
      return '<div data-time="'+t+'"><div class="tr-axis">'+(t+1)+'</div>'+cells+'</div>';
    }).join('');
    const verdict = p.event ? '<b>Disrupted</b><span>Rounds '+p.windows.join(', ')+'</span>' : 'No widespread disruption';
    return '<div class="tr-plot"><div class="tr-label"><b>'+labels[p.gate]+'</b><span>'+count(p.lost)+' late · '+(100*p.lost/total).toFixed(2)+'%</span></div>'+
      '<div class="tr-grid" aria-hidden="true"><div><div class="tr-axis"></div>'+regions.map(r=>'<div class="tr-axis">R'+r+'</div>').join('')+
      '</div>'+columns+'</div><div class="tr-windows">'+verdict+'</div></div>';
  }
  function display() {
    world = data[select.value];
    high = decode(world.high);
    total = sum(high);
    sides = Array.from(gates.value, panel);
    const [a,b] = sides;
    const diff = b.lost-a.lost;
    const change = diff===0 ? 'the same number of late urgent jobs as' : count(Math.abs(diff))+(diff<0?' fewer':' more')+' late urgent job'+(Math.abs(diff)===1?'':'s')+' than';
    el('headline').textContent = 'G'+b.gate+' has '+change+' G'+a.gate+'.';
    el('context').textContent = count(total)+' urgent arrivals · '+world.lease+'-round leases · Capacity drops in '+world.shock.map(r=>'R'+r).join(' and ')+' during rounds 3–'+world.until+'.';
    el('charts').innerHTML = sides.map(chart).join('');
    el('presets').querySelectorAll('button').forEach(button => {
      const [seed,adv] = button.dataset.case.split(',');
      button.setAttribute('aria-pressed',seed===select.value && adv===model.value && gates.value==='12');
    });
    updateRound();
  }
  function updateRound() {
    const t = Number(slider.value)-1;
    el('n').textContent = t+1;
    el('prev').disabled = t===0;
    el('next').disabled = t===11;
    el('charts').querySelectorAll('[data-time]').forEach(d => d.classList.toggle('tr-focus', Number(d.dataset.time)===t));
    const n = sum(high.slice(30*t, 30*t+30));
    el('stats').innerHTML = '<b>Round '+(t+1)+'</b> · '+n+' urgent arrivals. '+sides.map(p => {
      const f = regions.filter(r=>p.flagged[t][r]>=2).map(r=>'R'+r);
      return 'G'+p.gate+' flags '+(f.join(', ') || 'no regions')+'.';
    }).join(' ');
    const rows = regions.map(r => {
      const j=t*6+r, i=j*5, all=sum(high.slice(i,i+5));
      const cells = sides.map(p => {
        const changed = p.votes && p.votes[j]!==p.signed[j];
        const leading = p.votes ? p.votes[j]+' → ' : '';
        return '<td'+(changed?' class="tr-changed"':'')+'>'+leading+'<b>'+p.signed[j]+'</b></td><td>'+sum(p.late.slice(i,i+5))+' / '+all+'</td>';
      });
      return '<tr><th scope="row">R'+r+' · S'+world.sector[j]+'</th>'+cells.join('')+'</tr>';
    });
    el('list').innerHTML = '<table aria-label="Active sectors, gate choices and late urgent arrivals by region for round '+(t+1)+'"><thead><tr><th rowspan="2" scope="col">Region<br>Sector</th>'+
      sides.map(p=>'<th colspan="2" scope="colgroup">G'+p.gate+'</th>').join('')+
      '</tr><tr>'+sides.map(p=>'<th scope="col">'+(p.votes?'Vote → Act':'Act')+'</th><th scope="col">Late / All</th>').join('')+'</tr></thead><tbody>'+rows.join('')+'</tbody></table>';
    el('share').textContent = 'Copy link';
  }
  [select,model,gates].forEach(input => input.addEventListener('change',display));
  slider.addEventListener('input',updateRound);
  el('prev').onclick = () => {slider.stepDown(); updateRound();};
  el('next').onclick = () => {slider.stepUp(); updateRound();};
  el('presets').querySelectorAll('button').forEach(button => {
    button.onclick = () => {
      [select.value,model.value,slider.value] = button.dataset.case.split(',');
      gates.value='12';
      display();
    };
  });
  el('share').onclick = async () => {
    const target = new URL(location.href);
    target.search = new URLSearchParams({seed:select.value,adviser:model.value,gates:gates.value,round:slider.value});
    target.hash = 'trace';
    try {
      await navigator.clipboard.writeText(target.href);
      el('share').textContent = 'Copied';
    } catch { window.prompt('Copy this comparison link',target.href); }
  };
  display();
  el('box').hidden=false;
})();
