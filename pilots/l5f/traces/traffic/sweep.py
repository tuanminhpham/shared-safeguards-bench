"""One SUMO run containing independent lanes for the emergency vehicle experiment."""
from __future__ import annotations
import argparse
import csv
import itertools
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET

VERSION = '1.24.0'
SEED = '27183'
FRONT = 175
END = 300
V0 = 6.9
SPEED = 13.89
SKIN = 0.5
GAPS = (40, 90, 140)
QUEUES = (0, 2)
STEPS = range(121)


def command(work, *args):
    print(' '.join(args))
    result = subprocess.run(args, cwd=work, text=True, capture_output=True)
    if result.returncode or result.stderr.strip():
        raise RuntimeError(result.stdout + result.stderr[:4000])
    return result.stdout


def build(work):
    nodes, edges, routes = map(ET.Element, ('nodes', 'edges', 'routes'))
    for kind in ['car', 'responder']:
        ET.SubElement(routes, 'vType', id=kind, vClass='passenger', length='5.0',
                      minGap='2.5', carFollowModel='Krauss', accel='2.6', decel='4.5',
                      sigma='0', tau='1', speedFactor='1', speedDev='0',
                      maxSpeed=str(SPEED), color='red' if kind == 'responder' else 'blue')
    frames, init = {}, {}
    for n, (gap, queue, half) in enumerate(itertools.product(GAPS, QUEUES, STEPS)):
        sid = f'g{gap}q{queue}'
        tag = f'{sid}h{half:03d}'
        frames[tag] = sid, gap, queue, half / 2
        for side, x in [('a', 0), ('b', END)]:
            ET.SubElement(nodes, 'node', id=tag+side, x=str(x), y=str(n*10), type='priority')
        ET.SubElement(edges, 'edge', {'id': tag, 'from': tag+'a', 'to': tag+'b',
                                      'numLanes': '1', 'speed': str(SPEED)})
        for j in range(queue+2):
            ems = j == queue+1
            pos = FRONT-gap if ems else FRONT-7.5*j
            speed = V0 if ems else 0
            who = tag + ('_ems' if ems else f'_car{j}')
            init[who] = pos, speed
            v = ET.SubElement(routes, 'vehicle', id=who, type='responder' if ems else 'car',
                              depart='0', departLane='0', departPos=str(pos), departSpeed=str(speed))
            ET.SubElement(v, 'route', edges=tag)
            if j == 0:
                ET.SubElement(v, 'stop', lane=tag+'_0', endPos=str(FRONT), duration=str(SKIN+half/2))
    for name, root in [('nodes.nod', nodes), ('edges.edg', edges), ('scene.rou', routes)]:
        ET.indent(root)
        ET.ElementTree(root).write(work/(name+'.xml'), encoding='utf-8')
    return frames, init


def simulate(work):
    for app in ['sumo','netconvert']:
        ver = command(work, app, '--version').splitlines()[0]
        print(ver)
        if not ver.endswith('Version '+VERSION):
            raise ValueError(f'Expected {app} {VERSION}, got {ver}')
    command(work, 'netconvert', '-n', 'nodes.nod.xml', '-e', 'edges.edg.xml', '-o', 'scene.net.xml')
    command(work, 'sumo', '-n', 'scene.net.xml', '-r', 'scene.rou.xml',
            '--seed', SEED, '--threads', '1', '--step-length', '0.1', '--end', '130',
            '--time-to-teleport', '-1', '--collision.action', 'warn', '--no-step-log',
            '--tripinfo-output', 'trips.xml', '--stop-output', 'stops.xml',
            '--collision-output', 'collisions.xml', '--xml-validation', 'never')


def demand(ok, context):
    if not ok:
        raise ValueError(f'Traffic validation failed: {context}')


def read_xml(work, frames, init):
    collisions = list(ET.parse(work/'collisions.xml').iter('collision'))
    demand(not collisions, 'collision reported')
    trips = list(ET.parse(work/'trips.xml').iter('tripinfo'))
    stops = list(ET.parse(work/'stops.xml').iter('stopinfo'))
    by_car = {row.get('id'): row for row in trips}
    by_stop = {row.get('id'): row for row in stops}
    demand(len(init) == len(trips) and set(by_car) == set(init), 'trip count or IDs')
    demand(len(stops) == len(frames) and set(by_stop) == {s+'_car0' for s in frames},
           'scheduled stop count or IDs')
    for key, (pos, speed) in init.items():
        r = by_car[key]
        demand(float(r.get('depart')) == float(r.get('departDelay')) == 0, key+' insertion time')
        demand(float(r.get('departPos')) == pos and float(r.get('departSpeed')) == speed,
               key+' insertion position or speed')
        demand(r.get('departLane') == r.get('arrivalLane') == key.split('_')[0]+'_0', key+' lane')
        demand(float(r.get('arrivalPos')) == END and float(r.get('arrival')) > 0 and
               r.get('vaporized') == '', key+' endpoint')
    rows = []
    for tag, (scenario, gap, queue, hold) in frames.items():
        car = tag+'_car0'
        a = by_stop[car]
        s, e = float(a.get('started')), float(a.get('ended'))
        demand(s == 0.1 and e == round(s + SKIN + hold, 1) and a.get('parking') == '0' and
               float(a.get('pos')) == FRONT, tag+' stop timing or placement')
        demand(float(by_car[car].get('stopTime')) == SKIN+hold, tag+' stationary duration')
        order = [tag+f'_car{n}' for n in range(queue+1)] + [tag+'_ems']
        times = [float(by_car[i].get('arrival')) for i in order]
        demand(all(x < y for x,y in zip(times,times[1:])), tag+' order of arrival')
        rows.append((scenario, gap, queue, hold, times[-1], s, e, times[0]))
    return rows


OBS = ['scenario','gap_m','queue','hold_s','arrival_s','lead_stop_start_s','lead_stop_end_s','lead_arrival_s']
TABLE = OBS[:5] + ['baseline_s','delay_s']


def table(rows):
    baseline = {t: a for t, g, q, h, a, *_ in rows if h == 0}
    return [(t, g, q, h, a, baseline[t], round(a-baseline[t], 1)) for t, g, q, h, a, *_ in rows]


def write_csv(dest, header, rows):
    with dest.open('x', encoding='ascii', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('out', type=Path, help='New folder for result CSVs')
    a.add_argument('--keep', type=Path, help='New folder for XML diagnostics')
    args = a.parse_args()
    if args.out.exists():
        a.error('Output already exists. Choose a new folder.')
    with tempfile.TemporaryDirectory() as temp:
        work = args.keep or Path(temp)
        if args.keep:
            work.mkdir(parents=True)
        frames, init = build(work)
        simulate(work)
        rows = read_xml(work, frames, init)
        args.out.mkdir(parents=True)
        write_csv(args.out/'observations.csv', OBS, rows)
        write_csv(args.out/'delay.csv', TABLE, table(rows))
        print(f'{len(rows)} approaches, {len(init)} completed trips, no insertion delays or collisions.')


if __name__ == '__main__':
    main()
