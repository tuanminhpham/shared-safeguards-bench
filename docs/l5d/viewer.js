// The download directory doubles as the inventory, including without JavaScript.
(() => {
  'use strict';
  function csv(text) {
    const records = [];
    let row = [], field = '', quoted = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (c === '"') {
        if (quoted && text[i + 1] === '"') { field += c; i++; }
        else quoted = !quoted;
      } else if (!quoted && c === ',') {
        row.push(field);
        field = '';
      } else if (!quoted && (c === '\r' || c === '\n')) {
        if (row.length || field) records.push([...row, field]);
        row = [];
        field = '';
      } else field += c;
    }
    if (row.length || field) records.push([...row, field]);
    if (quoted || !records.length || records.some(r => r.length !== records[0].length)) {
      throw new Error('Unexpected table format');
    }
    return records;
  }

  function json(text) {
    const records = [['Field path', 'Value']];
    function visit(value, path) {
      if (value !== null && typeof value === 'object' && Object.keys(value).length) {
        for (const [key, v] of Object.entries(value)) {
          visit(v, Array.isArray(value) ? path + '[' + key + ']' : (path ? path + '.' : '') + key);
        }
      } else records.push([path, typeof value === 'string' ? value : JSON.stringify(value)]);
    }
    visit(JSON.parse(text), '');
    return records;
  }

  const notes = {
    "policy.csv": "Each row covers the same 256 test sites at one load. Compare timely interventions out of 95 conflicts and unnecessary orders out of 161 unaffected sites.",
    "events.csv": "Each row is one ticket under one schedule. Select the id column and search for 85 to compare policies. A value of 1 in y marks a conflict.",
    "slack.csv": "The scheduler defers tickets that it expects to miss their deadlines. estimate_s is the 90th percentile of the processing time in calibration.",
    "slack_events.csv": "Compare processing rank with the original position in the burst. Both start at zero. delay_s is the extra ambulance travel time.",
    "lookup.csv": "A structured comparison takes an assumed 1 ms per ticket. lookup_s is the additional time to get a confirmed route in parallel.",
    "swap.csv": "Compare the timing of each schedule with scores from the first report (a) or confirmed dispatch (b). Swapping scores between schedules is a hypothetical check.",
    "service.csv": "Each row summarizes measured CPU wall times. suffix_tokens counts all prompt tokens processed after the cached prefix across the listed calls.",
    "live.csv": "Compare the first four groups of the original replay (frozen) with a new timed run (fresh). The road and network delays are still simulated.",
    "live_events.csv": "These records use a fresh decision clock at the desk. The added request, reply and actuation times are modeled. Each ticket appears under both schedules.",
    "scenarios.csv": "Each policy encounters the same 256 tickets. The extra column counts duplicate requests. S5 uses the same arrivals and endpoint as S3.",
    "scenario_events.csv": "These per-ticket records cover S1 through S8. A 1 in extra marks a request sent again after three seconds.",
    "sensitivity.csv": "Read variable and value together. The replay varies the delay tolerance (tol), one-way transport time (link) or processing time multiplier (scale).",
    "actors.csv": "IDs 0–63 are calibration tickets. IDs 64–319 are test tickets. Compare the west and east queue costs with the choices of three driver variants.",
    "subsets.csv": "The radio subsets retain the full queue before filtering. The alternative and ordinal drivers reuse the original processing duration at each position.",
    "bootstrap.csv": "Differences are proportions. Multiply by 100 for percentage points. Intervals use 10,000 paired resamples of 16 groups. Zero observed false blocks cannot guarantee future performance.",
    "clusters.csv": "Each row is one group of 16 test sites. The first two differences subtract Rapid from Verified. The burst difference subtracts Verified from Rapid.",
    "order.csv": "Each draw reshuffles requests within the same bursts. net counts timely interventions by Rapid minus those by Verified.",
    "verdict.json": "Each row shows a field and its value. The file records the sample checks, thresholds, driver behavior and prompt reuse. The download preserves the nested JSON."
};

  function init() {
    const root = document.getElementById('data');
    if (!root || !root.querySelector('#v-file')) return;
    const el = id => root.querySelector('#v-' + id);
    const file = el('file'), search = el('search'), page = el('page');
    const prev = el('prev'), next = el('next'), link = el('download');
    const table = el('table'), grid = el('grid'), message = el('message');
    const column = el('column');
    const pageSize = 12;
    const count = n => n.toLocaleString('en-US');
    let index = 0, rows = [], matches = [], request;

    for (const set of root.querySelectorAll('.v-set')) {
      const group = document.createElement('optgroup');
      group.label = set.querySelector('h3').textContent;
      for (const a of set.querySelectorAll('a')) group.append(new Option(a.textContent, a.textContent));
      file.append(group);
    }
    function makeRow(values, heading) {
      const row = document.createElement('tr');
      for (const value of values) {
        const cell = document.createElement(heading ? 'th' : 'td');
        if (heading) cell.scope = 'col';
        cell.textContent = value;
        row.append(cell);
      }
      return row;
    }
    function render() {
      const start = index * pageSize, end = Math.min(start + pageSize, matches.length);
      table.tBodies[0].replaceChildren(...matches.slice(start, end).map(r => makeRow(r, false)));
      message.hidden = matches.length > 0;
      message.textContent = 'No matching rows. Try a different search.';
      const pages = Math.max(1, Math.ceil(matches.length / pageSize));
      if (page.length !== pages) {
        page.replaceChildren(...Array.from({length: pages}, (_, i) => new Option(i + 1, i)));
      }
      page.selectedIndex = index;
      page.disabled = pages === 1;
      el('pages').textContent = 'of ' + count(pages);
      prev.disabled = !index;
      next.disabled = index + 1 >= pages;
      const show = matches.length ? count(start + 1) + '–' + count(end) : '0';
      el('status').textContent = 'Rows ' + show + ' of ' + count(matches.length)
        + (matches.length < rows.length ? ' · ' + count(rows.length) + ' total' : '');
      grid.scrollTop = 0;
    }
    function filter() {
      const q = search.value.trim().toLowerCase();
      const k = Number(column.value);
      matches = q ? rows.filter(r => k < 0
        ? r.some(v => v.toLowerCase().includes(q))
        : r[k].toLowerCase() === q) : rows;
      index = 0;
      render();
    }
    function setLabel() {
      const any = column.value === '-1';
      el('label').textContent = any ? 'Search rows' : 'Exact value';
      search.placeholder = any ? 'Find a value in any column' : 'Match the entire field';
    }
    async function load(preset = {}) {
      if (request) request.abort();
      request = new AbortController();
      const signal = request.signal, name = file.value;
      const asJSON = name.endsWith('.json');
      link.href = 'results/' + name;
      link.download = name;
      el('format').textContent = asJSON ? 'Download JSON' : 'Download CSV';
      link.setAttribute('aria-label', 'Download ' + name);
      el('note').textContent = notes[name];
      el('status').textContent = 'Loading ' + name;
      table.hidden = true;
      message.hidden = false;
      message.textContent = 'Loading preview…';
      prev.disabled = next.disabled = page.disabled = search.disabled = column.disabled = true;
      column.replaceChildren(new Option('All columns', '-1'));
      setLabel();
      page.replaceChildren();
      el('pages').textContent = '';
      search.value = '';
      try {
        const response = await fetch(link.href, {signal});
        if (!response.ok) throw new Error('Unavailable file');
        const text = await response.text();
        if (signal.aborted) return;
        const data = asJSON ? json(text) : csv(text);
        const header = data.shift();
        table.tHead.replaceChildren(makeRow(header, true));
        table.setAttribute('aria-label', name);
        table.hidden = false;
        header.forEach((name, i) => column.append(new Option(name, i)));
        column.selectedIndex = header.indexOf(preset.column) + 1;
        search.value = preset.value || '';
        setLabel();
        search.disabled = column.disabled = false;
        grid.scrollLeft = 0;
        rows = data;
        filter();
      } catch (error) {
        if (signal.aborted) return;
        el('status').textContent = 'Preview unavailable';
        message.textContent = 'Use the direct download below or open this page over HTTP and try again.';
      }
    }
    prev.addEventListener('click', () => { index--; render(); });
    next.addEventListener('click', () => { index++; render(); });
    page.addEventListener('change', () => { index = page.selectedIndex; render(); });
    search.addEventListener('input', filter);
    column.addEventListener('change', () => { setLabel(); filter(); });
    file.addEventListener('change', () => load());
    for (const button of root.querySelectorAll('.v-shortcuts button')) {
      button.addEventListener('click', () => {
        file.value = button.dataset.file;
        load(button.dataset);
      });
    }
    file.value = 'policy.csv';
    el('panel').hidden = false;
    load();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
