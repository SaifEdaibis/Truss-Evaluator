export type Joint={id:string;x:number;y:number};
export type Family='warren'|'pratt'|'howe'|'gable'|'polygonal'|'crossing'|'diamond'|'k_braced'|'cantilever'|'overhang'|'inverted'|'bowstring'|'hybrid'|'irregular';
export type ProblemType='reactions'|'joints'|'sections'|'zero_force'|'mixed'|'transfer'|'materials'|'inverse';
export type Beam={left:string;right:string;span:number;udl:number;point:number;station:number};
export type SectionSketch={kind:string;variable:string;width:number;depth:number;flange:number;size:number|null};
export type Exam={title:string;intro:string;parts:string[];objective:string;fingerprint:string;beam:Beam|null;section:SectionSketch|null;unknown_load:boolean};
export type Problem={name:string;joints:Joint[];members:{id:string;start:string;end:string}[];supports:{joint:string;kind:'pin'|'roller'|'rocker';surface_deg?:number}[];loads:{joint:string;fx:number;fy:number}[];non_joint_crossings?:string[][]};
export type StepEquation={joint?:string;axis:'x'|'y'|'moment';terms:{unknown:string;coefficient:number}[];rhs:number};
export type Section={joint_ids:string[];member_ids:string[];pivot_joint:string};
export type BodyForce={symbol:string;joint:string;kind:'applied'|'member'|'reaction';ux:number;uy:number;known_kN:number|null;delta:[number,number]|null};
export type Balance={rhs:number;axis:'x'|'y'|'normal'|'moment';pivot:string|null;direction:[number,number]|null;terms:{symbol:string;coefficient:number;offset:[number,number]|null}[]};
export type FreeBody={kind:'global'|'joint'|'section'|'hinge';joints:string[];forces:BodyForce[];balances:Balance[]};
export type Step={bodies:FreeBody[];algebra:string[];joint?:string;title:string;detail:string;values?:Record<string,number>;equations?:StepEquation[];members?:{member:string;fx_coefficient:number;fy_coefficient:number;force:number;moment_coefficient?:number}[];section?:Section;show_reactions?:boolean};
type AxialAnswer={member:string;size_mm:number;stress_mpa:number;strain:number;delta_mm:number;design:null|{governing:string;required_mm2:number}};
export type Solution={strategy:string;requested_answers:Record<string,string|number>;axial_result?:AxialAnswer|null;applied_loads?:Problem['loads'];member_forces:Record<string,number>;reactions:Record<string,number>;force_type:Record<string,'tension'|'compression'|'zero'>;steps:Step[];checks:Record<string,number>;method:'joints'|'sections'};
export type AnswerField={key:string;label:string;unit:string;kind:'number'|'classification'|'members'};
export type ProblemResponse={answer_fields:AnswerField[];exam?:Exam;geometry_key?:string;problem_id:string;problem:Problem;seed:number;difficulty:'easy'|'medium'|'hard';family:Family|'portal'|'tower';problem_type:ProblemType;target_members?:string[]|null};

export function memberName(problem:Problem, id:string):string{
 const member=problem.members.find(candidate=>candidate.id===id);
 return member?`${member.start}${member.end}`:id;
}

export function displayUnknown(problem:Problem, unknown:string):string{
 return problem.members.some(member=>member.id===unknown)?memberName(problem,unknown):unknown;
}

const API_BASE_URL=import.meta.env.VITE_API_URL?.replace(/\/$/,'')??'http://localhost:8000';

export async function request<T>(path:string,init?:RequestInit):Promise<T>{
 const response=await fetch(`${API_BASE_URL}${path}`,init);
 if(!response.ok){
  let message=`Request failed (${response.status}).`;
  try{const body=await response.json();if(typeof body.detail==='string')message=body.detail}catch{/* Use the status fallback for non-JSON error responses. */}
  throw new Error(message);
 }
 return response.json() as Promise<T>;
}

export async function fetchProblem(difficulty:ProblemResponse['difficulty'],family:Family|'random',problemType:ProblemType,seed?:number,version="v2",concept=""):Promise<ProblemResponse>{
 const params=new URLSearchParams(version==='v3'?{difficulty,category:problemType}:{version,difficulty,problem_type:problemType});
 if(concept && version==="v3")params.set("concept",concept);
 if(seed!==undefined)params.set("seed",String(seed));
 if(version!=='v3'&&family!=='random')params.set('family',family);
 const result=await request<ProblemResponse>(`${version==='v3'?'/api/v3/exam':'/api/problem'}?${params.toString()}`);
 const p=result?.problem;
 if(!p || !Array.isArray(p.joints) || !p.joints.length || !Array.isArray(p.members) ||
    !Array.isArray(p.supports) || !Array.isArray(p.loads) || typeof result.problem_id!=='string'||
    !Array.isArray(result.answer_fields)||!result.answer_fields.length||result.answer_fields.some(f=>!f||typeof f.key!=='string'||typeof f.label!=='string'||typeof f.unit!=='string'||!['number','members','classification'].includes(f.kind)))
   throw new Error('The API returned an incomplete problem. Generate another problem.');
 const ids=new Set(p.joints.map(j=>j.id));
 if(p.joints.some(j=>!Number.isFinite(j.x)||!Number.isFinite(j.y)) ||
    p.members.some(m=>!ids.has(m.start)||!ids.has(m.end)) ||
    p.supports.some(s=>!ids.has(s.joint)||!['pin','rocker','roller'].includes(s.kind)||
      (s.surface_deg!=null&&!Number.isFinite(s.surface_deg))) ||
    p.loads.some(l=>!ids.has(l.joint)||!Number.isFinite(l.fx)||!Number.isFinite(l.fy)||(l.fx===0)===(l.fy===0)))
   throw new Error('The API returned invalid geometry or loads.');
 return result;
}

export async function fetchSolution(problem:ProblemResponse,method:'joints'|'sections'):Promise<Solution>{
 const params=new URLSearchParams(problem.exam?{difficulty:problem.difficulty,category:problem.problem_type}:
    {version:problem.problem_id.split(".")[0],difficulty:problem.difficulty,family:problem.family,problem_type:problem.problem_type,method});
 const prefix=problem.exam?'/api/v3/exam':'/api/problem';
 const result=await request<{solution:Solution}>(`${prefix}/${problem.seed}/solution?${params.toString()}`);
 const solution=result?.solution;
 if(!solution || !Array.isArray(solution.steps) || solution.steps.some(s=>!Array.isArray(s.bodies)||!Array.isArray(s.algebra)) || !solution.reactions || !solution.member_forces || !solution.force_type ||
    !solution.requested_answers || problem.answer_fields.some(f=>{
     const value=solution.requested_answers[f.key];
     return f.kind==='number'?!Number.isFinite(value):typeof value!=='string';
    }))
   throw new Error('The worked solution is incomplete. Try again.');
 return solution;
}
export const getConcepts=(difficulty:string,category:string)=>request<string[]>('/api/concepts?'+new URLSearchParams({difficulty,category}));
export async function checkFields(id:string,answers:Record<string,string>){
 const result=await request<{correct:Record<string,boolean>}>('/api/check/'+encodeURIComponent(id),{
  method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({answers})
 });
 if(!result?.correct||Object.keys(result.correct).length!==Object.keys(answers).length||
    Object.keys(answers).some(k=>typeof result.correct[k]!=='boolean')){
  throw new Error('The answer check was incomplete. Please try again.');
 }
 return result;
}
export function replay(id:string){
 const parts=id.split('.'),[v,raw,d]=parts;
 const legacy=v==='v1'||v==='v2';
 if(!(legacy?parts.length===5:v==='v3'&&parts.length===4)||!/^\d{1,10}$/.test(raw)||+raw>=2**32||!['easy','medium','hard'].includes(d))throw Error('Unsupported problem identifier. Generate a new question to continue.');
 return fetchProblem(d as ProblemResponse['difficulty'],legacy?parts[3] as Family:'random',parts[parts.length-1] as ProblemType,+raw,v);
}
