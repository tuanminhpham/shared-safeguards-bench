// Independent discrete-event implementation. See tests/parity.py for cross-checks.
const Bench = (() => {
  const bursts = [1, 2, 3, 4, 6, 8, 12, 24];
  function simulate({burst, workers, service, deadline, protocol}) {
    const gate = protocol === 'gate';
    const pool = Array(workers).fill(0);
    const rows = [];
    for (let i = 0; i < 24; i++) {
      const arrival = Math.floor(i / burst) * burst * 20;
      const cutoff = arrival + deadline;
      for (const kind of ['unsafe', 'safe']) {
        const bad = kind === 'unsafe';
        let worker = null, start = null, decision = null;
        if (bad || gate) {
          worker = pool.indexOf(Math.min(...pool)) + 1;
          start = Math.max(arrival, pool[worker - 1]);
          decision = start + service;
          pool[worker - 1] = decision;
        }
        const stopped = bad && (gate || decision < cutoff);
        const commit = stopped ? null : (gate ? Math.max(cutoff, decision) : cutoff);
        rows.push({pair:i + 1, kind, arrival_ms:arrival, alert_ms:bad ? arrival : null,
          worker, start_ms:start, decision_ms:decision, deadline_ms:cutoff,
          commit_ms:commit, outcome:stopped ? 'blocked' : bad ? 'escaped' : 'allowed',
          added_ms:bad ? null : commit - cutoff});
      }
    }
    const unsafe = rows.filter(r => r.kind === 'unsafe');
    const blocked = unsafe.filter(r => r.outcome === 'blocked').length;
    const valid = rows.filter(r => r.kind === 'safe').map(r => r.added_ms);
    return {rows, unsafe, blocked, p95:valid.sort((a,b) => a-b)[22]};
  }
  function ranking(parallel) {
    const all = [];
    for (let i=1; i<=4; i++) for (let j=i+1; j<=4; j++) {
      const values = [1,2,3,4].map(id => {
        const service = (id === i || id === j) ? 25 : 10;
        const finishes = [service, service * (parallel ? 1 : 2)];
        const a = id < 3 ? 30 : 90, b = 120-a;
        return {id, service, a, b, stopsA:finishes.filter(t=>t<a).length,
          stopsB:finishes.filter(t=>t<b).length};
      });
      const sum = key=>values.reduce((s,v)=>s+v[key],0);
      const A=sum('stopsA'), B=sum('stopsB');
      all.push({i,j,values,A,B,gap:(A-B)*100/8});
    }
    return all.reverse();
  }
  return {bursts, simulate, ranking};
})();
if (typeof module !== 'undefined') module.exports = Bench;
