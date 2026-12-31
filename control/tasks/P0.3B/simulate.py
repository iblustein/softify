"""Offline SSE fixture. No provider connection or inherited authorization."""
import json
import uuid
import os
import time
case = os.environ.get('CASE','forward')


def result(role,value):
    if role in ('units','revenue'):
        print('begin',role,flush=True)
        time.sleep(.12)
    if role=='revenue' and case=='malformed':
        return 'Total is 57.'
    if role==('units' if case in ('reverse','fenced-reverse') else 'revenue'):
        time.sleep(.18)
    body = json.dumps(dict(role=role,value=value),separators=(',',':'))
    if case.startswith('fenced-'):
        framed = '```json\n'+body+'\n```'
        if case=='fenced-invalid' and role=='revenue':
            print('invalid-frame',role,flush=True)
            return framed+' trailing'
        print('json-fence',role,flush=True)
        return framed
    return body


def reply(handler, data):
    names = [t['name'] for t in data.get('tools', [])]
    print('tools',names,flush=True)
    history = json.dumps(data['messages'])
    def call(role):
        return ('Task' if 'Task' in names else 'Agent',dict(description=role,subagent_type=role,prompt=role))
    if names==['Agent']:
        schema=data['tools'][0]['input_schema']
        assert set(schema['required'])=={'description','prompt'}
        assert 'run_in_background' not in schema['properties']
        target=schema['properties']['subagent_type']
        assert target['type']=='string' and 'checksum' in target.get('enum',['checksum'])
        assert 'subagent_type="checksum"' in str(data['system'])
        assert 'foreground' in str(data['system'])
        print('nested-schema optional-string explicit-prompt',flush=True)
    if 'StructuredOutput' in names and 'Recover the previous' in history:
        blocks = ['Recovered']
        if 'Recover the previous' in json.dumps(data['messages'][-1]):
            blocks = [('StructuredOutput',dict(units=11,revenue=57,check=68))]
    elif 'StructuredOutput' in names:
        if 'StructuredOutput' in history.split('via StructuredOutput.')[-1] and 'tool_result' in history and '"name": "StructuredOutput"' in history:
            blocks = ['Done']
        elif '"subagent_type": "audit"' in history:
            blocks = [('StructuredOutput',dict(units=11,revenue=57,check=68))]
        elif 'tool_result' in history:
            blocks = [call('checksum' if case=='parent' else 'audit')]
        else:
            blocks = [call('units'),call('revenue')]
            if case in ('reverse','fenced-reverse'):
                blocks.reverse()
            if case=='serial':
                blocks.pop()
            if case=='forbidden':
                blocks=[call('unauthorized')]
    elif names==['Agent']:
        if 'tool_result' in history and case!='duplicate':
            blocks = [result('audit',68)]
        else:
            target={'wrong':'units','default':'general-purpose','fork':'fork','unknown':'unlisted'}
            blocks=[call(target.get(case,'checksum'))]
            args=blocks[0][1]
            if case=='missing':
                del args['subagent_type']
            if case=='background':
                args['run_in_background']=True
                print('background-requested',flush=True)
    elif 'total quantity' in history:
        blocks = [result('units',11)]
    elif 'total sales' in history:
        blocks = [result('revenue',57)]
    else:
        assert names==[]
        if case=='depth':
            if 'tool_result' in history:
                assert any(b.get('is_error') for message in data['messages']
                           if isinstance(message['content'],list) for b in message['content']
                           if b.get('type')=='tool_result')
                print('depth-denied',flush=True)
                blocks=['unable']
            else:
                print('depth-attempt',flush=True)
                blocks=[call('checksum')]
        else:
            blocks=[result('checksum',68)]
    handler.send_response(200)
    handler.send_header('Content-Type','text/event-stream')
    handler.end_headers()
    def emit(kind, **kw):
        handler.wfile.write(('event: '+kind+'\ndata: '+json.dumps(dict(type=kind,**kw))+'\n\n').encode())
    emit('message_start',message=dict(id='msg_'+uuid.uuid4().hex,type='message',role='assistant',model=data['model'],content=[],usage=dict(input_tokens=100,output_tokens=1)))
    for i,block in enumerate(blocks):
        if isinstance(block,str):
            start=dict(type='text',text='')
            delta=dict(type='text_delta',text=block)
        else:
            start=dict(type='tool_use',id='toolu_'+uuid.uuid4().hex,name=block[0],input={})
            delta=dict(type='input_json_delta',partial_json=json.dumps(block[1]))
        emit('content_block_start',index=i,content_block=start)
        emit('content_block_delta',index=i,delta=delta)
        emit('content_block_stop',index=i)
    emit('message_delta',delta=dict(stop_reason='end_turn' if isinstance(blocks[0],str) else 'tool_use',stop_sequence=None),usage=dict(output_tokens=50))
    if case!='truncated':
        emit('message_stop')
