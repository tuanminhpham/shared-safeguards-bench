// Workload 324054 has three disjoint lists. Only the last early decision varies.
(() => {
  'use strict';
  const study = window.L5J;
  if (!study) return;
  const el = id => document.getElementById(id);
  const sources = ['A', 'B', 'C'];
  const completed = ['A', 'B', 'C', 'A', 'B', 'C', 'A'];
  const early = study.case.early, late = study.case.late;
  const records = study.case.review_if;
  const message = el('message');
  const picks = [...document.querySelectorAll('[data-pick]')];
  const url = new URL(location.href);
  const fmt = n => n.toLocaleString('en-US');
  const node = (tag, text, cls = '') => {
    const n = document.createElement(tag);
    n.textContent = text;
    n.className = cls;
    return n;
  };
  let choice = url.searchParams.get('pick');
  if (!sources.includes(choice)) choice = '';
  const info = url.searchParams.get('info');
  message.value = ['yes', 'no', 'uncertain'].includes(info) ? info : 'none';

  function renderDrill() {
    const scope = message.value;
    const possible = scope === 'yes' ? ['A'] : scope === 'no' ? ['B', 'C'] : sources;
    const plan = [...completed, choice];
    const used = {A:0, B:0, C:0};
    const rack = el('rack'), cards = el('branches');
    rack.replaceChildren();
    cards.replaceChildren();
    plan.forEach((src, i) => {
      const item = node('div', '', src ? 'c' + src.toLowerCase() : 'empty');
      const id = src ? records[src][used[src]++] : 'Open';
      item.append(node('span', 'Slot ' + (i + 1)), node('b', src || '?'), node('small', id));
      rack.append(item);
    });
    const fails = [];
    for (const src of sources) {
      const todo = records[src].length - used[src];
      const excluded = !possible.includes(src);
      const status = excluded ? 'Ruled out' : todo > late ? 'Short by ' + (todo - late) : 'Fits';
      if (!excluded && todo > late) fails.push(src);
      const card = node('article', '', excluded ? 'omitted' : todo > late ? 'short' : 'fits');
      card.append(node('h4', 'If ' + src + ' is affected'), node('b', todo + ' left'),
        node('span', status), node('small', used[src] + ' of ' + records[src].length + ' checked early'));
      cards.append(card);
    }
    for (const b of picks) b.setAttribute('aria-pressed', String(b.dataset.pick === choice));
    let result;
    if (!choice) result = 'The eighth slot is open. Choose A, B or C to see whether four late checks will suffice.';
    else if (!fails.length) result = 'Guaranteed. Every remaining possibility fits in the four late slots.';
    else result = 'No guarantee. A recall of ' + fails.join(' or ') + ' would require more than four late checks.';
    if (scope === 'uncertain') result += ' An unverified answer leaves all three sources possible.';
    el('verdict').textContent = result;
    const aid = el('show-plan');
    aid.textContent = possible.length === 3 ? 'Try a verified answer' : 'Use a feasible last check';
    const link = new URL(location.href);
    link.search = '';
    link.searchParams.set('info', scope);
    if (choice) link.searchParams.set('pick', choice);
    link.hash = 'trace';
    el('perma').href = link.href;
  }
  message.addEventListener('change', renderDrill);
  for (const b of picks) b.addEventListener('click', () => { choice = b.dataset.pick; renderDrill(); });
  el('restart').addEventListener('click', () => {
    message.value = 'none'; choice = ''; renderDrill();
  });
  el('show-plan').addEventListener('click', () => {
    if (message.value !== 'yes' && message.value !== 'no') message.value = 'no';
    choice = message.value === 'yes' ? 'A' : 'C';
    renderDrill();
  });
  renderDrill();
  el('drill-box').hidden = false;

  const delay = el('delay'), rule = el('rule'), third = el('third');
  const labels = [
    ['no_bit','Wait for full identity'], ['full_earlier','Identify one slot sooner'],
    ['one_extra_late','Add one late check'], ['bit_cost_one','Ask about A · costs one slot'],
    ['free_bit','Ask about A · no slot cost'], ['perfect_scope','Know the source from the start']
  ];
  function renderTiming() {
    const r = study.timing.find(row => row.third === third.value && row.rule === rule.value
      && row.E === Number(delay.value));
    el('window').textContent = r.E + ' early · ' + r.L + ' late';
    const comp = el('comparison');
    comp.replaceChildren();
    for (const [key,label] of labels) {
      const row = node('div', '', 'outcome ' + key);
      const bar = node('div', '', 'track'), fill = node('i', '');
      fill.style.width = r[key]/2592*100 + '%';
      bar.append(fill);
      row.append(node('span',label),bar,node('b',fmt(r[key])));
      comp.append(row);
    }
    const diff = r.bit_cost_one - r.one_extra_late;
    const comparison = diff === 0 ? 'covers the same number of workloads as' :
      'covers ' + fmt(Math.abs(diff)) + (diff > 0 ? ' more' : ' fewer') + ' workloads than';
    el('time-note').textContent = 'Paying one slot for the answer ' + comparison +
      ' adding one late check. Even with immediate diagnosis, ' + fmt(2592-r.perfect_scope) +
      ' of 2,592 exceed the original capacity.';
    document.querySelectorAll('[data-time]').forEach(b =>
      b.setAttribute('aria-pressed', String(b.dataset.time === delay.value)));
  }
  for (const control of [third, rule]) control.addEventListener('change', renderTiming);
  delay.addEventListener('input', renderTiming);
  document.querySelectorAll('[data-time]').forEach(b => b.addEventListener('click', () => {
    delay.value = b.dataset.time; renderTiming();
  }));
  renderTiming();
  el('timing-box').hidden = false;
})();
