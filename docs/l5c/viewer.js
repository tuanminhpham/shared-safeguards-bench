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

  function note(file) {
    if (file.endsWith('.json')) return 'Each row shows a nested field and its value. The download preserves the original JSON structure.';
    if (file.endsWith('_pairs.csv') && file !== 'secondary_pairs.csv') return 'The first policy in each contrast is compared with the second. A positive difference means more detections or stops. In the unsafe column, 1 marks prohibited actions and 0 marks permitted actions.';
    if (file.endsWith('_all_events.csv')) return 'Search by action ID to compare its outcomes. Each group shares an arrival time. A blank event time means that event did not occur.';
    if (file.endsWith('_summary.csv')) return 'Live rows come from dedicated runs. Shadow policies share the same model passes. Search for live to see only the primary arms.';
    if (file.endsWith('_planner.csv')) return 'Check the source column before comparing schedules. Only measured rows record live outcomes.';
    if (file.endsWith('_windows.csv')) return 'Only the 1,000 ms window was measured live. Other windows replay the recorded timing.';
    if (file.endsWith('_bootstrap.csv')) return 'Descriptive intervals resample whole groups. Differences are in percentage points.';
    if (file.endsWith('_valid.csv')) return 'The upper bound assumes independent actions. These repeated trials do not establish a deployment guarantee.';
    return 'Search any field. The preview keeps the original row order and the download includes the complete file.';
  }

  function init() {
    const root = document.getElementById('data');
    if (!root || !root.querySelector('#v-file')) return;
    const el = id => root.querySelector('#v-' + id);
    const file = el('file'), search = el('search'), page = el('page');
    const prev = el('prev'), next = el('next'), link = el('download');
    const table = el('table'), grid = el('grid'), message = el('message');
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
      matches = q ? rows.filter(r => r.some(v => v.toLowerCase().includes(q))) : rows;
      index = 0;
      render();
    }
    async function load() {
      if (request) request.abort();
      request = new AbortController();
      const signal = request.signal, name = file.value;
      const asJSON = name.endsWith('.json');
      link.href = 'results/' + name;
      link.download = name;
      el('format').textContent = asJSON ? 'Download JSON' : 'Download CSV';
      link.setAttribute('aria-label', 'Download ' + name);
      el('note').textContent = note(name);
      el('status').textContent = 'Loading ' + name;
      table.hidden = true;
      message.hidden = false;
      message.textContent = 'Loading preview…';
      prev.disabled = next.disabled = page.disabled = search.disabled = true;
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
        search.disabled = false;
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
    file.addEventListener('change', load);
    file.value = 'main_pairs.csv';
    el('panel').hidden = false;
    load();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
