import { query, type HookCallback, type Options } from '@anthropic-ai/claude-agent-sdk'
import assert from 'node:assert/strict'
import * as fs from 'node:fs'
import http from 'node:http'
import net from 'node:net'
import { Proof, roles, prompts, model, revision } from './proof.ts'

const p=new Proof()
const home=process.cwd()
assert(Object.keys(process.env).every(k=>['HOME','PATH','NoDefaultCurrentDirectoryInExePath'].includes(k)))
assert(fs.readdirSync('/sys/class/net').every(n=>n==='lo'))
for(const path of ['/run/credentials','/root/.claude','/etc/passwd','/var/lib','/home/user']) assert(!fs.existsSync(path))
assert(!fs.existsSync('consumed'))
assert(fs.readdirSync(home).sort().join(',')==='gateway,scope')
const cli=process.argv[2]
const record=(data:object)=>fs.appendFileSync('events',JSON.stringify({at:Date.now(),...data})+'\n',{mode:0o600})
const abort=new AbortController()
let session='', fault=false
let release:()=>void
const paired=new Promise<void>(resolve=>{release=resolve})
let closing:Promise<void>|undefined
function cancel(){
  if(closing) return closing
  fault=true
  bridge.close()
  closing=new Promise<void>(resolve=>{
    const request=http.request({socketPath:home+'/gateway',path:'/cancel',method:'POST'},response=>{
      record({event:response.statusCode===204?'sealed':'uncertain'})
      resolve()
    })
    request.on('error',()=>{record({event:'uncertain'});resolve()})
    request.setTimeout(1200,()=>request.destroy())
    request.end()
  }).finally(()=>abort.abort())
  return closing
}
const toolIds=new Set<string>()
const hook:HookCallback=async h=>{
  try{
    assert(!fault && Date.now()<p.deadline && h.session_id && (!session || session===h.session_id))
    session=h.session_id
    switch(h.hook_event_name){
      case 'PreToolUse': {
        const output=h.tool_name==='StructuredOutput'
        if(output) assert(!h.agent_id)
        assert(h.tool_use_id && !toolIds.has(h.tool_use_id))
        toolIds.add(h.tool_use_id)
        const updatedInput=output?p.validate(h.tool_input):p.reserve(h.tool_name,h.tool_input,h.agent_id)
        record({event:'permit',backgroundRequested:'run_in_background' in (h.tool_input as object) && (h.tool_input as {run_in_background?:boolean}).run_in_background===true,tool:h.tool_name,role:'subagent_type' in updatedInput?updatedInput.subagent_type:undefined,id:h.tool_use_id,parent:h.agent_id})
        return {hookSpecificOutput:{hookEventName:'PreToolUse',permissionDecision:'allow',updatedInput}}
      }
      case 'SubagentStart':
        p.start(h.agent_type,h.agent_id)
        record({event:'entered',role:h.agent_type,id:h.agent_id})
        if(p.overlap) release()
        else await Promise.race([paired,new Promise((_,reject)=>setTimeout(reject,2500))])
        assert(!fault && p.overlap)
        break
      case 'SubagentStop': p.stop(h.agent_type,h.agent_id,h.last_assistant_message);break
      default: throw Error()
    }
    record({event:h.hook_event_name,id:h.agent_id,role:h.agent_type,value:p.done.get(h.agent_type as typeof roles[number])})
    return {}
  }catch{
    const denied=h.hook_event_name==='PreToolUse'?{
      tool:h.tool_name,parent:h.agent_id,id:h.tool_use_id,
      targetPresent:!!h.tool_input && typeof h.tool_input==='object' && Object.hasOwn(h.tool_input,'subagent_type')
    }:{}
    record({event:'denied',kind:h.hook_event_name,role:h.agent_type,...denied})
    await cancel()
    return {continue:false}
  }
}
const bridge=net.createServer(s=>{
  if(fault){s.destroy();return}
  const u=net.connect(home+'/gateway')
  s.on('error',()=>u.destroy());u.on('error',()=>s.destroy())
  s.pipe(u).pipe(s)
})
async function run(){
  assert(process.getuid?.() && fs.readFileSync('scope','utf8').trim()===revision)
  fs.writeFileSync('consumed',revision,{flag:'wx'})
  await new Promise<void>(resolve=>bridge.listen(0,'127.0.0.1',resolve))
  const addr=bridge.address()
  assert(addr && typeof addr!=='string')
  const env={
    HOME:home,PATH:'/nonexistent',LANG:'C.UTF-8',TMPDIR:home,
    ANTHROPIC_BASE_URL:'http://127.0.0.1:'+addr.port,ANTHROPIC_API_KEY:'local-placeholder',
    CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC:'1',DISABLE_AUTOUPDATER:'1',
    CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS:'1',CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH:'2',CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS:'2',
    CLAUDE_CODE_DISABLE_BACKGROUND_TASKS:'1',CLAUDE_AUTO_BACKGROUND_TASKS:'0',CLAUDE_CODE_MAX_OUTPUT_TOKENS:'2048',CLAUDE_CODE_MAX_RETRIES:'0'
  }
  const opts:Options={
    env,model,cwd:home,pathToClaudeCodeExecutable:cli,settingSources:[],strictMcpConfig:true,mcpServers:{},
    tools:['Agent'],permissionMode:'dontAsk',canUseTool:async()=>({behavior:'deny',message:'outside proof'}),
    systemPrompt:'You are NEO. Analyze only the synthetic fixture through the requested specialists. No background work.',
    agents:Object.fromEntries(roles.map(r=>[r,{description:prompts[r],prompt:prompts[r],tools:r==='audit'?['Agent']:[],maxTurns:3}])),
    hooks:{PreToolUse:[{hooks:[hook]}],SubagentStart:[{hooks:[hook]}],SubagentStop:[{hooks:[hook]}]},
    outputFormat:{type:'json_schema',schema:{type:'object',additionalProperties:false,required:['units','revenue','check'],
      properties:{units:{type:'integer'},revenue:{type:'integer'},check:{type:'integer'}}}},
    maxTurns:8,maxBudgetUsd:1.3,abortController:abort,thinking:{type:'disabled'},persistSession:true
  }
  for(const resume of [false,true]){
    if(resume){
      const state=JSON.parse(fs.readFileSync('checkpoint','utf8'))
      assert(state.revision===revision && state.session===session && state.cost===p.cost)
      p.validate(state.result)
    }
    p.admit()
    const q=query({prompt:resume?'Recover the previous structured result exactly from context. No Agent calls. Return via StructuredOutput.':
      'In one message call Agent twice in parallel, subagent_type units and revenue respectively. Wait for both. Then call Agent once with subagent_type audit to verify their sum via its checksum specialist. Use the three returned integers as units, revenue and check via StructuredOutput.',
      options:{...opts,...(resume?{resume:session}:{})}})
    let complete=false
    try{
      for await(const m of q){
        assert(!fault && Date.now()<p.deadline)
        if(m.type==='system' && m.subtype==='init'){
          assert(!session || m.session_id===session)
          session=m.session_id
          assert(m.agents?.length===roles.length && roles.every(role=>m.agents?.includes(role)))
          record({event:'init',namedOnly:true,session,tools:m.tools,model:m.model})
          assert(m.tools.every(t=>['Task','Agent','StructuredOutput'].includes(t)) && m.mcp_servers.length===0)
        }
        if(m.type==='assistant' && m.parent_tool_use_id) record({event:'child',parent:m.parent_tool_use_id})
        if(m.type==='result'){
          record({event:'result',status:m.subtype,total:m.total_cost_usd,turns:m.num_turns,usage:m.usage})
          assert(!complete && m.session_id===session && m.subtype==='success' && !m.is_error)
          p.charge(m.total_cost_usd,m.num_turns)
          const result=p.validate(m.structured_output)
          if(!resume) fs.writeFileSync('checkpoint',JSON.stringify({revision,session,cost:p.cost,result}),{flag:'wx'})
          else p.finish(result)
          complete=true
          break
        }
      }
    }catch(error){await cancel();throw error}finally{q.close()}
    assert(complete && !fault)
    if(!resume) record({event:'stopped-at-checkpoint'})
  }
  assert(!fault && p.final && p.overlap)
  fs.writeFileSync('complete',JSON.stringify({cost:p.cost,overlap:p.overlap,calls:p.calls}),{flag:'wx'})
}
setTimeout(()=>void cancel(),50000).unref()
run().then(()=>process.exit(0)).catch(async()=>{await cancel();record({event:'halt'});process.exit(1)})
