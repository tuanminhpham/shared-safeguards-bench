// Each pair contains the required wave and six separate drill receipts per schedule.
(() => {
  'use strict';
  const records = window.l5oRecords;
  if (!records) return;
  const el = key => document.getElementById('o-' + key);
  const type = el('type'), choice = el('id'), pair = el('pair');
  const query = new URLSearchParams(location.search);
  const state = ([w, old, updated]) => ['neither', 'lost', 'saved', 'both'][2 * old[w][1] + updated[w][1]];
  const ms = time => (time / 1e6).toFixed(3) + ' ms';
  const count = waves => waves.reduce((sum, r) => sum + r[1], 0);
  function block(label, waves, required, wave, scale, side) {
    const cells = waves.map(([ahead, used], i) => {
      const name = 'Wave ' + (i + 1) + (required === i ? ', required, ' : ', ') +
        ahead + ' A reviews ahead of B, B ' + (used ? 'used' : 'stopped');
      return '<button type="button" aria-label="' + name + '" data-side="' + side + '" data-wave="' + i +
        '" aria-pressed="' + (i === wave) + '" class="' + (used ? 'o-used' : '') + '">W' + (i + 1) +
        (i === required ? '*' : '') + '<span>' + ahead + '</span>' + (used ? 'Used' : 'Held') + '</button>';
    }).join('');
    const [, used, start, end, overlap] = waves[wave];
    const time = '<div class="o-clock' + (used ? ' o-late' : '') + '" aria-hidden="true">' +
      '<span style="width:' + 100 * end / scale + '%"></span><i style="left:' + 100 * start / scale + '%"></i></div>';
    return '<article><div class="o-head"><h3>' + label + '</h3><span>B used in <b>' + count(waves) +
      ' of 6</b> drills</span></div><div class="o-waves" role="group" aria-label="' + label + ' waves">' + cells +
      '</div><div class="o-detail"><b>Wave ' + (wave + 1) + (wave === required ? ' · Required' : '') +
      '</b><strong class="' + (used ? 'o-bad' : '') + '">' + (used ? 'B used' : 'B stopped') + '</strong></div>' +
      time + '<div class="o-times"><span>Read <b>' + ms(start) + '</b></span><span>Removal <b>' + ms(end) +
      '</b></span></div>' + (overlap ? '<p class="hint">Read and removal overlapped.</p>' : '') + '</article>';
  }
  function draw(selected) {
    const index = choice.selectedIndex, total = choice.options.length;
    el('prev').disabled = index <= 0;
    el('next').disabled = index + 1 >= total;
    el('step').textContent = (index + 1) + ' of ' + total.toLocaleString('en-US');
    const id = Number(choice.value), [required, old, updated] = records[id];
    const wave = Number.isInteger(selected) && selected >= 0 && selected < 6 ? selected : required;
    const scale = Math.max(11000000, ...old[wave].slice(2, 4), ...updated[wave].slice(2, 4));
    el('note').textContent = 'Episode ' + id + ' · Stop required in wave ' + (required + 1) +
      ' · Inspecting wave ' + (wave + 1) + ' of 6';
    pair.innerHTML = block('Original', old, required, wave, scale, 0) +
      block('New signal', updated, required, wave, scale, 1);
    el('link').href = '?outcome=' + type.value + '&episode=' + id + '&wave=' + (wave + 1) + '#trace';
  }
  function refresh(preferred, wave) {
    const options = [];
    records.forEach((r, id) => {
      if (type.value === 'all' || state(r) === type.value) options.push(new Option(id, id));
    });
    choice.replaceChildren(...options);
    if (options.some(option => option.value === String(preferred))) choice.value = String(preferred);
    draw(wave);
  }
  pair.onclick = e => {
    const button = e.target.closest('button[data-wave]');
    if (!button) return;
    const {wave, side} = button.dataset;
    draw(Number(wave));
    pair.querySelector('[data-side="' + side + '"][data-wave="' + wave + '"]').focus({preventScroll:true});
  };
  type.onchange = () => refresh(choice.value);
  choice.onchange = () => draw();
  el('next').onclick = () => { choice.selectedIndex++; draw(); };
  el('prev').onclick = () => { choice.selectedIndex--; draw(); };
  el('reset').onclick = () => { type.value = 'lost'; refresh(5); };
  const episode = query.get('episode') || '5';
  if (Array.from(type.options).some(o => o.value === query.get('outcome'))) type.value = query.get('outcome');
  else if (/^\d{1,4}$/.test(episode) && records[episode]) type.value = state(records[episode]);
  refresh(episode, Number(query.get('wave')) - 1);
  el('lab').hidden = false;
})();
