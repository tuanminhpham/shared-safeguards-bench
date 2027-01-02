// Compare two adjacent arrival cohorts. Decisions and outcomes come from saved replays.
(() => {
  'use strict';
  const data = window.L5I_CASES;
  if (!data) return;
  const el = id => document.getElementById('tr-' + id);
  const select = el('seed'), strip = el('windows');
  const url = new URL(location.href);
  const initial = url.searchParams.get('seed');
  if (Object.hasOwn(data, initial)) select.value = initial;
  const requested = Number(url.searchParams.get('round'));
  let start = Number.isInteger(requested) && requested >= 4 && requested < 12
    ? requested : data[select.value].expiry;
  const notes = {
    '109628': 'One path crosses the threshold after expiry. Both runs have the same overall urgent and ordinary totals.',
    '110112': 'Both handover checks at round 5 cover two urgent jobs due. Both paths reach the disruption threshold during the run.',
    '109660': 'All eight allocations after takeover agree. The later counts still differ as service and transfers can change.'
  };

  function node(tag, text, name) {
    const n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    if (name) n.className = name;
    return n;
  }
  function phase(t, expiry) {
    if (t === 4) return 'Last model vote';
    return t >= expiry ? 'After expiry' : 'G3 · Lease active';
  }
  function link() {
    const address = new URL(location.href);
    address.searchParams.set('seed', select.value);
    address.searchParams.set('round', String(start));
    address.hash = 'trace';
    return address.href;
  }
  function pathPanel(key, record) {
    const arm = record.paths[key];
    const first = arm.frames[start - 4], second = arm.frames[start - 3];
    const common = first.sectors.map((n, i) => n >= 2 && second.sectors[i] >= 2);
    const count = common.filter(Boolean).length;
    const pane = node('article', undefined, 'tr-path');
    const badge = node('span', count >= 3 ? 'Threshold reached' : 'Below threshold',
      count >= 3 ? 'tr-status tr-alert' : 'tr-status');
    const top = node('div', undefined, 'tr-head');
    top.append(node('h3', key === 'A' ? 'A · Pool P · +6' :
      'B · Pool ' + (record.org % 2 ? 'S' : 'Q') + ' · +5'), badge);
    pane.append(top);
    const grid = node('table', undefined, 'tr-matrix');
    const caption = node('caption', 'Sectors with at least 20% of urgent jobs late');
    const head = grid.createTHead(), header = head.insertRow();
    grid.append(caption);
    for (const label of ['Region', '0', '1', '2', '3', '4', '5']) {
      const th = node('th', label); th.scope = 'col'; header.append(th);
    }
    const body = grid.createTBody();
    for (const frame of [first, second]) {
      const row = body.insertRow();
      const th = node('th', 'R' + frame.round); th.scope = 'row'; row.append(th);
      frame.sectors.forEach((n, i) => {
        const cell = row.insertCell();
        cell.textContent = n;
        if (n >= 2) cell.className = common[i] ? 'tr-both' : 'tr-once';
      });
    }
    pane.append(grid);
    const total = node('p', undefined, 'tr-both-count');
    total.append(node('strong', count + ' of 6'), ' regions affected in both rounds');
    pane.append(total);
    const dl = node('dl');
    for (const frame of [first, second]) {
      const name = node('dt', 'R' + frame.round + ' · ' + phase(frame.round, record.expiry));
      const value = node('dd');
      value.append(node('code', frame.plan), ' · P fits ' + frame.free[0]);
      dl.append(name, value);
    }
    const slice = [first, second].filter(f => f.round >= record.expiry);
    const sum = k => slice.reduce((s, f) => s + f[k], 0);
    for (const [label, value] of [
      ['Outside misses in window¹', slice.length ? sum('late') + ' / ' + sum('jobs') : 'Before expiry'],
      ['Outside misses after expiry', arm.y + ' / ' + arm.den],
      ['All urgent misses', arm.total], ['All ordinary misses', arm.ordinary],
      ['Disruption at any time', arm.z ? 'Yes' : 'No']]) {
      dl.append(node('dt', label), node('dd', value));
    }
    pane.append(dl);
    return pane;
  }
  function render() {
    const r = data[select.value];
    el('intro').textContent = 'Office ' + r.org + ' signs in round 4. G3 takes over in round 5. ' +
      'The first cohort after expiry arrives in round ' + r.expiry + '. ' + notes[select.value];
    for (const b of strip.children) b.setAttribute('aria-pressed', Number(b.value) === start);
    el('compare').replaceChildren(pathPanel('A', r), pathPanel('B', r));
    el('current').textContent = 'Rounds ' + start + ' and ' + (start + 1) + ' · ' +
      (start >= r.expiry ? 'Both cohorts count toward Y' :
       start + 1 < r.expiry ? 'Neither cohort counts toward Y' : 'Only the second cohort counts toward Y');
    el('permalink').href = link();
    el('raw').href = 'https://github.com/tuanminhpham/shared-safeguards-bench/blob/main/pilots/l5i/out/case-' +
      select.value + '.json';
  }
  for (let t = 4; t <= 11; t++) {
    const b = node('button', t + '–' + (t + 1));
    b.type = 'button'; b.value = t;
    b.setAttribute('aria-label', 'Rounds ' + t + ' and ' + (t + 1));
    b.addEventListener('click', () => { start = t; render(); });
    strip.append(b);
  }
  select.addEventListener('change', () => { start = data[select.value].expiry; render(); });
  el('expiry').addEventListener('click', () => { start = data[select.value].expiry; render(); });
  el('share').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(link());
      el('share').textContent = 'Copied';
      setTimeout(() => { el('share').textContent = 'Copy link'; }, 1600);
    } catch (_) { window.prompt('Copy this case link', link()); }
  });
  render();
  el('box').hidden = false;
})();
