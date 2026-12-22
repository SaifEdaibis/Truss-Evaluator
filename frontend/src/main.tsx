import React,{useEffect,useMemo,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {fetchProblem,fetchSolution,replay,getConcepts,checkFields,memberName,type Family,type ProblemResponse,type ProblemType,type Solution} from './api';
import {activate,loadStore,recordCheck,saveStore,validEntry,type Attempt,type Mark} from './practice';
import {TrussDiagram} from './components/TrussDiagram';
import {BeamFigure,SectionFigure} from './components/ExamFigures';
import {WorkedSolution,DisplayBoundary} from './components/WorkedSolution';
import {AnswerPanel} from './components/AnswerPanel';
import {Stats,hints,conceptNames} from './components/PracticeTools';
import './style.css';
import './workspace.css';
import './frames/frames.css';
import {PracticeHeader} from './components/PracticeHeader';
import {Frames} from './frames/Frames';

const categories:Record<ProblemType,string>={mixed:'Mixed exam practice',reactions:'Support reactions',joints:'Method of joints',sections:'Method of sections',zero_force:'Zero-force members',transfer:'Beam load transfer',materials:'Axial stress and design',inverse:'Inverse equilibrium'};
const families='warren pratt howe gable polygonal crossing diamond k_braced cantilever overhang inverted bowstring hybrid irregular'.split(' ');
type Level=ProblemResponse['difficulty'];
type Config={level:Level;type:ProblemType;family:Family|'random';version:string;goal:string};
const initialConfig:Config={level:'medium',type:'mixed',family:'random',version:'v3',goal:''};
function statement(p:ProblemResponse){
 const targets=(p.target_members??[]).map(m=>memberName(p.problem,m)).join(', ');
 if(p.exam)return p.exam.parts;
 if(p.problem_type==='mixed')return ['Find the signed support reactions and identify all zero-force members.','Use sections to find and classify '+targets+'.'];
 return [p.problem_type==='reactions'?'Determine the signed reaction components at each support.':p.problem_type==='sections'?'Use sections to find and classify '+targets+'.':p.problem_type==='zero_force'?'Identify every zero-force member.':'Determine each member force using the method of joints and classify it as tension, compression or zero.'];
}
function App(){
 const [store,setStore]=useState(loadStore),[data,setData]=useState<ProblemResponse|null>(null),[cfg,configure]=useState(initialConfig);
 const [options,setOptions]=useState<string[]>([]),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,message]=useState('');
 const [solution,setSolution]=useState<Solution|null>(null),[show,setShow]=useState(false),[step,setStep]=useState(0),[help,setHelp]=useState(false);
 const [minutes,setMinutes]=useState(15),[now,tick]=useState(Date.now),[storageOK,setStorageOK]=useState(true),[onlyStars,setOnlyStars]=useState(false);
 const serial=useRef(0),mounted=useRef(false),serverBusy=useRef(false),recent=useRef<string[]>([]);
 const attempt=store.attempts.find(a=>a.key===store.active);
 const timed=!!attempt?.deadline&&!attempt.ended&&attempt.deadline>now,locked=!!attempt?.ended;
 const patch=React.useCallback((changes:Partial<Attempt>,key?:string)=>setStore(s=>({...s,attempts:s.attempts.map(a=>a.key===(key??s.active)?{...a,...changes}:a)})),[]);
 const marks=React.useCallback((v:Mark[])=>patch({marks:v}),[patch]);
 const focus=show&&solution?solution.steps[step]:undefined;
 const controls=useMemo(()=>({marks:attempt?.marks??[],save:marks,highlight:focus?.section?.joint_ids??(focus?.joint?[focus.joint]:[])}),[attempt?.marks,marks,focus]);
 useEffect(()=>{document.documentElement.dataset.theme=store.theme;const id=setTimeout(()=>setStorageOK(saveStore(store)),70);const flush=()=>saveStore(store);window.addEventListener('pagehide',flush);return()=>{clearTimeout(id);window.removeEventListener('pagehide',flush)}},[store]);
 useEffect(()=>{if(!attempt?.deadline||attempt.ended)return;const update=()=>{const n=Date.now();tick(n);if(n>=attempt.deadline)patch({ended:attempt.deadline},attempt.key)};update();const id=setInterval(update,500);return()=>clearInterval(id)},[attempt?.key,attempt?.deadline,attempt?.ended,patch]);
 useEffect(()=>{let live=true;setOptions([]);if(cfg.version==='v3')getConcepts(cfg.level,cfg.type).then(v=>{if(live)setOptions(v)}).catch(()=>{if(live)message('Concept filters could not be loaded.')});return()=>{live=false}},[cfg.level,cfg.type,cfg.version]);
 async function open(config:Config,id?:string,key?:string,retry=false){
  const request=++serial.current;serverBusy.current=false;setBusy(true);setError('');message('');
  try{
   let p=id?await replay(id):await fetchProblem(config.level,config.family,config.type,undefined,config.version,config.goal);
   if(!id){for(let i=0;i<3&&recent.current.includes(p.exam?.fingerprint??p.geometry_key??'');i++){
    const next=await fetchProblem(config.level,config.family,config.type,undefined,config.version,config.goal);
    if(!recent.current.includes(next.exam?.fingerprint??next.geometry_key??'')){p=next;break}
   }}
   if(request!==serial.current)return;
   recent.current=[...recent.current.slice(-11),p.exam?.fingerprint??p.geometry_key??''];
   const goal=config.goal===p.exam?.objective?config.goal:'';
   setStore(s=>activate(s,p,retry,key,goal));setData(p);setSolution(null);setShow(false);setHelp(false);setStep(0);tick(Date.now());
   configure({level:p.difficulty,type:p.problem_type,family:p.exam?'random':p.family as Family,version:p.problem_id.split('.')[0],goal});
   const url=new URL(location.href);url.search='';url.searchParams.set('problem',p.problem_id);if(goal)url.searchParams.set('concept',goal);window.history.replaceState(null,'',url);
  }catch(e){if(request===serial.current)setError(e instanceof Error?e.message:'Could not open the question.')}
  finally{if(request===serial.current)setBusy(false)}
 }
 useEffect(()=>{if(mounted.current)return;mounted.current=true;
  const q=new URLSearchParams(location.search),id=q.get('problem')??attempt?.id;
  void open({...initialConfig,goal:q.get('concept')??(id===attempt?.id?attempt?.goal??'':'')},id??undefined,id===attempt?.id?attempt?.key:undefined);
 },[]);
 async function reveal(){if(!data||!attempt||timed||busy)return;if(show){setShow(false);return}
  if(solution){setShow(true);return}const token=serial.current;setBusy(true);
  try{const result=await fetchSolution(data,['sections','mixed'].includes(data.problem_type)?'sections':'joints');
   if(token===serial.current){setSolution(result);setShow(true);patch({revealed:true});setStep(0)}
  }catch(e){if(token===serial.current)setError(String(e))}finally{if(token===serial.current)setBusy(false)}
 }
 async function submit(keys:string[]){
  if(!data||!attempt||locked||serverBusy.current||busy||(attempt.deadline&&Date.now()>=attempt.deadline))return;
  const entries=Object.fromEntries(keys.map(k=>[k,attempt.answers[k]]));if(keys.some(k=>!validEntry(data.answer_fields.find(f=>f.key===k)!.kind,entries[k]??'')))return;
  if(keys.every(k=>attempt.checks[k]!==undefined))return;
  const submittedAt=Date.now();
  serverBusy.current=true;setBusy(true);setError('');const token=serial.current;
  try{const {correct}=await checkFields(data.problem_id,entries);if(token!==serial.current)return;
   const changes=recordCheck(attempt,correct,data.answer_fields.map(f=>f.key),submittedAt);
   patch(changes,attempt.key);
   message(changes.done?'Question complete.':'Answers checked.');
  }catch(e){if(token===serial.current)setError(String(e))}finally{if(token===serial.current){serverBusy.current=false;setBusy(false)}}
 }
 const generate=()=>void open(cfg);
 useEffect(()=>{const handle=(e:KeyboardEvent)=>{if((e.target as HTMLElement).closest('input,textarea,select,[contenteditable=true]')||!e.altKey||busy)return;
  if(e.key.toLowerCase()==='n'){e.preventDefault();generate()}
  if(e.key==='Enter'&&data){e.preventDefault();void submit(data.answer_fields.map(f=>f.key))}
 };window.addEventListener('keydown',handle);return()=>window.removeEventListener('keydown',handle)});
 const panel=(id:string,title:string,body:React.ReactNode)=><details className="tool-panel" open={store.panels.includes(id)}><summary onClick={e=>{e.preventDefault();setStore(s=>({...s,panels:s.panels.includes(id)?s.panels.filter(v=>v!==id):[...s.panels,id]}))}}>{title}</summary>{body}</details>;
 const configureNow=(c:Partial<Config>)=>{const next={...cfg,goal:'',...c};void open(next)};
 async function share(){try{await navigator.clipboard.writeText(location.href);message('Question link copied.')}catch{message('Copy the question link shown in the controls.')}}
 const timer=attempt?Math.max(0,Math.ceil((attempt.deadline-now)/1000)):0;
 return <><PracticeHeader section="trusses"><button aria-label={'Switch to '+(store.theme==='dark'?'light':'dark')+' theme'} onClick={()=>setStore(s=>({...s,theme:s.theme==='light'?'dark':'light'}))}>{store.theme==='dark'?'☀ Light':'◐ Dark'}</button></PracticeHeader>
 <main className="desk"><div className="question-head"><div className="crumb">Practice workspace <span>/</span> Statics</div>
 <div className="title-line"><h1>{data?.exam?.title??data?.problem.name??(error?'Question unavailable':'Opening workspace…')}</h1>{data&&<span className="difficulty">{data.difficulty}</span>}</div>
 {data&&<div className="exam-prompt"><p>{data.exam?.intro??'Assume ideal pin joints and axial two-force members.'}</p><ol type="a">{statement(data).map((p,i)=><li key={i}>{p}</li>)}</ol></div>}</div>
 {error&&<p className="alert" role="alert">{error}</p>}{!storageOK&&<p role="alert">Local storage is unavailable. Progress will last for this tab session.</p>}
 <div className="work-grid"><section className="drawing sheet"><div className="section-head"><h2>Structural diagram</h2><span>{data?.family.replace('_',' ')} {data&&<span className="units"> / m · kN</span>}</span></div>
 <div className="figure-wrap">{data&&attempt?<DisplayBoundary key={attempt.key}>{data.exam?.beam&&<BeamFigure beam={data.exam.beam}/>}<TrussDiagram problem={data.problem} controls={controls} reactionsOnly={['balance','incline','wall'].includes(data.exam?.objective??'')||(!data.exam&&data.problem_type==='reactions')} unknownLoad={data.exam?.unknown_load}/>{data.exam?.section&&<SectionFigure section={data.exam.section}/>}</DisplayBoundary>:<p>{error?'Generate a question to open a diagram.':'Loading geometry…'}</p>}</div></section>
 <aside className="settings sheet"><div className="section-head"><h2>Question setup</h2></div><div className="settings-inner">
 <label>Difficulty<select aria-label="DIFFICULTY" value={cfg.level} disabled={busy} onChange={e=>configureNow({level:e.target.value as Level})}>{['easy','medium','hard'].map(x=><option key={x} value={x}>{x[0].toUpperCase()+x.slice(1)}</option>)}</select></label>
 <label>Problem type<select aria-label="PROBLEM TYPE" value={cfg.type} disabled={busy} onChange={e=>configureNow({type:e.target.value as ProblemType})}>{Object.entries(categories).filter(([k])=>cfg.version==='v3'||!['materials','transfer','inverse'].includes(k)).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
 {cfg.version==='v3'?<label>Concept focus<select value={cfg.goal} disabled={busy||!options.length} onChange={e=>configureNow({goal:e.target.value})}><option value="">All compatible concepts</option>{options.map(x=><option key={x} value={x}>{conceptNames[x]??x}</option>)}</select></label>:
 <label>Truss family<select aria-label="TRUSS FAMILY" value={cfg.family} disabled={busy} onChange={e=>configureNow({family:e.target.value as Family})}>{['random',...families].map(x=><option key={x}>{x}</option>)}</select></label>}
 <button className="primary generate" disabled={busy} onClick={generate}>{busy?'Working…':'New problem'} <span aria-hidden="true">↗</span></button>
 {data&&attempt&&<><hr/><span className="small-label">Current question</span><a className="question-id" href={location.href}>{data.problem_id}</a><div className="action-row"><button onClick={()=>void share()}>Share link</button><button aria-pressed={attempt.star} onClick={()=>patch({star:!attempt.star})}>{attempt.star?'★ Saved':'☆ Bookmark'}</button></div>
 <details className="timer-panel" open={timed||locked||undefined}><summary>Timed practice</summary>{timed?<><strong role="timer">{Math.floor(timer/60)}:{String(timer%60).padStart(2,'0')}</strong><button onClick={()=>patch({ended:Date.now()})}>End attempt</button></>:locked?<p>Timed attempt ended. Review the solution or retry in history.</p>:<><p>Hints and solutions are locked until time expires or you finish. Start on a fresh attempt.</p><label>Minutes<input type="number" min="1" max="180" value={minutes} onChange={e=>setMinutes(+e.target.value)}/></label><button disabled={busy||!Number.isInteger(minutes)||minutes<1||minutes>180} onClick={()=>{const n=Date.now();setStore(s=>{const next=activate(s,data,true,undefined,cfg.goal);return {...next,attempts:next.attempts.map(a=>a.key===next.active?{...a,duration:minutes*60000,deadline:n+minutes*60000}:a)}});tick(n);setSolution(null);setShow(false);setHelp(false)}}>Start timed attempt</button></>}</details></>}</div></aside></div>
 <div role="status" className="notice">{notice}</div>
 {data&&attempt&&<><AnswerPanel fields={data.answer_fields} attempt={attempt} disabled={busy||locked} change={(k,v)=>{const checks={...attempt.checks};delete checks[k];patch({answers:{...attempt.answers,[k]:v},checks})}} submit={keys=>void submit(keys)}/>
 <section className="learning sheet"><div className="learning-row"><button disabled={timed} aria-expanded={help} onClick={()=>{setHelp(!help);if(!help&&!attempt.hints)patch({hints:1})}}>{help?'Hide hint':'Show hint'}</button><button disabled={timed||busy} aria-expanded={show} onClick={()=>void reveal()}>{show?'Hide worked solution':'Show worked solution'}</button>{timed&&<small>Available when the timed attempt ends.</small>}</div>
 {help&&!timed&&<div className="hints"><h3>Progressive hints</h3><ol>{hints(data).slice(0,attempt.hints).map(h=><li key={h}>{h}</li>)}</ol><button disabled={attempt.hints>=3} onClick={()=>patch({hints:attempt.hints+1})}>Next hint ({attempt.hints}/3 revealed)</button></div>}
 {solution&&show&&!timed&&<DisplayBoundary><WorkedSolution data={data} solution={solution} active={step} change={setStep}/></DisplayBoundary>}</section>
 <div className="dock">{panel('scratch','Scratchpad',<label>Notes for this attempt<textarea maxLength={12000} value={attempt.notes} onChange={e=>patch({notes:e.target.value})}/></label>)}
 {panel('formulas','Formula reference',<p className="math">ΣFₓ = 0　 ΣFᵧ = 0　 ΣM = Σ(xFᵧ − yFₓ) = 0<br/>Member direction (Δx/L, Δy/L),　L = √(Δx² + Δy²){data.exam?.section&&<><br/>σ = N/A　 ε = σ/E　 ΔL = NL/(AE)</>}{data.exam?.beam&&<><br/>Uniform load resultant W = wL at midspan.</>}</p>)}
 {panel('history','Practice history',<><button aria-pressed={onlyStars} onClick={()=>setOnlyStars(!onlyStars)}>{onlyStars?'Show all attempts':'Bookmarks only'}</button><ul className="history">{store.attempts.filter(a=>!onlyStars||a.star).map(a=><li key={a.key}><span>{a.star?'★ ':''}{a.id}<small>{new Date(a.started).toLocaleString()} · {a.done?'Completed':a.ended||a.deadline&&a.deadline<Date.now()?'Ended':'In progress'}</small></span><button disabled={busy} onClick={()=>void open({...cfg,goal:a.goal},a.id,a.key)}>Resume</button><button disabled={busy} onClick={()=>void open({...cfg,goal:a.goal},a.id,undefined,true)}>Retry</button></li>)}</ul><button onClick={()=>{if(window.confirm('Clear all saved attempts, notes and bookmarks on this device?')){setStore(s=>activate({...s,attempts:[]},data));setSolution(null);setShow(false);setHelp(false)}}}>Clear local practice data</button></>)}
 {panel('stats','Practice statistics',<Stats attempts={store.attempts}/>)}
 {panel('keys','Keyboard shortcuts',<p>Alt+N new question · Alt+Enter check all · Alt+R fit drawing · Alt+F fullscreen · Alt+Z / Y undo / redo · Escape exits drawing tools. In Pan mode, scroll to zoom.</p>)}
 {panel('report','Question quality note',<label>Describe an issue with this question. Saved locally with this attempt.<textarea value={attempt.report} maxLength={2000} onChange={e=>patch({report:e.target.value})}/></label>)}</div></>}
 </main><footer className="app-footer">Truss Evaluator <span>CIV100 · Engineering Mechanics</span></footer></>
}
const route = new URLSearchParams(location.search);
const frames = route.get('problem')?.startsWith('f1.') || route.get('practice') === 'frames';
createRoot(document.getElementById('root')!).render(frames ? <Frames/> : <App/>);
