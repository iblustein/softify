"""Validate a supervised isolated run without printing raw event records."""
import json
from pathlib import Path
import sys


def verify(root, case):
    original = case
    if case in ('fenced-forward','fenced-reverse','fenced-invalid'):
        case = {'fenced-forward':'forward','fenced-reverse':'reverse','fenced-invalid':'malformed'}[case]
    state = root/'state'
    events = list(map(json.loads,(state/'events').read_text().splitlines()))
    log = (root/'count').read_text().splitlines()
    if original in ('fenced-forward','fenced-reverse'):
        assert sorted(x for x in log if x.startswith('json-fence ')) == [
            'json-fence audit','json-fence checksum','json-fence revenue','json-fence units']
    if original=='fenced-invalid':
        assert 'invalid-frame revenue' in log
    usage = [line.split() for line in log if line.startswith('usage ')]
    pending = [line.split() for line in log if line.startswith('pending ')]
    if case=='truncated':
        assert len(pending)==1 and not usage and log.count('uncertain 1')==1
        assert 'closed' in log and not (state/'complete').exists() and not (state/'checkpoint').exists()
        assert not any(e['event'] in ('permit','entered') for e in events)
        return
    assert not any(line.startswith('uncertain ') for line in log)
    assert sorted(int(x[1]) for x in usage)==list(range(1,len(pending)+1))
    assert all(x[5:9]==['100','0','0','50'] for x in usage)
    assert sorted(int(x[9]) for x in usage)==[450*i for i in range(1,len(usage)+1)]
    def select(name):
        return [x for x in events if x['event']==name]
    assert (state/'consumed').exists()
    assert not select('uncertain')
    assert all(set(x['tools']) <= {'Agent','Task','StructuredOutput'} for x in select('init'))
    assert select('init') and all(x['namedOnly'] for x in select('init'))
    schema_count=log.count('nested-schema optional-string explicit-prompt')
    if case in ('missing','wrong','default','unknown','fork','duplicate','parent','depth'):
        assert not (state/'complete').exists() and not (state/'checkpoint').exists()
        assert select('denied') and len(select('sealed'))==1 and select('halt')
        boundary=next(i for i,x in enumerate(log) if x.startswith('cancelled '))
        admitted=int(log[boundary].split()[1])
        assert admitted==len(usage)==sum(x.startswith('admitted ') for x in log)
        assert not any(x.startswith('admitted ') for x in log[boundary:])
        starts=select('SubagentStart')
        deny=select('denied')[0]
        assert sorted(e['role'] for e in starts[:2])==['revenue','units']
        if case=='parent':
            assert admitted==4 and len(starts)==2 and not deny.get('parent')
            assert deny['tool']=='Agent' and deny['targetPresent']
            return
        assert schema_count and starts[2]['role']=='audit'
        audit=starts[2]['id']
        assert len({e['id'] for e in starts})==len(starts)
        if case in ('depth','duplicate'):
            assert len(starts)==4 and starts[3]['role']=='checksum'
            assert [e['parent'] for e in select('permit') if e.get('role')=='checksum']==[audit]
            if case=='depth':
                assert log.count('depth-attempt')==log.count('depth-denied')==1
                assert deny['role']=='checksum'
                return
            assert admitted==7
        else:
            assert admitted==5 and len(starts)==3
        assert deny['kind']=='PreToolUse' and deny['role']=='audit' and deny['parent']==audit
        assert deny['tool']=='Agent' and deny['targetPresent']==(case!='missing')
        assert deny['id'] and deny['id'] not in {x['id'] for x in select('permit')}
        return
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
    assert schema_count==2
    if case=='background':
        assert log.count('background-requested')==1
        assert not any(x['backgroundRequested'] for x in select('permit'))
        case='forward'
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
    assert events.index(stop[2]) < events.index(stop[3])
    assert stop[2]['role']=='checksum' and stop[3]['role']=='audit'
    assert stop[0]['role']==('units' if case=='forward' else 'revenue')
    assert len(usage)==9
    children = [x for x in usage if x[2] in ('units','revenue')]
    assert sorted(x[2] for x in children)==['revenue','units']
    duration = min(int(x[4]) for x in children)-max(int(x[3]) for x in children)
    assert duration>0
    print('request overlap ms',duration/1000000)
    overlap = min(x['at'] for x in stop[:2])-max(x['at'] for x in start[:2])
    assert overlap>0
    print('overlap ms',overlap)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    verify(Path(sys.argv[1]),sys.argv[2])
    print(sys.argv[2],'PASS')
