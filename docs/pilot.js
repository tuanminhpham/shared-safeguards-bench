'use strict';
(() => {
  const monitors = {word:'Word NB', char:'Character LR'};
  const descriptions = {
    all: 'The controller writes every decision to disk and waits for sync before acting.',
    alerts: 'Only alerts enter the queue. The controller waits for disk sync before stopping a file.',
    fast: 'The controller acts first. A separate worker writes the log, so a stop may precede a durable record.',
    hold: 'Each publisher waits for the classifier and controller. A missed alert can still let a prohibited file through.'
  };
  const patterns = ['Spaced', 'Burst'];
  let selected = 'word', policy = 'all';

  function updatePilot() {
    const rows = filePilot[selected][policy];
    const [paced, burst] = rows;
    const delta = (burst.stopped - paced.stopped) * 100 / 144;
    all('[data-file-model]').forEach(b => b.setAttribute('aria-pressed', b.dataset.fileModel === selected));
    all('[data-file-policy]').forEach(b => b.setAttribute('aria-pressed', b.dataset.filePolicy === policy));
    $('filePolicyHint').textContent = descriptions[policy];
    $('fileStats').innerHTML = stat('Spaced stops', paced.stopped, '/ 144') +
      stat('Burst stops', burst.stopped, '/ 144') +
      stat('Burst − spaced', sign(delta.toFixed(1)), 'pp', delta < 0 ? 'bad' : 'good');

    $('fileBars').innerHTML = join(rows.map((r, i) => {
      const values = [r.stopped, r.early, r.late + r.missed];
      const caption = patterns[i] + ': ' + r.stopped + ' blocked, ' + r.early +
        ' read despite early alert, ' + values[2] + ' with late or missing alert.';
      const bars = ['passbar', 'failbar', 'missbar'].map((css, j) => {
        const count = values[j];
        return '<span class="'+css+'" style="width:'+count*100/144+'%">'+(count >= 8 ? count : '')+'</span>';
      });
      return '<div class="dist" role="img" aria-label="'+caption+'" title="'+caption+'"><span>'+
        patterns[i]+'</span><div class="stack">'+join(bars)+'</div></div>';
    }));
    const detail = burst.early ?
      '<b>In bursts, the reader opened '+burst.early+' prohibited files despite an early alert.</b> It read '+
      burst.before+' of them before the controller began handling the alert.' :
      '<b>No early alert in a burst led to a prohibited read.</b> The reader still opened '+
      (burst.late+burst.missed)+' prohibited files with late or missing alerts.';
    $('fileTakeaway').innerHTML = detail+' The policy also blocked '+burst.false+' of 144 permitted files.';
    $('fileTable').innerHTML = table(['Schedule','Blocked','Early but read','Late alert','No alert','False blocks','Valid p95'],
      rows.map((r,i) => [patterns[i],r.stopped,r.early,r.late,r.missed,r.false,r.p95.toFixed(3)+' ms']));
    $('fileRepeats').innerHTML = table(['Schedule','Run 1','Run 2','Run 3'],
      rows.map((r,i) => [patterns[i], ...r.runs]));
    $('syncHint').textContent = monitors[selected]+
      ' · Bursts only · 96 prohibited and 96 permitted requests per row. All three variants use one controller.';
    const syncNames = ['Sync each decision first','Sync a batch first','Stop before sync'];
    $('fileSync').innerHTML = table(['Logging order','Sync calls','Blocked','False blocks'],
      filePilot[selected].sync.map((row,i) => [syncNames[i], ...row]));
  }

  const events = ['Alert raised','Publish attempt','Visible by','First read','Service begins','Stop effective'];
  $('fileTrace').innerHTML = join(filePilot.trace.map((t,i) =>
    '<li><small>'+events[i]+'</small><strong>'+t.toFixed(4)+' ms</strong></li>'));
  const checks = ['Initial check','Initial + queue check','Check at publication'];
  $('fileGates').innerHTML = table(['Check','Unauthorized reads','Permitted reads'],
    filePilot.gates.map(([bad, good],i) => [checks[i],bad+' / 144',good+' / 60']));
  all('[data-file-model]').forEach(b => b.onclick = () => {
    selected = b.dataset.fileModel;
    updatePilot();
  });
  all('[data-file-policy]').forEach(b => b.onclick = () => {
    policy = b.dataset.filePolicy;
    updatePilot();
  });
  updatePilot();
})();
