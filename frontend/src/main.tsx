import React from 'react';
import { createRoot } from 'react-dom/client';
import { TrussDiagram } from './components/TrussDiagram';
import { displayUnknown, fetchProblem, fetchSolution, memberName, type Family, type ProblemResponse, type ProblemType, type Solution } from './api';
import './style.css';

class DisplayBoundary extends React.Component<React.PropsWithChildren, {failed:boolean}> {
 state={failed:false};
 static getDerivedStateFromError(){return {failed:true}}
 render(){return this.state.failed
   ? <p role="alert">This diagram or solution could not be displayed. Generate another problem.</p>
   : this.props.children}
}

function JointView({problem,joint,reactions}:{problem:ProblemResponse["problem"];joint:string;reactions:Solution["reactions"]}){
 const [open,setOpen]=React.useState(false);
 return <details onToggle={e=>setOpen(e.currentTarget.open)}><summary>Joint free-body diagram (tension assumed)</summary>
   {open&&<TrussDiagram problem={problem} joint={joint} reactions={reactions}/>}
 </details>;
}

function App(){
 const [difficulty,setDifficulty]=React.useState<ProblemResponse['difficulty']>('easy');const [family,setFamily]=React.useState<Family|'random'>('random');const [problemType,setProblemType]=React.useState<ProblemType>('joints');const [data,setData]=React.useState<ProblemResponse|null>(null);const [solution,setSolution]=React.useState<Solution|null>(null);const [show,setShow]=React.useState(false);const [hint,setHint]=React.useState(false);const [loading,setLoading]=React.useState(false);const [error,setError]=React.useState('');
 const recent=React.useRef<string[]>([]);
 const generate=async(nextDifficulty=difficulty,nextFamily=family,nextProblemType=problemType,seed?:number,version="v2")=>{
   setLoading(true); setError(''); setShow(false); setSolution(null); setHint(false); setData(null);
   try {
     let next=await fetchProblem(nextDifficulty,nextFamily,nextProblemType,seed,version);
     for(let retry=0;seed===undefined && next.geometry_key && recent.current.includes(next.geometry_key) && retry<3;retry++){
       next=await fetchProblem(nextDifficulty,nextFamily,nextProblemType);
     }
     if(next.geometry_key)recent.current=[...recent.current.slice(-11),next.geometry_key];
     setData(next);
     const url=new URL(window.location.href);
     url.searchParams.set('problem',next.problem_id);
     window.history.replaceState(null,'',url);
   } catch(e){setError(e instanceof Error?e.message:'Unable to connect to the solver.')}
   finally{setLoading(false)}
 };
 const toggleSolution=async()=>{if(show){setShow(false);return}if(solution){setShow(true);return}if(!data)return;setLoading(true);setError('');try{setSolution(await fetchSolution(data,(data.problem_type==='sections'||data.problem_type==='mixed')?'sections':'joints'));setShow(true)}catch(e){setError(e instanceof Error?e.message:'Unable to load the solution.')}finally{setLoading(false)}};
 const initialLoad=React.useRef(false);
 React.useEffect(()=>{
   if(initialLoad.current)return;
   initialLoad.current=true;
   const id=new URLSearchParams(window.location.search).get('problem');
   if(!id){void generate();return}
   const match=/^v[12][.](\d{1,10})[.](easy|medium|hard)[.](warren|pratt|howe|gable|polygonal|diamond|crossing|k_braced|cantilever|overhang|inverted|bowstring|hybrid|irregular)[.](mixed|sections|joints|zero_force|reactions)$/.exec(id);
   if(!match){setError('Unknown problem identifier. Generate a new problem to continue.');return}
   const level=match[2] as typeof difficulty, topology=match[3] as Family, task=match[4] as ProblemType;
   setDifficulty(level); setFamily(topology); setProblemType(task);
   void generate(level,topology,task,Number(match[1]),id.split(".")[0]);
 },[]);
 return <main className="shell"><header><a className="brand" href="#"><span className="brand-mark">T</span><span>TRUSS <b>EVALUATOR</b></span></a><div className="course">UNIVERSITY OF TORONTO <i/> CIV100 · MECHANICS</div></header>
 <section className="intro"><div className="eyebrow">CIV100 · STATICS PROBLEM SET</div><h1>Truss analysis</h1><p>Practice equilibrium using realistic determinate trusses. Each problem includes a complete, checkable solution.</p></section>
 <section className="workspace"><div className="panel problem-panel"><div className="panel-head"><div><div className="eyebrow muted">PROBLEM {data?`· ${data.family.toUpperCase().replace("_"," ")}`:''}</div><h2>{data?.problem.name??(error?'Problem unavailable':'Generating truss…')}</h2></div><span className="level">{(data?.difficulty??difficulty).toUpperCase()}</span></div>
 <div className="figure-wrap">{data&&<DisplayBoundary key={data.problem_id}><TrussDiagram problem={data.problem}/></DisplayBoundary>}</div>
 <div className="prompt"><div><strong>{problemType==='reactions'?'Determine the support reactions':problemType==='mixed'?`Find the reactions, justify a zero-force member, and use sections to find ${(data?.target_members??[]).map(id=>data?memberName(data.problem,id):id).join(', ')}.`:problemType==='sections'?`Use a method of sections to find ${(data?.target_members??[]).map(id=>data?memberName(data.problem,id):id).join(', ')||'the marked member forces'}`:problemType==='zero_force'?'Identify the zero-force members':'Determine every member force using the method of joints'}</strong><span>{problemType==='zero_force'?'Use joint equilibrium and zero-force member rules, then classify all members.':'Report force magnitudes in kN and identify tension or compression. Positive member force is tension.'}</span><small className="geometry-note">{data?.family==='crossing'?'Crossing bars are unconnected. ':''}Use the joint coordinates for exact offsets and moment arms.</small></div></div>
 <div className="controls"><label className="select-wrap"><span>TRUSS FAMILY</span><select value={family} disabled={loading} onChange={e=>{const next=e.target.value as Family|'random';setFamily(next);void generate(difficulty,next)}}><option value="random">Random family</option>{["cantilever","overhang","inverted","bowstring","hybrid","irregular"].map(f=><option key={f} value={f}>{f[0].toUpperCase()+f.slice(1)}</option>)}<option value="warren">Warren</option><option value="pratt">Pratt</option><option value="howe">Howe</option><option value="gable">Pitched roof</option><option value="polygonal">Polygonal roof</option><option value="crossing">Unconnected crossing</option><option value="diamond">Diamond-braced</option><option value="k_braced">K-braced</option></select></label><label className="select-wrap"><span>PROBLEM TYPE</span><select value={problemType} disabled={loading} onChange={e=>{const next=e.target.value as ProblemType;setProblemType(next);void generate(difficulty,family,next)}}><option value="reactions">Support reactions</option><option value="joints">Method of joints</option><option value="sections">Method of sections</option><option value="mixed">Mixed practice</option><option value="zero_force">Zero-force members</option></select></label><label className="select-wrap"><span>DIFFICULTY</span><select value={difficulty} disabled={loading} onChange={e=>{const next=e.target.value as ProblemResponse['difficulty'];setDifficulty(next);void generate(next)}}><option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option></select></label><button className="primary" onClick={()=>void generate()} disabled={loading}>{loading?'Generating…':'New problem'}</button></div>{error&&<div className="error" role="alert">{error}</div>}
 </div>
 <aside className="panel work-panel"><h2>Practice tools</h2>
 {data&&<p>Problem <a href={window.location.href}>{data.problem_id}</a></p>}
 <button className="hint-button" onClick={()=>setHint(!hint)}>{hint?'Hide hint':'Show hint'}</button>{hint&&<div className="hint"><b>Start here</b><br/>{problemType==='sections'?'Choose a cut through no more than three unknown members. Isolate one side and take moments about a cut intersection.':problemType==='zero_force'?'Check unloaded joints first. At an unloaded, unsupported joint with only two non-collinear members, both carry zero force.':'Find reactions from whole-truss equilibrium, then begin at a joint with no more than two unknown member forces.'}</div>}
 <button className="solution-button" onClick={()=>void toggleSolution()} disabled={!data||loading}>{show?'Hide worked solution':loading?'Loading solution…':'Show worked solution'} <span>↓</span></button>
 </aside></section>
 {show&&solution&&data&&<DisplayBoundary key={data.problem_id}><section className="panel solution"><div className="eyebrow muted">WORKED SOLUTION · {data.problem_type==='reactions'?'SUPPORT REACTIONS':`METHOD OF ${solution.method.toUpperCase()}`}</div><h2>Equilibrium, step by step</h2><div className="solution-grid"><div className="result-card"><h3>Support reactions</h3>{Object.entries(solution.reactions).map(([k,v])=><p key={k}><span>{k}</span><b>{v.toFixed(2)} kN</b></p>)}</div>{problemType!=='reactions'&&<div className="result-card"><h3>Member forces</h3>{Object.entries(solution.member_forces).filter(([id])=>!data.target_members || data.target_members.includes(id) || (problemType==='mixed' && solution.force_type[id]==='zero')).map(([k,v])=><p key={k}><span>{memberName(data.problem,k)} <i className={solution.force_type[k]}>{solution.force_type[k]}</i></span><b>{Math.abs(v).toFixed(2)} kN</b></p>)}</div>}</div>
 {solution.steps.map((s,i)=><details className="step" key={`${s.title}-${i}`} open={i===0}><summary><span className="step-no">{String(i+1).padStart(2,'0')}</span><span className="step-title">{s.title}</span></summary><div className="step-body"><p>{s.detail}</p>{s.joint&&<JointView problem={data.problem} joint={s.joint} reactions={solution.reactions}/>}{s.show_reactions&&<div className="section-diagram"><TrussDiagram problem={data.problem} reactions={solution.reactions} showReactions/></div>}{s.section&&<div className="section-diagram"><TrussDiagram problem={data.problem} section={s.section} reactions={solution.reactions}/></div>}{s.equations?.map((equation,index)=><div className="equation" key={`${equation.axis}-${index}`}><span>Σ{equation.axis === 'moment' ? 'M' : `F${equation.axis}`} = 0</span><span>{equation.joint && `Joint ${equation.joint}: `}{equation.terms.map(term=>`${term.coefficient.toFixed(3)} ${displayUnknown(data.problem,term.unknown)}`).join(' + ')} = {equation.rhs.toFixed(2)} {equation.axis==='moment'?'kN·m':'kN'}</span><span>{equation.terms.map(term=>`${term.coefficient.toFixed(3)} × ${(solution.reactions[term.unknown]??solution.member_forces[term.unknown]??0).toFixed(2)}`).join(' + ')} {String.fromCharCode(8776)} {equation.rhs.toFixed(2)}</span></div>)}{s.members?.map(member=><div className="equation" key={member.member}><span>{memberName(data.problem,member.member)} = {Math.abs(member.force).toFixed(2)} kN</span><span className={solution.force_type[member.member]}>{solution.force_type[member.member]}</span></div>)}{s.values&&<div className="equation">{Object.entries(s.values).map(([k,v])=><span key={k}>{displayUnknown(data.problem,k)} = {v.toFixed(2)} kN</span>)}</div>}</div></details>)}
 <p className="sign-note">Sign convention: positive member force indicates tension; negative member force indicates compression.</p></section></DisplayBoundary>}
 <footer><span>TRUSS EVALUATOR <i/> A CIV100 LEARNING TOOL</span><span>ΣFx = 0　·　ΣFy = 0　·　ΣM = 0</span></footer></main>
}

createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
