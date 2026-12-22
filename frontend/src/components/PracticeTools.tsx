import React from 'react';
import type {Attempt} from '../practice';
import type {ProblemResponse} from '../api';

export const conceptNames:Record<string,string>={balance:'Conventional reactions',wall:'Wall supports',incline:'Inclined support',hinge:'Internal hinge',joint:'Joint equilibrium','equal loads':'Repeated loads',crossing:'Unconnected crossings',cut:'Strategic section','two cuts':'Successive sections','local zero':'Local zero-force rules','successive zero':'Sequential elimination',elastic:'Axial deformation',size:'Discrete sizing','shared size':'Common section design',beam:'Beam load transfer','beam and sizing':'Load transfer and sizing','inverse reaction':'Inverse reaction','inverse member':'Inverse member force'};
export function hints(p:ProblemResponse){
 const k=p.exam?.objective??p.problem_type, pin=p.problem.supports.find(s=>s.kind==='pin')?.joint;
 if(p.exam?.beam)return ['Isolate the beam before the truss.',p.exam.beam.udl?'Replace the uniform load by its resultant at the loaded span midpoint.':'Use the point load’s distance from the left seat as its moment arm.','Take moments about the left beam seat, then reverse the bearing reactions on the truss.'];
 if(p.exam?.unknown_load)return ['Use the linearity of equilibrium.','Apply a trial load of 1 kN along the arrow.','Divide the specified signed response by its signed unit-load response.'];
 if(k==='hinge')return ['Use the internal pin as well as overall equilibrium.','Draw a free body of one side of the portal.','Taking moments about the hinge eliminates both internal hinge components.'];
 if(k.includes('zero'))return ['Look for unloaded joints without support reactions.','Check for two noncollinear bars or a third bar meeting two collinear bars.','Remove established zero forces from the adjacent joints and repeat.'];
 if(['cut','two cuts','sections'].includes(k))return ['Choose a free body containing one end of the requested member.','Seek a cut exposing at most three independent unknown forces.','Take moments about the intersection of two unknown lines of action when they meet.'];
 if(p.exam?.section)return ['Find the requested axial force before evaluating its section.','Use N and mm with stress and elastic modulus in MPa.',p.exam.section.size===null?'Check both the selected discrete size and its predecessor.':'Use the actual joint separation for the member length in NL/(AE).'];
 return ['Draw the external free body and show each independent reaction.', 'Take moments about pin '+pin+' to eliminate both pin components.', ['balance','wall','incline','reactions'].includes(k)?'Resolve the remaining forces along x and y. A roller reaction acts normal to its surface.':'Choose a joint with no more than two unknown axial forces and assume tension initially.'];
}
export function Stats({attempts}:{attempts:Attempt[]}){
 const checked=attempts.filter(a=>Object.keys(a.first).length),completed=attempts.filter(a=>a.done);
 const rate=(as:Attempt[],key:'first'|'everCorrect')=>{const all=as.flatMap(a=>Object.values(a[key]));return all.length?Math.round(100*all.filter(Boolean).length/all.length)+'%':'—'};
 const timed=attempts.filter(a=>a.deadline&&(a.ended||a.deadline<=Date.now()));
 const keys=(fn:(a:Attempt)=>string)=>Array.from(new Set(checked.map(fn))).map(k=>{const group=checked.filter(a=>fn(a)===k);return <tr key={k}><th>{conceptNames[k]??k}</th><td>{group.length}</td><td>{rate(group,'first')}</td><td>{rate(group,'everCorrect')}</td></tr>});
 return <><p>{checked.length} attempted · {completed.length} completed · {completed.filter(a=>a.independent===true).length} independently completed</p>
 <p>First check {rate(checked,'first')} · Eventually correct {rate(checked,'everCorrect')}. Each checked component counts once. Time is elapsed wall time.</p>
 <p>{attempts.reduce((n,a)=>n+a.hints,0)} hints used · {attempts.filter(a=>a.revealed).length} solutions revealed · Average completion {completed.length?Math.round(completed.reduce((n,a)=>n+(a.done-a.started),0)/completed.length/1000)+' s':'—'} · {timed.filter(a=>a.done&&a.done<=a.deadline).length} of {timed.length} finished timed attempts solved within the limit</p>
 {checked.length>0&&<table><thead><tr><th>Practice breakdown</th><th>Attempts</th><th>First</th><th>Eventually correct</th></tr></thead><tbody>{keys(a=>a.id.split('.')[2])}{keys(a=>a.id.split('.').slice(-1)[0])}{keys(a=>a.concept)}</tbody></table>}</>
}
