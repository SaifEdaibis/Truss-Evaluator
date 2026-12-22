import React from 'react';
import {displayUnknown,memberName,type ProblemResponse,type Solution} from '../api';
import {BalanceLesson} from './BalanceLesson';
import {fmt} from './FreeBodyFigure';
import {BeamFigure,SectionFigure} from './ExamFigures';
export class DisplayBoundary extends React.Component<React.PropsWithChildren, {failed:boolean}> {
 state={failed:false};
 static getDerivedStateFromError(){return {failed:true}}
 render(){return this.state.failed
   ? <p role="alert">This diagram or solution could not be displayed. Generate another problem.</p>
   : this.props.children}
}

export function WorkedSolution({data,solution,active,change}:{data:ProblemResponse;solution:Solution;active:number;change:(n:number)=>void}){
  const [all,setAll]=React.useState(false);
  const select=(i:number)=>{setAll(false);change(i)};
  return <section className="panel solution">
    <div className="eyebrow muted">WORKED SOLUTION · {(data.exam?.objective??data.problem_type).toUpperCase()}</div>
    <h2>Equilibrium, step by step</h2><p className="lesson-strategy">{solution.strategy}</p>
    <nav className="step-nav"><button disabled={active<=0} onClick={()=>select(active-1)}>Previous step</button>
      <span>{active<0?'Choose a step':'Step '+(active+1)+' of '+solution.steps.length}</span>
      <button disabled={active===solution.steps.length-1} onClick={()=>select(active+1)}>Next step</button>
      <button aria-pressed={all} onClick={()=>setAll(!all)}>{all?'Single step':'Expand all'}</button></nav>
    <details className="answer-summary"><summary>Final answer summary</summary><table className="requested-results">
      <thead><tr><th>Requested quantity</th><th>Result</th></tr></thead><tbody>
      {data.answer_fields.map(field=><tr key={field.key}><th scope="row">{field.label}</th><td>
        {typeof solution.requested_answers[field.key]==='number'?fmt(Number(solution.requested_answers[field.key])):solution.requested_answers[field.key]} {field.unit}
      </td></tr>)}</tbody></table>{solution.axial_result?.design&&<p>Governing tensile member {memberName(data.problem,solution.axial_result.design.governing)}.</p>}</details>
    {solution.steps.map((s,i)=>{
      const open=all||i===active;
      const values={...Object.fromEntries((s.members??[]).map(m=>[m.member,m.force])),...s.values};
      return <details className="step" key={i} open={open}><summary onClick={e=>{e.preventDefault();select(i===active?-1:i)}}>
        <span className="step-no">{String(i+1).padStart(2,'0')}</span><span className="step-title">{s.title}</span></summary>
        {open&&<div className="step-body"><p>{s.detail}</p>
          {data.exam?.beam&&s.title==='Beam equilibrium and transfer'&&<BeamFigure beam={data.exam.beam}/>}
          {data.exam?.section&&(/section sizing|deformation|design|sizing/i).test(s.title)&&<SectionFigure section={data.exam.section}/>}
          <BalanceLesson problem={data.problem} step={s}/>
          {Object.keys(values).length>0&&<ul className="lesson-results">{Object.entries(values).map(([k,v])=>{
            const type=solution.force_type[k],name=displayUnknown(data.problem,k);
            return <li key={k}><b>{name}</b> = {fmt(v)} kN. {type==='compression'?'Compression. The actual member force acts toward the isolated joint.':type==='tension'?'Tension. The member pulls along the assumed arrow.':type==='zero'?'Zero axial force for this loading.':Math.abs(v)<1e-9?'No reaction in this direction.':v<0?'The reaction acts opposite the assumed arrow.':'The reaction acts along the assumed arrow.'}</li>;
          })}</ul>}</div>}</details>;
    })}
  </section>;
}
