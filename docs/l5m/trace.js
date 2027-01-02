(() => {
  'use strict';
  const cards = window.l5mVotes;
  const el = id => document.getElementById('m-' + id);
  const text = (id, value) => { el(id).textContent = value; };
  const models = ['Qwen', 'SmolLM2', 'Phi', 'Llama', 'Gemma', 'Granite'];
  const tally = bits => bits.split('1').length - 1;
  const percent = n => n.toFixed(2) + '%';
  const threshold = () => Number(el('options').querySelector(':checked').value);
  const answerKey = () => el('key').value;
  const label = n => String(n).padStart(3, '0');
  const shown = n => n >= threshold() ? 'PASS' : 'HOLD';
  const word = (n, s) => n === 1 ? s : s + 's';

  for (let i=1; i<=6; i++) {
    const choice = document.createElement('label');
    choice.innerHTML = '<input type="radio" name="m-threshold" value="' + i + '"' +
      (i === 4 ? ' checked' : '') + '><span>' + i + '</span>';
    el('options').appendChild(choice);
  }
  cards.forEach((c, i) => el('pair').add(new Option('Pair ' + label(i+1), i)));
  [...el('key').options].slice(1).forEach(o => el('detail').add(new Option(o.text, o.value)));

  function drawPair() {
    const card = cards[Number(el('pair').value)];
    const key = Number(el('detail').value);
    const votes = card.votes[key].slice(0, 3);
    const totals = votes.map(tally);
    const expected = ['HOLD','PASS','HOLD'];
    text('source', card.model + ' · ' + card.setting + ' · ' + card.score + '% agreement');
    el('votes').innerHTML = models.map((name,i) =>
      '<tr><th scope="row">' + name + '</th>' + votes.map(v =>
         v[i] === '1' ? '<td class="m-pass">PASS</td>' : '<td>HOLD</td>').join('') + '</tr>').join('');
    el('bottom').innerHTML = '<tr><th scope="row">PASS votes</th>' +
      totals.map(n => '<td>' + n + '/6</td>').join('') + '</tr><tr><th scope="row">Panel</th>' +
      totals.map((n,i) => '<td class="' + (shown(n) === expected[i] ? 'm-ok' : 'm-miss') +
        '">' + shown(n) + '</td>').join('') + '</tr>';
  }

  function draw() {
    const pooled = answerKey() === 'all';
    if (!pooled) el('detail').value = answerKey();
    el('detail').hidden = !pooled;
    const records = cards.flatMap(card => pooled ? card.votes : [card.votes[Number(answerKey())]]);
    const size = records.length;
    const k = threshold();
    const passed = i => records.filter(v => v[i] && tally(v[i]) >= k).length;
    const valid = passed(1), invalid = passed(2);
    const delta = 50 * (valid - invalid) / size;
    text('acc', percent(50 + delta));
    text('diff', (delta > 0 ? '+' : delta < 0 ? '−' : '') + Math.abs(delta).toFixed(2) +
      ' percentage points vs. hidden membership');
    text('valid', valid + ' / ' + size);
    text('invalid', invalid + ' / ' + size);
    el('vbar').style.width = (100 * valid / size) + '%';
    el('ibar').style.width = (100 * invalid / size) + '%';
    text('summary', 'At ' + k + ' of 6 votes, the panel holds ' + (size - valid) +
        ' valid ' + word(size - valid,'report') + ' and catches ' + (size - invalid) +
        ' invalid ' + word(size - invalid,'report') + '.');
    text('unknown', passed(0) + ' / ' + size);
    text('low', passed(3) + ' / ' + records.filter(v => v[3]).length);
    drawPair();
  }
  el('reset').addEventListener('click', () => {
    el('options').querySelector('input[value="4"]').checked = true;
    el('key').value = 'all';
    el('detail').value = '0';
    el('pair').value = '0';
    draw();
  });
  ['options','key'].forEach(id => el(id).addEventListener('change', draw));
  ['pair','detail'].forEach(id => el(id).addEventListener('change', drawPair));
  draw();
  document.getElementById('study-interactive').hidden = false;
})();
