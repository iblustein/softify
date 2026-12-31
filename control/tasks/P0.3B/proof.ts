import assert from 'node:assert/strict'
import { z } from 'zod'

export const revision = '236269776602c00f77032837d73b5e7590bde1f8'
export const model = 'claude-haiku-4-5-20251001'
export const expected = {units: 11, revenue: 57, check: 68}
export const schema = z.strictObject({units:z.literal(11), revenue:z.literal(57), check:z.literal(68)})
export const roles = ['units','revenue','audit','checksum'] as const
type Role = typeof roles[number]
export const fixture = 'Sales lines (quantity, unit price): (5,3),(6,7).'
const contract=(role:Role)=>' Return only compact JSON {"role":"'+role+'","value":N} replacing N with your integer. Use bare JSON without Markdown, whitespace or commentary.'
export const prompts = {
  units: fixture+' Calculate total quantity.'+contract('units'),
  revenue: fixture+' Calculate total sales value.'+contract('revenue'),
  audit: 'Call checksum once via Agent with subagent_type="checksum" in the foreground to sum 11 and 57. Never omit the target or use a default. Use its value.'+contract('audit'),
  checksum: 'Sum 11 and 57.'+contract('checksum')
}
// Only the observed LF wrapper is permitted. Never trim or search for substrings.
const opening='```json\n'
const closing='\n```'
export function unframe(raw:string){
  assert(Buffer.byteLength(raw,'utf8')<=92)
  const payload=raw.startsWith(opening) && raw.endsWith(closing)
    ? raw.slice(opening.length,-closing.length) : raw
  assert(payload.length<=80)
  return payload
}
export function decode(role:Role,message:string){
  const raw=unframe(message)
  const data=z.strictObject({role:z.literal(role),value:z.number().int().nonnegative()}).parse(JSON.parse(raw))
  assert(raw===JSON.stringify(data))
  return data.value
}
export class Proof {
  active = new Map<Role,string>()
  done = new Map<Role,number>()
  ids = new Set<string>()
  overlap = false
  calls = 0
  cost = 0
  deadline = Date.now()+900000
  final = false
  admit(now=Date.now()){
    assert(now<this.deadline && !this.final && this.calls<2 && this.cost+1.3<=2.8)
    this.calls++
  }
  charge(total:number,turns:number){
    assert(Number.isFinite(total) && total>this.cost && total<=this.cost+1.3 && total<3)
    assert(Number.isInteger(turns) && turns>=1 && turns<=8)
    this.cost=total
  }
  reserve(tool:string,input:unknown,parent?:string){
    assert(this.calls===1 && Date.now()<this.deadline && tool==='Agent')
    const data=z.strictObject({subagent_type:z.enum(roles),description:z.string().max(200),prompt:z.string().max(1000),run_in_background:z.literal(false).optional()}).parse(input)
    const r=data.subagent_type
    assert(!this.active.has(r) && !this.done.has(r) && this.active.size<2)
    if(r==='checksum') assert(parent && parent===this.active.get('audit'))
    else assert(!parent)
    if(r==='audit') assert(this.done.has('units') && this.done.has('revenue'))
    this.active.set(r,'')
    return {...data,prompt:prompts[r]}
  }
  start(role:string,id:string){
    const r=z.enum(roles).parse(role)
    assert(Date.now()<this.deadline && this.active.get(r)==='' && id && !this.ids.has(id))
    this.ids.add(id)
    this.active.set(r,id)
    if(this.active.get('units') && this.active.get('revenue')) this.overlap=true
  }
  stop(role:string,id:string,value?:string){
    const r=z.enum(roles).parse(role)
    assert(id && this.active.get(r)===id)
    const want=r==='units'||r==='revenue'?expected[r]:expected.check
    if(r==='audit') assert(this.done.get('checksum')===want)
    assert(this.overlap && Date.now()<this.deadline && value)
    const actual=decode(r,value)
    assert(actual===want)
    this.active.delete(r)
    this.done.set(r,actual)
  }
  validate(x:unknown){
    assert(Date.now()<this.deadline && this.overlap && this.active.size===0 && this.ids.size===4 && this.done.size===4 && !this.final)
    const a=schema.parse(x)
    assert(a.units===this.done.get('units') && a.revenue===this.done.get('revenue') && a.check===this.done.get('audit'))
    return a
  }
  finish(x:unknown){
    assert(this.calls===2 && this.cost>0)
    this.validate(x)
    this.final=true
  }
}
