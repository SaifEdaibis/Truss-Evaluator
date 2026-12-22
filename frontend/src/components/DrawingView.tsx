import React,{useId,useLayoutEffect,useRef,useState} from 'react';
import type {Mark} from '../practice';

export type DrawingControls={marks:Mark[];save:(marks:Mark[])=>void;highlight?:string[]};
type Mode='select'|'pan'|'region'|Mark['kind'];
type Pt={x:number;y:number};
type Box=Pt&{width:number;height:number};
type Props={width:number;height:number;label:string;controls?:DrawingControls;children:React.ReactNode};
const names:Record<Mode,string>={select:'Select',pan:'Pan',region:'Isolate joints',force:'Force arrow',reaction:'Reaction arrow',section:'Section line',text:'Text'};
const glyphs:Record<string,string>={select:'↖',pan:'✥',region:'◩',force:'↗',reaction:'↑',section:'╱',text:'T'};
export function DrawingView({width,height,label,children,controls}:Props){
 const svg=useRef<SVGSVGElement>(null), group=useRef<SVGGElement>(null),area=useRef<HTMLDivElement>(null);
 const id=useId().replace(/:/g,'');
 const [base,setBase]=useState<Box>({x:0,y:0,width,height}),[view,setView]=useState<Box|null>(null);
 const [mode,setMode]=useState<Mode>('select'),[selection,select]=useState(''),[region,setRegion]=useState<string[]>([]);
 const [labelText,setLabel]=useState(''),[drawing,setDrawing]=useState(false),[tip,setTip]=useState('');
 const [past,setPast]=useState<Mark[][]>([]),[future,setFuture]=useState<Mark[][]>([]);
 const drag=useRef<{point:Pt;start:Pt;box:Box}|null>(null),[preview,setPreview]=useState<Mark|null>(null);
 const box=view??base,marks=controls?.marks??[];
 useLayoutEffect(()=>{
  const b=group.current?.getBBox();
  if(b&&b.width&&b.height){const pad=20;setBase({x:b.x-pad,y:b.y-pad,width:b.width+2*pad,height:b.height+2*pad})}
 },[children,width,height]);
 const point=(x:number,y:number)=>new DOMPoint(x,y).matrixTransform(svg.current!.getScreenCTM()!.inverse());
 function zoom(f:number,p={x:box.x+box.width/2,y:box.y+box.height/2}){
  const w=Math.min(base.width*1.5,Math.max(base.width/8,box.width*f)),ratio=w/box.width;
  setView({x:p.x+(box.x-p.x)*ratio,y:p.y+(box.y-p.y)*ratio,width:w,height:box.height*ratio});
 }
 function commit(next:Mark[]){if(!controls)return;setPast([...past.slice(-29),marks]);setFuture([]);controls.save(next)}
 function undo(){if(past.length&&controls){setFuture([marks,...future]);controls.save(past[past.length-1]);setPast(past.slice(0,-1))}}
 function redo(){if(future.length&&controls){setPast([...past,marks]);controls.save(future[0]);setFuture(future.slice(1))}}
 async function fullscreen(){try{if(document.fullscreenElement)await document.exitFullscreen();else await area.current?.requestFullscreen()}catch{setTip('Fullscreen is unavailable in this browser.')}}
 React.useEffect(()=>{
  const node=svg.current;if(!node||!controls)return;
  const wheel=(e:WheelEvent)=>{if(mode!=='pan'&&!e.ctrlKey)return;e.preventDefault();zoom(Math.exp(Math.max(-.4,Math.min(.4,e.deltaY*.0015))),point(e.clientX,e.clientY))};
  node.addEventListener('wheel',wheel,{passive:false});return()=>node.removeEventListener('wheel',wheel);
 },[box,base,mode,controls]);
 React.useEffect(()=>{
  if(!controls)return;
  const handler=(e:KeyboardEvent)=>{if((e.target as HTMLElement).closest('input,textarea,select,[contenteditable=true]'))return;
   if(e.key==='Escape'){setMode('select');setDrawing(false);select('');setRegion([])}
   if(!e.altKey)return;
   const key=e.key.toLowerCase();
   if(['r','f','z','y'].includes(key)){e.preventDefault();if(key==='r')setView(null);if(key==='f')void fullscreen();if(key==='z')undo();if(key==='y')redo()}
  };window.addEventListener('keydown',handler);return()=>window.removeEventListener('keydown',handler);
 });
 useLayoutEffect(()=>{
  group.current?.querySelectorAll<SVGElement>('[data-node],[data-edge],[data-owner]').forEach(el=>{
   const joint=el.dataset.node??el.dataset.owner, edge=el.dataset.edge??'',ends=(el.dataset.ends??'').split(' ');
   el.classList.toggle('picked',!!(joint&&joint===selection||edge&&edge===selection||controls?.highlight?.some(s=>s===joint||s===edge||ends.includes(s))));
   el.classList.toggle('muted-geometry',region.length>0&&!(joint?region.includes(joint):ends.every(j=>region.includes(j))));
  });
 },[children,selection,region,controls?.highlight]);
 function toggleJoint(j:string){setRegion(current=>current.includes(j)?current.filter(v=>v!==j):[...current,j])}
 const keySelect=(e:React.KeyboardEvent<SVGSVGElement>)=>{
  if(!controls||e.altKey||e.ctrlKey)return;
  if(mode==='region'&&(e.key==='Enter'||e.key===' ')){
   e.preventDefault();if(selection)toggleJoint(selection);return;
  }
  if(!['ArrowRight','ArrowDown','ArrowLeft','ArrowUp'].includes(e.key))return;
  const query=mode==='region'?'circle[data-node]':'circle[data-node],[data-edge]';
  const ids=Array.from(group.current!.querySelectorAll<SVGElement>(query),el=>el.dataset.node??el.dataset.edge!);
  if(!ids.length)return;
  const index=ids.indexOf(selection),forward=e.key==='ArrowRight'||e.key==='ArrowDown';
  e.preventDefault();select(ids[index<0?(forward?0:ids.length-1):(ids.length+index+(forward?1:-1))%ids.length]);
 };
 const onDown=(e:React.PointerEvent<SVGSVGElement>)=>{
  if(!controls||e.button!==0)return;
  const p=point(e.clientX,e.clientY),target=(e.target as Element).closest<SVGElement>('[data-node],[data-edge]');
  if(mode==='select'){select(target?.dataset.node??target?.dataset.edge??'');return}
  if(mode==='region'){const j=target?.dataset.node;if(j){select(j);toggleJoint(j)}return}
  if(mode==='text'){if(labelText.trim())commit([...marks,{kind:'text',x:p.x,y:p.y,endX:p.x,endY:p.y,label:labelText.trim()}]);else setTip('Enter annotation text first.');return}
  // Native text selection or drag-and-drop can cancel subsequent strokes
  // across SVG text. Keep the complete gesture in the drawing coordinate system.
  e.preventDefault();
  drag.current={point:p,start:{x:e.clientX,y:e.clientY},box};e.currentTarget.setPointerCapture(e.pointerId);
 };
 const move=(e:React.PointerEvent<SVGSVGElement>)=>{
  const d=drag.current;if(!d)return;
  if(mode==='pan'){const m=svg.current!.getScreenCTM()!;setView({...d.box,x:d.box.x-(e.clientX-d.start.x)/m.a,y:d.box.y-(e.clientY-d.start.y)/m.d});return}
  const p=point(e.clientX,e.clientY);
  if(mode==='force'||mode==='reaction'||mode==='section')setPreview({kind:mode,...d.point,endX:p.x,endY:p.y,label:labelText});
 };
 const stop=(e:React.PointerEvent<SVGSVGElement>)=>{const d=drag.current;if(d&&['force','reaction','section'].includes(mode)&&Math.hypot(e.clientX-d.start.x,e.clientY-d.start.y)>4){const p=point(e.clientX,e.clientY);commit([...marks,{kind:mode as Mark['kind'],...d.point,endX:p.x,endY:p.y,label:labelText}])}drag.current=null;setPreview(null)};
 return <div ref={area} className="drawing-view">
 {controls&&<div className="draw-tools" aria-label="Diagram tools">
 {(['select','pan'] as Mode[]).map(m=><button key={m} aria-label={names[m]} title={names[m]} aria-pressed={mode===m} onClick={()=>setMode(m)}>{glyphs[m]} <span>{names[m]}</span></button>)}
 <i/><button aria-label="Zoom out" title="Zoom out" onClick={()=>zoom(1.25)}>−</button><output>{Math.round(100*base.width/box.width)}%</output><button aria-label="Zoom in" title="Zoom in" onClick={()=>zoom(.8)}>+</button>
 <button onClick={()=>setView(null)} title="Reset view (Alt+R)">Fit</button><i/>
 <button aria-expanded={drawing} onClick={()=>{setDrawing(!drawing);setMode('select');if(drawing)setRegion([])}}>FBD tools</button>
 <button className="full" aria-label="Fullscreen" title="Fullscreen (Alt+F)" onClick={()=>void fullscreen()}>⛶</button></div>}
 {controls&&drawing&&<div className="fbd-tools">{(['region','force','reaction','section','text'] as Mode[]).map(m=><button key={m} aria-pressed={m===mode} onClick={()=>{setMode(m);setTip('')}}>{names[m]}</button>)}
 <label>Annotation label <input value={labelText} maxLength={60} onChange={e=>setLabel(e.target.value)}/></label>
 <button disabled={!past.length} onClick={undo}>Undo</button><button disabled={!future.length} onClick={redo}>Redo</button><button disabled={!marks.length&&!region.length} onClick={()=>{commit([]);setRegion([])}}>Clear</button>
 <small>{tip|| (mode==='region'?'Select joints to retain.':mode==='text'?'Enter a label and tap the drawing.':'Drag to draw an assumed force or section. Blue marks are your working.')}</small></div>}
 <svg ref={svg} width={width} height={height} viewBox={[box.x,box.y,box.width,box.height].join(' ')} role={controls?'group':'img'} tabIndex={controls?0:undefined} onKeyDown={keySelect} aria-label={controls?label+'. Arrow keys select elements. In isolate mode press Enter to retain a joint.':label} className="diagram-svg"
 style={{aspectRatio:base.width+'/'+base.height,cursor:controls?(mode==='pan'?'grab':mode==='select'?'pointer':'crosshair'):undefined,touchAction:controls&&mode!=='select'?'none':undefined,userSelect:controls?'none':undefined}}
 onPointerDown={onDown} onPointerMove={move} onPointerUp={stop} onPointerCancel={()=>{drag.current=null;setPreview(null)}}>
 <g ref={group}>{children}</g>
 {controls&&<g className="student-marks" pointerEvents="none"><defs><marker id={'assumed'+id} orient="auto" markerWidth="7" markerHeight="7" refX="6" refY="3"><path d="M0 0 7 3 0 6z"/></marker></defs>
 {[...marks,...preview?[preview]:[]].map((m,i)=><g key={i}>{m.kind!=='text'&&<line x1={m.x} y1={m.y} x2={m.endX} y2={m.endY} strokeDasharray={m.kind==='section'?'8 5':undefined} markerEnd={m.kind==='section'?undefined:'url(#assumed'+id+')'}/>}
 <text x={m.endX+3} y={m.endY-4}>{m.label||(m.kind==='reaction'?'R':m.kind==='force'?'F':'')}</text></g>)}</g>}
 </svg>{controls&&(selection||region.length>0)&&<div className="selection-note" role="status">{region.length?'Retained joints '+region.join(', ')+(selection?' · Selected '+selection:''):'Selected '+selection}</div>}</div>
}
