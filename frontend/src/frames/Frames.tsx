import {useEffect,useRef,useState} from 'react';
import {PracticeHeader} from '../components/PracticeHeader';
import {FrameFigure} from './FrameFigure';
import {frameLesson,frameProblem,type Frame,type Level,type Question,type Lesson} from './api';

function describeLoad(l:Frame['loads'][number]){
  if(l.kind==='couple')return `${Math.abs(l.value)} kN·m ${l.value>0?'counterclockwise':'clockwise'} at ${l.at} on ${l.body}`;
  const direction=l.axis==='x'?(l.value>0?'right':'left'):(l.value>0?'up':'down');
  return l.kind==='udl'?`${Math.abs(l.value)} kN/m ${direction} from ${l.at} to ${l.end} on ${l.body}`:
    `${Math.abs(l.value)} kN ${direction} at ${l.at} on ${l.body}`;
}

function Derivation({q,l}:{q:Question;l:Lesson}){
  const drawn=new Set<string>();
  const figure=(scope:string)=>{
    if(drawn.has(scope))return null;
    drawn.add(scope);
    return <FrameFigure frame={q.frame} actions={l.actions} scope={scope}/>;
  };
  return <section className="sheet frame-lesson" aria-label="Worked solution">
    <div className="section-head"><h2>Worked solution</h2></div>
    <div className="frame-steps"><h3>Free-body assumptions</h3>
      <p>Take right, up and counterclockwise as positive. Reaction arrows show the assumed positive directions. A negative value reverses the corresponding arrow. Calculations retain full precision between steps.</p>
      <ul>{l.notes.map(note=><li key={note}>{note}</li>)}</ul>
      {l.steps.map((step,i)=><section key={i} className="frame-balance">
        <h3>{i+1}. {step.scope==='Whole frame'?'Balance the whole frame':'Isolate '+step.scope}</h3>
        {figure(step.scope)}
        {step.lines.map((line,j)=><p key={j} className="frame-equation">{line}</p>)}
      </section>)}
      {Object.keys(q.frame.bodies).filter(b=>!drawn.has(b)).map(b=><div key={b}>{figure(b)}</div>)}
      <h3>Whole-frame equilibrium</h3><p>The internal hinge forces cancel in these three balances.</p>{figure('Whole frame')}
      {l.global_check.map(line=><p className="frame-equation" key={line}>{line}</p>)}
      <h3>Requested results</h3><ol className="frame-results">{l.answers.map(a=><li key={a}>{a}</li>)}</ol>
    </div>
  </section>;
}

export function Frames(){
  const [level,setLevel]=useState<Level>('easy'),[problem,setProblem]=useState<Question|null>(null);
  const [worked,setWorked]=useState<Lesson|null>(null),[show,setShow]=useState(false);
  const [busy,setBusy]=useState(false),[error,setError]=useState('');
  const recent=useRef<string[]>([]),serial=useRef(0);
  async function open(id?:string){
    const request=++serial.current;
    setBusy(true);setError('');
    try{
      let q=await frameProblem(level,id);
      for(let i=0;!id&&i<4&&(q.family===problem?.family||recent.current.includes(q.fingerprint));i++)
        q=await frameProblem(level);
      if(request!==serial.current)return;
      recent.current=[...recent.current.slice(-5),q.fingerprint];
      setProblem(q);setLevel(q.difficulty);setWorked(null);setShow(false);
      const url=new URL(location.href);url.search='';url.searchParams.set('problem',q.problem_id);
      history.replaceState(null,'',url);
    }catch(e){if(request===serial.current)setError(e instanceof Error?e.message:'Could not generate the frame.')}
    finally{if(request===serial.current)setBusy(false)}
  }
  useEffect(()=>{
    void open(new URLSearchParams(location.search).get('problem')??undefined);
    return ()=>{serial.current++};
  },[]);
  async function reveal(){
    if(!problem||busy)return;
    if(show||worked){setShow(!show);return}
    const request=++serial.current;
    setBusy(true);setError('');
    try{
      const result=await frameLesson(problem.problem_id);
      if(request===serial.current){setWorked(result);setShow(true)}
    }catch(e){if(request===serial.current)setError(e instanceof Error?e.message:'Could not load the solution.')}
    finally{if(request===serial.current)setBusy(false)}
  }
  return <><PracticeHeader section="frames"/><main className="desk frame-desk">
    <div className="question-head"><div className="crumb">Practice workspace <span>/</span> Frames</div>
      <div className="title-line"><h1>{problem?.title??'Frame practice'}</h1>{problem&&<span className="difficulty">{problem.difficulty}</span>}</div>
    </div>
    <div className="frame-controls">
      <label>Difficulty <select aria-label="Difficulty" value={level} disabled={busy} onChange={e=>setLevel(e.target.value as Level)}>
        <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option></select></label>
      <button className="primary" disabled={busy} onClick={()=>void open()}>Generate Problem</button>
      {problem&&<a className="question-id" href={'?problem='+problem.problem_id}>{problem.problem_id}</a>}
    </div>
    {error&&<p role="alert">{error}</p>}
    {problem?<><section className="sheet frame-question"><div className="section-head"><h2>Problem</h2></div>
      <div className="frame-prompt"><ol>{problem.questions.map(q=><li key={q}>{q}</li>)}</ol>
        <p>Rigid members {Object.keys(problem.frame.bodies).join(', ')}. Internal {problem.frame.pins.length===1?'pin':'pins'} at {problem.frame.pins.map(p=>p.at).join(', ')}.</p>
        <p>{problem.frame.supports.map(s=>s.kind[0].toUpperCase()+s.kind.slice(1)+' at '+s.joint).join(' · ')}</p>
      </div><FrameFigure key={problem.problem_id} frame={problem.frame}/>
      <ul className="frame-loads" aria-label="Applied loads">{problem.frame.loads.map((l,i)=><li key={i}>{describeLoad(l)}</li>)}</ul>
    </section>
    <button className="frame-reveal" disabled={busy} aria-expanded={show} onClick={()=>void reveal()}>{show?'Hide Solution':'Show Solution'}</button>
    {show&&worked&&<Derivation q={problem} l={worked}/>}</>:!error&&<p role="status">Loading frame…</p>}
  </main></>;
}
