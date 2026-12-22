import {request} from '../api';
export type Level = 'easy'|'medium'|'hard';
export type XY = [number,number];
export type Frame = {
  points:Record<string,XY>;
  bodies:Record<string,string[]>;
  supports:{joint:string;kind:'pin'|'roller'|'rocker'|'fixed';surface_deg:number}[];
  pins:{at:string;first:string;second:string}[];
  loads:{body:string;kind:'force'|'udl'|'couple';at:string;end:string|null;axis:'x'|'y'|'m';value:number}[];
};
export type Action = {body:string;point:XY;fx:number;fy:number;moment:number;unknown:string|null};
export type Question = {problem_id:string;difficulty:Level;title:string;frame:Frame;questions:string[];family:string;fingerprint:string};
export type Lesson = {problem_id:string;notes:string[];actions:Action[];steps:{scope:string;lines:string[]}[];answers:string[];global_check:string[]};

export function parseFrameId(id:string){
  const m = /^f1\.(0|[1-9]\d{0,9})\.(easy|medium|hard)$/.exec(id);
  if(!m || Number(m[1])>4294967295) throw Error('Invalid frame problem identifier.');
  return {seed:m[1],difficulty:m[2] as Level};
}

export async function frameProblem(level:Level,id?:string){
  const params = new URLSearchParams(id?parseFrameId(id):{difficulty:level});
  const q = await request<Question>('/api/f1/frames?'+params);
  const f=q?.frame;
  if(!f || !Object.keys(f.bodies??{}).length || !Object.keys(f.points??{}).length ||
    !Array.isArray(f.loads) || !Array.isArray(f.pins) || !Array.isArray(f.supports) ||
    !q.questions?.length || !q.fingerprint || (id && id!==q.problem_id)) throw Error('Incomplete frame question.');
  parseFrameId(q.problem_id);
  return q;
}

export async function frameLesson(id:string){
  const {seed,difficulty} = parseFrameId(id);
  const l = await request<Lesson>(`/api/f1/frames/${seed}/solution?difficulty=${difficulty}`);
  if(l?.problem_id!==id || !l.steps?.length || !l.answers?.length || !l.actions?.length ||
    !Array.isArray(l.notes) || !Array.isArray(l.global_check)) throw Error('Incomplete frame solution.');
  return l;
}
