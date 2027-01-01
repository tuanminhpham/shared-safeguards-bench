(() => {
  'use strict';
  const data = window.L5H_TRACE;
  const el = name => document.getElementById('tr-' + name);
  if (!data || !el('box')) return;
  const params = new URLSearchParams(location.search);
  if (['90359', '92183'].includes(params.get('seed'))) el('seed').value = params.get('seed');
  const presets = {
    90359: [[0,'None'], [4,'Only 2'], [32,'Only 5'], [36,'2 + 5'], [44,'2 + 3 + 5'], [63,'All six']],
    92183: [[0,'None'], [14,'1 + 2 + 3'], [46,'1 + 2 + 3 + 5'], [47,'0 + 1 + 2 + 3 + 5'], [63,'All six']]
  };
  const offices = Array.from({length: 6}, (_, i) => i);
  let scene, mask, previous, timer;
  const selected = (m, i) => Boolean(m & (1 << i));
  const button = (parent, label, action) => {
    const node = document.createElement('button');
    node.type = 'button';
    node.textContent = label;
    node.addEventListener('click', action);
    parent.append(node);
    return node;
  };
  function describe(actions, base) {
    const changes = offices.filter(i => actions[i] !== base[i]);
    if (!changes.length) return 'Keep every requested route.';
    return 'Change ' + changes.map(i => 'office ' + i + ' to ' + actions[i]).join(' and ') + '.';
  }
  function render(code, undo) {
    mask = code;
    const trial = scene.cases[mask], bigger = scene.cases[trial.extend];
    const mixed = offices.map(i => (selected(mask, i) ? scene.fallback : scene.normal)[i]);
    const counts = n => n + ' / ' + scene.due;
    const rejected = trial.done === null;
    const added = offices.filter(i => selected(trial.extend ^ mask, i));
    for (const node of el('presets').children) {
      node.setAttribute('aria-pressed', Number(node.dataset.mask) === mask);
    }
    for (const [i, node] of [...el('offices').children].entries()) {
      const active = selected(mask, i);
      const state = active ? 'G3' : 'G1';
      node.setAttribute('aria-pressed', active);
      node.setAttribute('aria-label', 'Office ' + i + ', ' + state + ', route ' + mixed[i] + '. Switch to ' +
          (active ? 'G1 route ' + scene.normal[i] : 'G3 route ' + scene.fallback[i]));
      node.querySelector('strong').textContent = mixed[i];
      node.querySelector('small').textContent = state;
    }
    el('summary').classList.toggle('tr-over', rejected);
    el('load').textContent = trial.p + ' / ' + scene.cap;
    el('bar').replaceChildren();
    for (let j = 0; j < Math.max(trial.p, scene.cap); j++) {
      const unit = document.createElement('i');
      unit.className = j >= scene.cap ? 'tr-overflow' : j < trial.p ? 'tr-used' : '';
      el('bar').append(unit);
    }
    el('status').textContent = rejected ? 'Request rejected' : counts(trial.done) + ' on time';
    el('reason').textContent = rejected ?
      'Demand exceeds capacity by ' + (trial.p - scene.cap) + ' units. The gate blocks the batch.' :
      'The batch fits all limits. No extra offices need to switch.';
    for (const key of ['fixed', 'flexible']) {
      el(key).textContent = counts(trial[key][0]);
      el(key + '-note').textContent = describe(trial[key][1], mixed);
    }
    el('group').textContent = counts(bigger.done);
    el('group-note').textContent = added.length ? 'Include office ' + added.join(' and ') +
      ' to move its request from A to B.' : 'Keep the current group.';
    el('context').textContent = 'Mask ' + mask + ' · ' + offices.filter(i => selected(mask, i)).length +
      ' of 6 offices on G3 · Service floor ' + Math.min(scene.cases[0].done, scene.cases[63].done) + ' jobs';
    previous = undo;
    el('extend').hidden = !added.length && undo === undefined;
    el('extend').textContent = added.length ? 'Include office ' + added.join(' and ') : 'Undo extension';
    el('share').textContent = 'Copy link';
  }
  function load(initialMask) {
    const seed = el('seed').value;
    scene = data[seed];
    el('intro').textContent = seed === '90359' ?
      'Offices 2 and 5 both move from B to A under G3. Office 3 moves in the opposite direction.' :
      'All 41 groups of one, two or three offices meet the 64-job floor. Switching offices 1, 2, 3 and 5 together overloads P.';
    el('presets').replaceChildren();
    for (const [code, label] of presets[seed]) {
      button(el('presets'), label, () => render(code)).dataset.mask = code;
    }
    render(initialMask ?? (seed === '90359' ? 36 : 46));
  }
  for (const i of offices) {
    const node = button(el('offices'), 'Office ' + i, () => render(mask ^ (1 << i)));
    node.dataset.office = i;
    node.append(document.createElement('strong'), document.createElement('small'));
  }
  el('seed').addEventListener('change', () => load());
  el('extend').addEventListener('click', () => {
    if (previous === undefined) render(scene.cases[mask].extend, mask);
    else render(previous);
  });
  el('share').addEventListener('click', async () => {
    const url = new URL(location.href);
    url.search = new URLSearchParams({seed: el('seed').value, mask});
    url.hash = 'trace';
    try {
      await navigator.clipboard.writeText(url.href);
      el('share').textContent = 'Link copied';
      clearTimeout(timer);
      timer = setTimeout(() => { el('share').textContent = 'Copy link'; }, 1800);
    } catch {
      window.prompt('Copy this link', url.href);
    }
  });
  const start = params.get('mask');
  load(/^([0-9]|[1-5][0-9]|6[0-3])$/.test(start) ? Number(start) : undefined);
  el('box').hidden = false;
})();
