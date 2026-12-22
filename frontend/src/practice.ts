import type {ProblemResponse} from './api';

export type Mark={kind:'force'|'reaction'|'section'|'text';x:number;y:number;endX:number;endY:number;label:string};
export type Attempt={id:string;key:string;started:number;done:number;deadline:number;ended:number;duration:number;
 answers:Record<string,string>;checks:Record<string,boolean>;first:Record<string,boolean>;notes:string;marks:Mark[];
 everCorrect:Record<string,boolean>;independent:boolean|null;
 hints:number;revealed:boolean;concept:string;star:boolean;report:string;goal:string};
export type Store={version:2;active:string;attempts:Attempt[];theme:'light'|'dark';panels:string[]};
const storageKey='truss.practice.v1';
const initial=():Store=>({version:2,active:'',attempts:[],panels:[],theme:matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'});
export function createAttempt(p:ProblemResponse,goal=''):Attempt{
 return {id:p.problem_id,key:crypto.randomUUID(),started:Date.now(),done:0,deadline:0,ended:0,duration:0,answers:{},checks:{},first:{},notes:'',marks:[],
 everCorrect:{},independent:null,hints:0,revealed:false,concept:p.exam?.objective??p.problem_type,star:false,report:'',goal};
}
export function loadStore():Store{
 const base=initial();
 try{
  const raw=localStorage.getItem(storageKey);
  if(!raw)return base;
  const s=JSON.parse(raw);
  if(![1,2].includes(s?.version)||!Array.isArray(s.attempts))return base;
  const dict=(v:unknown,t:string)=>v!==null&&typeof v==='object'&&!Array.isArray(v)&&Object.values(v).every(x=>typeof x===t);
  const attempts=s.attempts.filter((a:Attempt)=>a&&typeof a.id==='string'&&typeof a.key==='string'&&typeof a.notes==='string'&&typeof a.concept==='string'
   &&[a.started,a.done,a.deadline,a.ended,a.hints].every(Number.isFinite)&&dict(a.answers,'string')&&dict(a.checks,'boolean')&&dict(a.first,'boolean')
   &&typeof a.revealed==='boolean'&&typeof a.star==='boolean'&&typeof a.report==='string'&&typeof a.goal==='string'&&Number.isFinite(a.duration)
   &&Array.isArray(a.marks)&&a.marks.every(m=>m&&['text','section','reaction','force'].includes(m.kind)&&[m.x,m.y,m.endX,m.endY].every(Number.isFinite)&&typeof m.label==='string'));
  const migrated:Attempt[]=attempts.map((a:Attempt)=>{
   if(s.version===2&&dict(a.everCorrect,'boolean')&&(a.independent===null||typeof a.independent==='boolean'))return a;
   // Legacy records did not timestamp assistance or keep intermediate checks.
   const everCorrect=Object.fromEntries(Object.keys(a.first).map(k=>[k,!!(a.done||a.first[k]||a.checks[k])]));
   return {...a,everCorrect,independent:a.done&&!a.hints&&!a.revealed?true:null};
  });
  return {...base,attempts:migrated,active:String(s.active??''),panels:Array.isArray(s.panels)?s.panels.filter((p:unknown)=>typeof p==='string'):[],theme:s.theme==='dark'?'dark':'light'};
 }catch{return base}
}
export function saveStore(s:Store){try{localStorage.setItem(storageKey,JSON.stringify(s));return true}catch{return false}}
export function activate(s:Store,p:ProblemResponse,retry=false,key?:string,goal=''):Store{
 let a=retry?undefined:s.attempts.find(x=>x.id===p.problem_id&&(!key||x.key===key));
 if(!a)a=createAttempt(p,goal);
 const others=s.attempts.filter(x=>x.key!==a.key);
 return {...s,active:a.key,attempts:[a,...others.filter((x,i)=>i<99||x.star)]};
}
export const validEntry=(kind:string,v:string)=>kind==='classification'?['tension','compression','zero'].includes(v):
 kind==='members'?/^[a-z]{2}(?:[,;\s]+[a-z]{2})*$/i.test(v.trim()):/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(v.trim())&&Number.isFinite(Number(v));

/** Capture assistance at first completion. Reviewing solutions later cannot change it. */
export function recordCheck(a:Attempt,correct:Record<string,boolean>,keys:string[],at:number):Partial<Attempt>{
 const checks={...a.checks,...correct};
 const first={...correct,...a.first};
 const everCorrect={...a.everCorrect};
 for(const [k,ok] of Object.entries(correct))everCorrect[k]=everCorrect[k]||ok;
 const finished=keys.every(k=>checks[k]);
 return {checks,first,everCorrect,done:a.done||(finished?at:0),
  independent:!a.done&&finished?!a.hints&&!a.revealed:a.independent,
  ended:a.ended||(finished&&a.deadline?at:0)};
}
