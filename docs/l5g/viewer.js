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

  function init() {
    const root = document.getElementById('data');
    if (!root || !root.querySelector('#v-file')) return;
    const el = id => root.querySelector('#v-' + id);
    const file = el('file'), search = el('search'), page = el('page');
    const prev = el('prev'), next = el('next'), link = el('download');
    const table = el('table'), grid = el('grid'), message = el('message');
    const column = el('column'), scope = el('scope'), reset = el('reset');
    const descriptions = new Map();
    let actorIndex = -1;
    const pageSize = 12;
    const count = n => n.toLocaleString('en-US');
    let index = 0, rows = [], matches = [], request;

    for (const set of root.querySelectorAll('.v-set')) {
      const group = document.createElement('optgroup');
      group.label = set.querySelector('h4').textContent;
      for (const a of set.querySelectorAll('a')) {
        group.append(new Option(a.textContent, a.textContent));
        descriptions.set(a.textContent, a.parentNode.querySelector('p').textContent);
        const preview = document.createElement('button');
        preview.textContent = 'Preview';
        preview.setAttribute('type', 'button');
        preview.setAttribute('aria-label', 'Preview ' + a.textContent);
        preview.setAttribute('aria-controls', 'v-grid');
        preview.addEventListener('click', () => {
          file.value = a.textContent;
          load();
          file.focus({preventScroll:true});
          el('panel').scrollIntoView({block:'start'});
        });
        a.parentNode.querySelector('small').after(preview);
      }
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
      const actor = scope.value;
      matches = rows.filter(r => {
        if (actor && (r[actorIndex] !== actor)) return false;
        return !q || (k < 0 ? r.some(v => v.toLowerCase().includes(q)) : r[k].toLowerCase() === q);
      });
      reset.disabled = !actor && !q && k < 0;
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
      link.href = './results/' + name;
      link.download = name;
      link.setAttribute('aria-label', 'Download ' + name);
      el('note').textContent = descriptions.get(name);
      el('status').textContent = 'Loading ' + name;
      table.hidden = true;
      message.hidden = false;
      message.textContent = 'Loading preview…';
      reset.disabled = scope.disabled = prev.disabled = next.disabled = page.disabled = search.disabled = column.disabled = true;
      scope.replaceChildren(new Option('All values', ''));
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
        const data = csv(text);
        const header = data.shift();
        const candidates = ['model','arm','contrast','name','dataset','first','kind','gate','format','task','classification','group','family','subset','metric','presentation','scale','display','Z','Z1','changed','saved','G1G2','cut'];
        const field = candidates.find(k => {
          const i = header.indexOf(k);
          if (i < 0) return false;
          const unique = new Set(data.map(r => r[i]));
          return unique.size > 1 && unique.size <= 90 && !unique.has('');
        });
        actorIndex = header.indexOf(field);
        el('scope-title').textContent = actorIndex<0 ? 'Category' : 'Filter '+header[actorIndex];
        if (actorIndex !== -1) {
          const actors = new Set(data.map(row => row[actorIndex]));
          for (const a of actors) scope.append(new Option(a, a));
          scope.disabled = actors.size <= 1;
          if (preset.scope) scope.value = preset.scope;
        } else scope.options[0].text = 'Use column search';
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
    scope.addEventListener('change', filter);
    reset.addEventListener('click', () => {
      column.value = '-1';
      scope.value = '';
      search.value = '';
      setLabel();
      filter();
      search.focus();
    });
    for (const button of root.querySelectorAll('.v-shortcuts button[data-file]')) {
      button.addEventListener('click', () => {
        file.value = button.dataset.file;
        load(button.dataset);
      });
    }
    file.value = 'wide.csv';
    el('panel').hidden = false;
    load();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
