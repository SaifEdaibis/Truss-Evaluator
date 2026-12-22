import {useState} from 'react';
import {type Balance,type FreeBody,type Problem,type Step} from '../api';
import {FreeBodyFigure,fmt,symbol} from './FreeBodyFigure';

function axisName(eq:Balance){
  return eq.axis==='moment'?'ΣM about '+eq.pivot:eq.axis==='normal'?'ΣF perpendicular to the chord':'ΣF'+eq.axis;
}
function sum(parts:{c:number;s:string}[]){
  return parts.filter(p=>Math.abs(p.c)>1e-10).map((p,i)=>(p.c<0?' − ':i?' + ':'')+
    (Math.abs(Math.abs(p.c)-1)<1e-10?'':fmt(Math.abs(p.c))+'·')+p.s).join('').trim()||'0';
}

function EquationPanel({p,b,eq,focus,setFocus}:{p:Problem;b:FreeBody;eq:Balance;focus:string|null;setFocus:(s:string|null)=>void}){
  const moment=eq.axis==='moment',unit=moment?'kN·m':'kN';
  const rows=b.forces.map((f,i)=>({f,term:eq.terms[i],name:symbol(p,f)}));
  const terms=rows.map(({term,name})=>({c:term.coefficient,s:name}));
  const substituted=rows.map(({term,name,f})=>({c:term.coefficient,s:f.known_kN===null?name:'('+fmt(f.known_kN)+')'}));
  const rhs=eq.rhs;
  const unknowns=terms.filter((_,i)=>rows[i].f.known_kN===null);
  const live=rows.filter(r=>r.f.known_kN===null && Math.abs(r.term.coefficient)>1e-10);
  const absent=rows.filter(r=>Math.abs(r.term.coefficient)<1e-10).map(r=>r.name);
  return <div className="lesson-equations">
    <h4>{axisName(eq)} = 0</h4>
    <p>{moment?'Counterclockwise moments are positive. Multiply each signed force by its signed perpendicular arm d = Δx·uᵧ − Δy·uₓ.':
      eq.axis==='normal'?'Project on the unit normal ('+eq.direction?.map(fmt).join(', ')+'). Forces parallel to the chord disappear.':
      'Project every force onto the global '+eq.axis+' axis, using its signed direction component.'}
      {absent.length>0&&' '+absent.join(', ')+(moment?' pass through the moment centre and contribute zero.':' contribute zero in this direction.')}</p>
    <p>{live.length===1?'This equation isolates '+live[0].name+'.':live.length===0?'The known forces balance in this direction. Use this equation as a check.':'This equation relates '+live.map(r=>r.name).join(', ')+'. Combine it with the other balances.'}</p>
    <div className="lesson-math"><div>{sum(terms)} = 0</div>
    {rows.some(r=>r.f.known_kN!==null&&Math.abs(r.term.coefficient)>1e-10)&&<div>{sum(substituted)} = 0</div>}
    <strong>{sum(unknowns)} = {fmt(rhs)} {unit}</strong></div>
    <details className="lesson-details"><summary>{moment?'Moment arms and force contributions':'Force directions and component calculations'}</summary>
      <p>{moment?'Select a force to trace its horizontal and vertical offsets from the centre.':'Member directions follow the line from the retained joint toward the other endpoint. Divide the signed rise and run by the member length.'}</p>
      <ul className="force-ledger">{rows.map(({f,name,term})=><li key={f.symbol}><button aria-pressed={focus===f.symbol} onClick={()=>setFocus(focus===f.symbol?null:f.symbol)}>{name}</button>
        <span>{f.kind==='applied'?'Applied load':f.kind==='reaction'?'Support reaction':'Axial force'} at {f.joint}. {f.known_kN===null?'Unknown':fmt(f.known_kN)+' kN'}.
        {f.delta&&' (Δx, Δy) = ('+f.delta.map(fmt).join(', ')+') m, L = '+fmt(Math.hypot(...f.delta))+' m. θ = atan2(Δy, Δx) = '+fmt(Math.atan2(f.delta[1],f.delta[0])*180/Math.PI)+'° from +x.'}
        {' u = ('+fmt(f.ux)+', '+fmt(f.uy)+'). '}
        {term.offset?'d = ('+fmt(term.offset[0])+')('+fmt(f.uy)+') − ('+fmt(term.offset[1])+')('+fmt(f.ux)+') = '+fmt(term.coefficient)+' m.':'Projection coefficient = '+fmt(term.coefficient)+'.'}
        {f.known_kN!==null&&' Contribution = '+fmt(term.coefficient*f.known_kN)+' '+unit+'.'}</span>
      </li>)}</ul>
    </details></div>;
}

export function BalanceLesson({problem,step}:{problem:Problem;step:Step}){
  const balances=step.bodies.flatMap(b=>b.balances.map(eq=>({b,eq})));
  const initial=balances.findIndex(({eq})=>eq.axis==='moment');
  const [index,setIndex]=useState(Math.max(0,initial));
  const [focus,setFocus]=useState<string|null>(null);
  if(!balances.length)return null;
  const {b,eq}=balances[index],section=b.kind==='section';
  const unknown=b.forces.filter(f=>f.known_kN===null);
  return <div className="balance-lesson"><p>{section?'This cut exposes '+b.forces.filter(f=>f.kind==='member').length+' bars. Keep '+b.joints.join(', ')+' ('+b.joints.length+' of '+problem.joints.length+' joints) and use only the loads and reactions on this side.':
    b.kind==='joint'&&!step.title.startsWith('Zero-force')?'Isolate joint '+b.joints[0]+'. '+unknown.length+' force magnitudes remain unknown here. The arrows for unknown members point outward, assuming tension.':''}</p>
    <nav className="balance-nav" aria-label="Select equilibrium equation">{balances.map(({b,eq},i)=><button key={i} aria-pressed={i===index} onClick={()=>{setIndex(i);setFocus(null)}}>({i+1}) {b.kind==='joint'?b.joints[0]+' · ':''}{axisName(eq)}</button>)}</nav>
    {section&&<details className="cut-map" open><summary>Locate the cut on the original truss</summary><FreeBodyFigure problem={problem} body={b} balance={eq} focus={null} overview/></details>}
    <div className={section?'section-diagram lesson-pair':'lesson-pair'}><FreeBodyFigure problem={problem} body={b} balance={eq} focus={focus}/>
    <EquationPanel key={index} p={problem} b={b} eq={eq} focus={focus} setFocus={setFocus}/></div>
    {step.algebra.length>0&&<details className="lesson-details" open><summary>Solve the numbered equations</summary><ol>{step.algebra.map((line,i)=><li key={i}>{line}</li>)}</ol></details>}
  </div>;
}
