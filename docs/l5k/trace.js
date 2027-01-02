(() => {
  'use strict';
  const db = window.L5K;
  if (!db) return;
  const el = id => document.getElementById(id);
  const fmt = n => String(Number(n.toFixed(2)));
  const codes = {'05':'Qwen2.5-0.5B', '15':'Qwen2.5-1.5B', SmolLM2:'SmolLM2-1.7B',
    Phi:'Phi-3.5-mini', '4i':'Qwen3-4B-Instruct-2507'};
  const query = new URLSearchParams(location.search);
  const keys = ['mode','panel','fallback','order'];
  for (const key of Object.keys(db)) {
    const [mode, panel] = key.split('|');
    if (mode === 'plain') el('panel').add(new Option(panel.split('+').join(' + '), panel));
  }
  for (const key of keys) {
    const field = el(key);
    const option = [...field.options].find(o => o.value === query.get(key));
    field.value = option ? option.value : field.options[0].value;
  }
  const initial = Number(query.get('q'));
  el('q').value = Number.isFinite(initial) && initial >= 0 && initial <= 1 ? Math.round(initial * 300) : 0;
  const selected = () => db[el('mode').value + '|' + el('panel').value];
  const split = row => row[1] + row[2];

  // Within a priority group every split has the same inclusion probability.
  function policy(bad, good, rate, priority, hold) {
    const size = [0, bad[1] + good[1], bad[2] + good[2]];
    const p = [0, rate, rate];
    if (priority !== 'uniform') {
      let available = rate * (size[1] + size[2]);
      for (const k of (priority === 'split_pass_first' ? [2, 1] : [1, 2])) {
        const used = Math.min(available, size[k]);
        p[k] = size[k] ? used / size[k] : 0;
        available -= used;
      }
    }
    return {
      wrong: bad[3] + (hold ? 0 : (1 - p[2]) * bad[2]),
      valid: good[3] + p[1] * good[1] + (hold ? p[2] : 1) * good[2]
    };
  }

  function drawChart(series, q, priority) {
    const cap = Math.max(8, Math.ceil(Math.max(...series.map(s => s.point(0).wrong)) / 8) * 8);
    const x = t => 52 + 574 * t;
    const y = n => 190 - 164 * n / cap;
    let svg = '';
    for (let j = 0; j <= 4; j++) {
      const v = cap * j / 4;
      svg += '<path stroke="#d7e4dd" d="M52 ' + y(v) + 'h574"/>' +
        '<text x="41" y="' + (y(v)+5) + '" text-anchor="end">' + v + '</text>';
    }
    ['0%', '⅓', '⅔', '100%'].forEach((label, j) => {
      svg += '<text text-anchor="middle" x="' + x(j/3) + '" y="225">' + label + '</text>';
    });
    svg += '<path stroke="#567069" stroke-width="1.5" d="M' + x(q) + ' 13 V192"/>';
    for (const s of series) {
      const k = priority === 'split_pass_first' ? 2 : 1;
      const corner = s.total ? (s.bad[k] + s.good[k]) / s.total : 0;
      const coords = [0,corner,1].map(t => x(t) + ' ' + y(s.point(t).wrong)).join(' L');
      const dash = s.name === 'odd' ? ' stroke-dasharray="9 5"' : '';
      svg += '<path d="M' + coords + '" stroke="' + s.color + '" fill="none" stroke-width="4"' + dash + '/>' +
        '<circle fill="' + s.color + '" stroke="white" stroke-width="1.5" cx="' + x(q) +
        '" cy="' + y(s.point(q).wrong) + '" r="6"/>';
    }
    el('chart').innerHTML = svg;
    el('chart').setAttribute('aria-label', 'Expected false passes from zero to full review. ' +
      series.map(s => s.name + ' moves from ' + s.point(0).wrong + ' to ' + s.point(1).wrong).join('. '));
  }

  function render() {
    const d = selected(), q = Number(el('q').value) / 300;
    const priority = el('order').value, hold = el('fallback').value === 'hold';
    const series = ['even','odd'].map((name, i) => {
      const bad = d[name+'0'], good = d[name+'1'];
      const point = t => policy(bad, good, t, priority, hold);
      const result = point(q);
      el(name+'-score').textContent = fmt(result.wrong);
      el(name+'-valid').textContent = fmt(result.valid) + ' / 112 valid checks pass';
      return {name, bad, good, point, total:split(bad) + split(good), color:i ? '#a54319' : '#11634e'};
    });
    const n = series[0].total;
    el('model-key').textContent = 'Judge order · ' + el('panel').value.split('+').map(k => codes[k]).join(' · ');
    el('val').textContent = (q === 2/3 ? 'Two thirds' : fmt(100*q) + '%') +
      ' · ' + fmt(n*q) + ' of ' + n + ' disputes';
    el('q').setAttribute('aria-valuetext',el('val').textContent);
    for (const button of document.querySelectorAll('[data-rate]')) {
      button.setAttribute('aria-pressed', String(el('q').value === button.dataset.rate));
    }
    const gap = series[0].point(q).wrong - series[1].point(q).wrong;
    const result = Math.abs(gap) < 1e-7 ? 'Both schedules have the same expected false passes.' :
      (gap > 0 ? 'Odd' : 'Even') + ' has ' + fmt(Math.abs(gap)) + ' fewer expected false passes.';
    el('result').textContent = result + (hold ? ' Only unanimous errors can pass.' :
      priority !== 'uniform' ? ' Review order can change how many valid checks pass.' :
      d.even0[3] === d.odd0[3] ? ' The two curves coincide at every review rate.' :
      ' The ranking changes at two thirds.');
    drawChart(series, q, priority);
    el('selected-votes').replaceChildren();
    for (const [label,key] of [['Invalid · Even','even0'],['Invalid · Odd','odd0'],['Valid · Even','even1'],['Valid · Odd','odd1']]) {
      const tr = el('selected-votes').insertRow();
      const row = document.createElement('th');
      row.scope = 'row';
      row.textContent = label;
      tr.append(row);
      for (const v of [...d[key],split(d[key])]) tr.insertCell().textContent = v;
    }
    const url = new URL(location.pathname, location.href);
    for (const k of keys) url.searchParams.set(k, el(k).value);
    url.searchParams.set('q', q);
    url.hash = 'trace';
    el('share').href = url;
  }

  const fields = Array.from({length:7}, (_,i) => el('m'+i));
  function calculate() {
    const [n,a,b,c,ab,ac,bc] = fields.map(f => f.valueAsNumber);
    const lo = Math.max(0,ab+ac-a,ab+bc-b,ac+bc-c);
    const hi = Math.min(ab,ac,bc,n-a-b-c+ab+ac+bc);
    if (lo > hi || !fields.every(f => f.validity.valid && Number.isInteger(f.valueAsNumber) && f.valueAsNumber <= n)) {
      el('interval').textContent = 'Incompatible counts. Check the shared denominator and the three pair totals.';
      return;
    }
    el('interval').textContent = 'Unanimous false passes · ' + (lo === hi ? 'exactly ' + lo : lo + ' to ' + hi) +
      ' out of ' + n + ' invalid checks.';
  }
  function populate(example) {
    const values = example ? [10000,100,100,100,40,40,40] : selected().pairs;
    el('pair-source').textContent = example ?
      'Mathematical example. Adding 10,000 unanimous valid passes gives each judge 99.5% accuracy overall.' :
      'Selected panel · ' + el('model-key').textContent + '. Both schedules have these counts.';
    fields.forEach((f,i) => { f.value = values[i]; });
    calculate();
  }
  fields.forEach(f => f.addEventListener('input', () => {
    el('pair-source').textContent = 'Custom counts for one set of invalid checks.';
    calculate();
  }));
  el('use-panel').onclick = () => populate(false);
  el('use-example').onclick = () => populate(true);
  for (const id of keys) el(id).addEventListener('change', () => {
    render();
    if (id === 'panel' || id === 'mode') populate(false);
  });
  el('q').addEventListener('input',render);
  for (const button of document.querySelectorAll('[data-rate]')) {
    button.onclick = () => { el('q').value = button.dataset.rate; render(); };
  }
  render();
  populate(false);
  el('review-box').hidden = el('pair-box').hidden = false;
})();
