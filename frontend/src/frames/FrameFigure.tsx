import {useEffect,useId,useRef,useState,type ReactNode} from 'react';
import {DiagramMarkers,SupportSymbol} from '../components/EngineeringSymbols';
import {candidateScore,textCandidate,segmentRectGap,rectGap,type Point,type Segment,type Rect} from '../components/diagramLayout';
import type {Action,Frame,XY} from './api';

const whole = 'Whole frame';
const offset = (p:Point,dx:number,dy:number):Point=>({x:p.x+dx,y:p.y+dy});
const midpoint = (a:Point,b:Point)=>({x:(a.x+b.x)/2,y:(a.y+b.y)/2});
const unique = (values:number[])=>[...new Set(values)].sort((a,b)=>a-b);
const labelFont = '600 15px Arial';
type Label = {point:Point;text:string;station?:boolean};

function Dimensions({sites,xy,height,id}:{sites:XY[];xy:(p:XY)=>Point;height:number;id:string}){
  const xs=unique(sites.map(p=>p[0])),ys=unique(sites.map(p=>p[1]));
  const bottom=height-21,left=29,marker=`url(#${id}-dimension)`;
  return <g className="frame-dimensions">
    {xs.map((x,i)=>{
      const a=xy([x,Math.min(...sites.filter(p=>p[0]===x).map(p=>p[1]))]);
      const right=i+1<xs.length?xy([xs[i+1],0]).x:null;
      return <g key={x}><line x1={a.x} x2={a.x} y1={a.y+10} y2={bottom+5} className="frame-extension"/>
        {right!==null&&<><line x1={a.x} x2={right} y1={bottom} y2={bottom} markerStart={marker} markerEnd={marker}/>
          <text x={(right+a.x)/2} y={bottom-7}>{xs[i+1]-x} m</text></>}</g>;
    })}
    {ys.length>1&&ys.map((y,i)=>{
      const a=xy([Math.min(...sites.filter(p=>p[1]===y).map(p=>p[0])),y]);
      const top=i+1<ys.length?xy([0,ys[i+1]]).y:null;
      return <g key={y}><line x1={left-4} x2={a.x-10} y1={a.y} y2={a.y} className="frame-extension"/>
        {top!==null&&<><line x1={left} x2={left} y1={top} y2={a.y} markerStart={marker} markerEnd={marker}/>
          <text transform={`translate(${left-7} ${(top+a.y)/2}) rotate(-90)`}>{ys[i+1]-y} m</text></>}</g>;
    })}
  </g>;
}

function drawActions(frame:Frame,scope:string,actions:Action[]|undefined,xy:(p:XY)=>Point,
                     pts:Record<string,Point>,members:Segment[],id:string){
  const obstacles=[...members],occupied:Rect[]=[],labels:Label[]=[],ink:ReactNode[]=[];

  const marker=`url(#${id}-load)`;
  function line(a:Point,b:Point,arrow=false){
    ink.push(<line key={ink.length} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#15191a"
      strokeWidth={arrow?1.9:1.35} markerEnd={arrow?marker:undefined}/>);
    obstacles.push({a,b});
  }
  function force(p:Point,fx:number,fy:number,label:string){
    const dx=Math.sign(fx),dy=-Math.sign(fy);
    // Keep the line of action through its station. Either end of the arrow can meet the body.
    const options=[{a:offset(p,-dx*44,-dy*44),b:offset(p,-dx*7,-dy*7)},
      {a:offset(p,dx*7,dy*7),b:offset(p,dx*44,dy*44)}];
    const clearance=({a,b}:Segment)=>{
      const mid=midpoint(a,b),r={left:mid.x-2,right:mid.x+2,top:mid.y-2,bottom:mid.y+2};
      return Math.min(40,...obstacles.map(s=>segmentRectGap(s,r)));
    };
    const chosen=clearance(options[1])>clearance(options[0])+1?options[1]:options[0];
    line(chosen.a,chosen.b,true);
    if(label)labels.push({point:midpoint(chosen.a,chosen.b),text:label});
  }
  function couple(p:Point,m:number,label:string){
    // Increasing mathematical angle is counterclockwise; screen y increases downward.
    const sign=Math.sign(m),r=21;
    const point=(angle:number)=>offset(p,r*Math.cos(angle),-r*Math.sin(angle));
    const a=point(-0.52),b=point(-0.52+sign*4.65);
    ink.push(<path key={ink.length} fill="none" stroke="#171919" strokeWidth="2"
      d={`M${a.x} ${a.y}A${r} ${r} 0 1 ${m>0?0:1} ${b.x} ${b.y}`} markerEnd={marker}/>);
    occupied.push({left:p.x-r,right:p.x+r,top:p.y-r,bottom:p.y+r});
    labels.push({point:offset(p,0,-r-10),text:label});
  }
  if(actions){
    const internal=new Set(frame.pins.flatMap(p=>[p.at+'x',p.at+'y']));
    for(const a of actions){
      if(scope===whole ? a.unknown&&internal.has(a.unknown) : a.body!==scope)continue;
      const p=xy(a.point),magnitude=Math.abs(a.fx||a.fy||a.moment);
      const label=a.unknown??(String(+magnitude.toPrecision(5))+(a.moment?' kN·m':' kN'));
      if(a.moment)couple(p,a.moment,label);
      else force(p,a.fx,a.fy,label);
    }
  }else{
    for(const load of frame.loads){
      const p=pts[load.at],v=load.value;
      if(load.kind==='couple'){couple(p,v,Math.abs(v)+' kN·m');continue}
      const dx=load.axis==='x'?Math.sign(v):0,dy=load.axis==='y'?-Math.sign(v):0;
      if(load.kind==='force'){force(p,dx,-dy,Math.abs(v)+' kN');continue}
      const end=pts[load.end!],a=offset(p,-dx*35,-dy*35),b=offset(end,-dx*35,-dy*35);
      line(a,b);
      const n=Math.max(2,Math.round(Math.hypot(b.x-a.x,b.y-a.y)/23));
      for(let i=0;i<=n;i++){
        const head=offset(p,(end.x-p.x)*i/n,(end.y-p.y)*i/n);
        line(offset(head,-dx*35,-dy*35),offset(head,-dx*7,-dy*7),true);
      }
      const labelSite=dx ? offset(a,0,Math.min(0,b.y-a.y)-8) : midpoint(a,b);
      labels.push({point:labelSite,text:Math.abs(v)+' kN/m'});
    }
  }
  return {obstacles,occupied,labels,ink};
}

function placeLabels(allLabels:Label[],width:number,heightLimit:number,obstacles:Segment[],occupied:Rect[]){
  const textBounds:Rect[]=[];
  return allLabels.map(({point:p,text,station},i)=>{
    const candidates=[15,20,27,36,49,65,80].flatMap(d=>Array.from({length:16},(_,n)=>{
      const angle=n*Math.PI/8-Math.PI/2;
      return textCandidate(p,text,labelFont,station?17:15,d*Math.cos(angle),d*Math.sin(angle)+5,'middle');
    }));
    const score=(c:typeof candidates[number])=>{
      const r=c.rect;
      const outside=r.left<3||r.right>width-3||r.top<2||r.bottom>heightLimit;
      const collisions=occupied.filter(other=>rectGap(other,r)<2).length;
      const crossesInk=obstacles.some(s=>segmentRectGap(s,r)<3);
      return Math.min(8,candidateScore(c,width,heightLimit,obstacles,occupied,5))-
        Math.hypot(c.anchor.x-p.x,c.anchor.y-p.y)*0.23-25*collisions-
        (crossesInk?35:0)-(textBounds.some(other=>rectGap(other,r)<3)?500:0)-(outside?1000:0);
    };
    const best=candidates.reduce((a,b)=>score(b)>score(a)?b:a);
    occupied.push(best.rect);textBounds.push(best.rect);
    const center=offset(best.anchor,0,-5);
    const distance=Math.hypot(center.x-p.x,center.y-p.y);
    const leader=distance>30&&station;
    return <g key={i}>{leader&&<line x1={p.x+(center.x-p.x)*8/distance} y1={p.y+(center.y-p.y)*8/distance}
      x2={center.x} y2={center.y} stroke="#687473" strokeWidth=".9"/>}<text x={best.anchor.x} y={best.anchor.y} textAnchor="middle" className={station?'frame-station':'frame-value'}>{text}</text></g>;
  });
}

export function FrameFigure({frame,actions,scope=whole}:{frame:Frame;actions?:Action[];scope?:string}){
  const id=useId().replace(/:/g,'');
  const host=useRef<HTMLDivElement>(null);
  const [available,setAvailable]=useState(660),[large,enlarge]=useState(false);
  useEffect(()=>{
    const observer=new ResizeObserver(([entry])=>setAvailable(entry.contentRect.width));
    if(host.current)observer.observe(host.current);
    return ()=>observer.disconnect();
  },[]);
  const paths=Object.entries(frame.bodies).filter(([body])=>scope===whole||scope===body);
  const names=[...new Set(paths.flatMap(([,path])=>path))],sites=names.map(k=>frame.points[k]);
  const xs=unique(sites.map(p=>p[0])),ys=unique(sites.map(p=>p[1]));
  const width=large?850:Math.min(820,Math.max(490,available));
  const spanX=xs[xs.length-1]-xs[0],spanY=ys[ys.length-1]-ys[0];
  const scale=Math.min((width-196)/Math.max(1,spanX),225/Math.max(1,spanY));
  const height=spanY*scale+(actions?170:182);
  const xy=([x,y]:XY):Point=>({x:(width-spanX*scale)/2+(x-xs[0])*scale,y:83+(ys[ys.length-1]-y)*scale});
  const pts=Object.fromEntries(names.map(k=>[k,xy(frame.points[k])]));
  const members:Segment[]=paths.flatMap(([,path])=>path.slice(1).map((v,i)=>({a:pts[path[i]],b:pts[v]})));
  const {obstacles,occupied,labels,ink}=drawActions(frame,scope,actions,xy,pts,members,id);
  if(!actions && ys.length>1)occupied.push({left:0,right:34,top:0,bottom:height});
  const supports=actions?[]:frame.supports;
  for(const s of supports){
    const p=pts[s.joint],wall=Math.abs(s.surface_deg)===90, fixed=s.kind==='fixed';
    const edge=p.x+Math.sign(s.surface_deg)*(fixed?11:45);
    occupied.push(wall?{left:Math.min(p.x,edge),right:Math.max(p.x,edge),top:p.y-24,bottom:p.y+24}:
      {left:p.x-25,right:p.x+25,top:p.y,bottom:p.y+(fixed?11:44)});
  }
  const allLabels=[...labels,...names.map(k=>({point:pts[k],text:k,station:true}))];
  const text=placeLabels(allLabels,width,height-(actions?2:34),obstacles,occupied);
  return <figure className="frame-figure" ref={host}>
    <div className="frame-figure-tools"><figcaption>{actions?(scope===whole?'Whole-frame free body':'Free body of '+scope):'Frame geometry and loading'}</figcaption>
      <button type="button" aria-pressed={large} onClick={()=>enlarge(!large)}>{large?'Fit diagram':'Enlarge diagram'}</button></div>
    <div className="frame-scroll"><svg role="img" aria-label={actions?'Free-body diagram of '+scope:'Frame problem diagram'}
      viewBox={`0 0 ${width} ${height}`} style={large?{width:850,minWidth:'100%'}:undefined}>
      <DiagramMarkers id={id}/>
      {!actions&&<Dimensions sites={sites} xy={xy} height={height} id={id}/>}
      {paths.map(([body,path])=><g key={body} data-body={body}>
        {[11,7].map(stroke=><polyline key={stroke} points={path.map(k=>pts[k].x+','+pts[k].y).join(' ')}
          fill="none" stroke={stroke===11?'#414949':'#a0a7a5'} strokeWidth={stroke} strokeLinejoin="round" strokeLinecap="round"/>)}
      </g>)}
      {supports.map(s=><SupportSymbol key={s.joint} at={s.joint} point={pts[s.joint]} kind={s.kind} angle={s.surface_deg}/>)}
      {ink}
      {frame.pins.filter(pin=>names.includes(pin.at)).map(pin=><circle key={pin.at} data-pin={pin.at}
        cx={pts[pin.at].x} cy={pts[pin.at].y} r="6" fill="white" stroke="#273032" strokeWidth="2.4"/>)}
      {supports.filter(s=>s.kind!=='fixed').map(s=><circle key={s.joint} cx={pts[s.joint].x} cy={pts[s.joint].y} r="6" fill="#687473" stroke="#263031" strokeWidth="2"/>)}
      {text}
    </svg></div>
  </figure>;
}
