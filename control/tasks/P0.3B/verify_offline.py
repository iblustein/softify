"""Validate a supervised isolated run without printing raw event records."""
import json
from pathlib import Path
import sys


def verify(root, case):
    state = root/'state'
    events = list(map(json.loads,(state/'events').read_text().splitlines()))
    log = (root/'count').read_text().splitlines()
    def select(name):
        return [x for x in events if x['event']==name]
    assert (state/'consumed').exists()
    assert not select('uncertain')
    assert all(set(x['tools']) <= {'Agent','Task','StructuredOutput'} for x in select('init'))
    if case in ('serial','malformed','forbidden'):
        assert not (state/'complete').exists() and not (state/'checkpoint').exists()
        assert select('denied') and len(select('sealed'))==1 and select('halt')
        boundary = next(i for i,x in enumerate(log) if x.startswith('cancelled '))
        admitted = int(log[boundary].split()[1])
        assert admitted == sum(x.startswith('admitted ') for x in log)
        assert admitted == (3 if case=='malformed' else 1)
        if case=='forbidden':
            assert not select('permit') and not select('entered')
        if case=='serial':
            assert len(select('entered'))==1 and not select('SubagentStart')
        if case=='malformed':
            assert select('denied')[0]['role']=='revenue'
        return
    assert case in ('forward','reverse')
    assert not select('halt') and not select('denied')
    assert len(select('init'))==2 and len({e['session'] for e in select('init')})==1
    assert len(select('stopped-at-checkpoint'))==1
    assert len(select('result'))==2 and all(e['status']=='success' for e in select('result'))
    assert json.loads((state/'complete').read_text())['calls']==2
    assert json.loads((state/'checkpoint').read_text())['result']==dict(units=11,revenue=57,check=68)
    permits = [x for x in select('permit') if x['tool']=='Agent']
    assert len(permits)==len(set(x['id'] for x in permits))==4
    start = select('SubagentStart')
    stop = select('SubagentStop')
    assert len(start)==len(stop)==len(set(x['id'] for x in start))==4
    assert {x['role']:x['id'] for x in start}=={x['role']:x['id'] for x in stop}
    assert {x['role']:x['value'] for x in stop}==dict(units=11,revenue=57,checksum=68,audit=68)
    assert permits[-1]['role']=='checksum' and permits[-1]['parent']==start[2]['id']
    assert start[2]['role']=='audit' and start[3]['role']=='checksum'
    assert stop[2]['role']=='checksum' and stop[3]['role']=='audit'
    assert stop[0]['role']==('units' if case=='forward' else 'revenue')
    assert max(log.index('begin '+r) for r in ('units','revenue')) < min(log.index('paired '+r) for r in ('units','revenue'))
    overlap = min(x['at'] for x in stop[:2])-max(x['at'] for x in start[:2])
    assert overlap>0
    print('overlap ms',overlap)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    verify(Path(sys.argv[1]),sys.argv[2])
    print(sys.argv[2],'PASS')
