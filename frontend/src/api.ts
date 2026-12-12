export type Joint={id:string;x:number;y:number};
export type Family='warren'|'pratt'|'howe'|'gable'|'polygonal'|'crossing'|'diamond'|'k_braced'|'cantilever'|'overhang'|'inverted'|'bowstring'|'hybrid'|'irregular';
export type ProblemType='reactions'|'joints'|'sections'|'zero_force'|'mixed';
export type Problem={name:string;joints:Joint[];members:{id:string;start:string;end:string}[];supports:{joint:string;kind:'pin'|'roller'|'rocker';surface_deg?:number}[];loads:{joint:string;fx:number;fy:number}[];non_joint_crossings?:string[][]};
export type StepEquation={joint?:string;axis:'x'|'y'|'moment';terms:{unknown:string;coefficient:number}[];rhs:number};
export type Section={joint_ids:string[];member_ids:string[];pivot_joint:string};
export type Step={joint?:string;title:string;detail:string;values?:Record<string,number>;equations?:StepEquation[];members?:{member:string;fx_coefficient:number;fy_coefficient:number;force:number;moment_coefficient?:number}[];section?:Section;show_reactions?:boolean};
export type Solution={member_forces:Record<string,number>;reactions:Record<string,number>;force_type:Record<string,'tension'|'compression'|'zero'>;steps:Step[];checks:Record<string,number>;method:'joints'|'sections'};
export type ProblemResponse={geometry_key?:string;problem_id:string;problem:Problem;seed:number;difficulty:'easy'|'medium'|'hard';family:Family;problem_type:ProblemType;target_members?:string[]|null};

export function memberName(problem:Problem, id:string):string{
 const member=problem.members.find(candidate=>candidate.id===id);
 return member?`${member.start}${member.end}`:id;
}

export function displayUnknown(problem:Problem, unknown:string):string{
 return problem.members.some(member=>member.id===unknown)?memberName(problem,unknown):unknown;
}

const API_BASE_URL=import.meta.env.VITE_API_URL?.replace(/\/$/,'')??'http://localhost:8000';

async function request<T>(path:string):Promise<T>{
 const response=await fetch(`${API_BASE_URL}${path}`);
 if(!response.ok){
  let message=`Request failed (${response.status}).`;
  try{const body=await response.json();if(typeof body.detail==='string')message=body.detail}catch{/* Use the status fallback for non-JSON error responses. */}
  throw new Error(message);
 }
 return response.json() as Promise<T>;
}

export async function fetchProblem(difficulty:ProblemResponse['difficulty'],family:Family|'random',problemType:ProblemType,seed?:number,version="v2"):Promise<ProblemResponse>{
 const params=new URLSearchParams({version,difficulty,problem_type:problemType});if(seed!==undefined)params.set("seed",String(seed));if(family!=='random')params.set('family',family);
 const result=await request<ProblemResponse>(`/api/problem?${params.toString()}`);
 const p=result?.problem;
 if(!p || !Array.isArray(p.joints) || !p.joints.length || !Array.isArray(p.members) ||
    !Array.isArray(p.supports) || !Array.isArray(p.loads) || typeof result.problem_id!=='string')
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
 const params=new URLSearchParams({version:problem.problem_id.split(".")[0],difficulty:problem.difficulty,family:problem.family,problem_type:problem.problem_type,method});
 const result=await request<{solution:Solution}>(`/api/problem/${problem.seed}/solution?${params.toString()}`);
 const solution=result?.solution;
 if(!solution || !Array.isArray(solution.steps) || !solution.reactions || !solution.member_forces || !solution.force_type)
   throw new Error('The worked solution is incomplete. Try again.');
 return solution;
}
