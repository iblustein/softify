import test from 'node:test'
import assert from 'node:assert/strict'
import {Proof,expected,schema} from './proof.ts'
const input=(subagent_type:string)=>({subagent_type,prompt:'ignored',description:'fixture'})
function initial(){
 const p=new Proof()
 p.admit()
 for(const r of ['units','revenue']){
   assert.notEqual(p.reserve('Agent',input(r)).prompt,'ignored')
   p.start(r,r)
 }
 return p
}
function ready(){
 const p=initial()
 p.stop('units','units','11')
 p.stop('revenue','revenue','57')
 p.reserve('Agent',input('audit'))
 p.start('audit','a')
 p.reserve('Agent',input('checksum'),'a')
 p.start('checksum','c')
 p.stop('checksum','c','68')
 p.stop('audit','a','68')
 p.charge(.2,4)
 return p
}
test('parallel, nested, checkpoint and cumulative recovery',()=>{
 const p=ready()
 const saved=JSON.stringify(p.validate(expected))
 assert(p.overlap && !p.final)
 p.admit()
 p.charge(.3,1)
 p.finish(JSON.parse(saved))
 assert(p.final && p.cost===.3)
 assert.throws(()=>p.finish(expected))
})
for(const [label,fn] of Object.entries<(p:Proof)=>unknown>({
 shell:p=>p.reserve('Bash',{}),
 unknown:p=>p.reserve('Agent',input('custom')),
 extra:p=>p.reserve('Agent',{...input('units'),isolation:'worktree'}),
 background:p=>p.reserve('Agent',{...input('units'),run_in_background:true}),
 depth:p=>p.reserve('Agent',input('units'),'child'),
 orphan:p=>p.reserve('Agent',input('checksum')),
 order:p=>p.reserve('Agent',input('audit')),
 timeout:p=>p.admit(p.deadline),
 unreserved:p=>p.start('units','x'),
 incomplete:p=>p.validate(expected),
 invalid:()=>schema.parse({...expected,check:69}),
 schema:()=>schema.parse({...expected,extra:1}),
 concurrency:()=>initial().reserve('Agent',input('audit')),
 duplicate:()=>initial().start('units','units'),
 mismatch:()=>initial().stop('units','other','11'),
 output:()=>initial().stop('units','units','10'),
 excess:p=>p.charge(1.31,2),
 turns:p=>p.charge(.1,9),
 missing:p=>p.charge(NaN,1),
 reset:()=>ready().charge(.1,1),
 budget:p=>{p.cost=1.8;p.admit()},
 invocations:p=>{p.admit();p.admit()},
 replay:()=>{const q=ready();q.admit();q.reserve('Agent',input('units'))}
})) test('deny '+label,()=>{const p=new Proof();p.admit();assert.throws(()=>fn(p))})
