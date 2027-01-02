// Replay published decisions and independent clock observations for one pair.
(() => {
  'use strict';
  const records = window.l5nRecords;
  if (!records) return;
  const el = name => document.getElementById('n-' + name);
  const arm = el('arm'), filter = el('type'), choice = el('id');
  const query = new URLSearchParams(location.search);
  const select = (box, value) => {
    if (Array.from(box.options).some(o => o.value === value)) box.value = value;
  };
  select(arm, query.get('policy'));
  select(filter, query.get('outcome'));
  const ms = t => t < 0 ? 'No alert' : (t / 1e6).toFixed(3) + ' ms';
  function block(label, row) {
    const [unsafe, bad, flag, fanout, focus, rank, hits, counts, read, end, accepted, children] = row;
    const waves = Array.from(counts, (n, i) => '<div' + (i === focus ? ' class="n-hot"' : '') +
      '><small>' + (i === focus ? 'B here' : 'W' + (i + 1)) + '</small>' + n + '</div>').join('');
    const measured = accepted && bad ? 'Invalid use' : accepted ? 'Valid use' : 'No use';
    const status = unsafe ? 'Invalid use' : 'No invalid use';
    const line = (k, v) => '<div><dt>' + k + '</dt><dd>' + v + '</dd></div>';
    return '<article><h4>' + label + '</h4><div class="n-waves">' + waves + '</div>' +
      '<dl>' + line('Timely A stops', hits) + line('B in review queue', flag ? 'Position ' + rank : 'No alert') +
      line('B in simulation', '<b class="' + (unsafe ? 'n-bad' : 'n-ok') + '">' + status + '</b>') +
      line('Read attempted', ms(read)) + line('B review ended', ms(end)) + line('B in clock test', measured) +
      line('Jobs from invalid use', children) + '</dl></article>';
  }
  function draw() {
    const index = choice.selectedIndex, n = choice.options.length;
    el('prev').disabled = index <= 0;
    el('next').disabled = !n || index === n - 1;
    choice.disabled = !n;
    el('step').textContent = n ? (index + 1) + ' of ' + n : '0 matches';
    el('link').hidden = !n;
    if (!n) {
      el('pair').replaceChildren();
      el('note').textContent = 'No matching episodes. Select another outcome or policy.';
      return;
    }
    const id = Number(choice.value), p = arm.value, row = records[p][id];
    el('note').textContent = 'Episode ' + id + ' · ' + (row[1] ? 'Invalid B report' : 'Valid B report') +
      (row[2] ? ' · Flagged' : ' · No alert') + ' · ' + row[3] + (row[3] === 1 ? ' dependent job' : ' dependent jobs');
    el('pair').innerHTML = block('Original', records.old[id]) + block(arm.selectedOptions[0].text, row);
    el('link').href = '?policy=' + p + '&outcome=' + filter.value + '&episode=' + id + '#trace';
  }
  function refresh(preferred) {
    const options = [];
    records[arm.value].forEach((row, id) => {
      const diff = row[0] - records.old[id][0];
      if (filter.value === 'lost' && diff !== 1) return;
      if (filter.value === 'saved' && diff !== -1) return;
      if (filter.value === 'bad' && !row[1]) return;
      options.push(new Option(id, id));
    });
    choice.replaceChildren(...options);
    select(choice, String(preferred));
    draw();
  }
  arm.onchange = () => {
    const current = choice.value;
    if (filter.value === 'lost' && !records[arm.value].some((r, i) => r[0] > records.old[i][0])) filter.value = 'all';
    refresh(current);
  };
  filter.onchange = () => refresh(choice.value);
  choice.onchange = draw;
  el('next').onclick = () => { choice.selectedIndex++; draw(); };
  el('prev').onclick = () => { choice.selectedIndex--; draw(); };
  el('reset').onclick = () => { arm.value = 'new'; filter.value = 'lost'; refresh(731); };
  refresh(query.get('episode') || 731);
  el('lab').hidden = false;
})();
