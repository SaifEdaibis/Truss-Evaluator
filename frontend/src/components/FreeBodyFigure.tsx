import {useMemo, useState} from 'react';
import {displayUnknown, type Balance, type BodyForce, type FreeBody, type Problem} from '../api';
import {barSegments,arrowTextCandidates, segmentRectGap, rectGap, textCandidate, type Point, type Rect, type Segment} from './diagramLayout';

const unit = (x:number,y:number) => {const n=Math.hypot(x,y)||1;return {x:x/n,y:y/n}};
const shift = (p:Point,d:Point,k:number) => ({x:p.x+d.x*k,y:p.y+d.y*k});
export const fmt = (v:number) => Math.abs(v)<1e-9?'0':String(Number(v.toPrecision(5)));
export const symbol = (p:Problem,f:BodyForce) => f.kind==='applied'?'F'+f.symbol.slice(1).replace(/\d/g,c=>'₀₁₂₃₄₅₆₇₈₉'[+c]):displayUnknown(p,f.symbol);
const xy=(p:Point)=>p.x+','+p.y;

function cutTrace(nodes:Record<string,Point>,side:Set<string>,cut:Segment[]):Segment[]{
  // A separating line crosses exactly the bars joining opposite partitions.
  const points=Object.entries(nodes);
  let best=0, trace:Segment[]=[];
  for(let i=0;i<180;i++){
    const a=i*Math.PI/180, n={x:Math.cos(a),y:Math.sin(a)}, tangent={x:-n.y,y:n.x};
    const projections=(inside:boolean)=>points.filter(([k])=>side.has(k)===inside).map(([,p])=>p.x*n.x+p.y*n.y);
    const u=projections(true),v=projections(false);
    const lo=Math.min(Math.max(...u),Math.max(...v)),hi=Math.max(Math.min(...u),Math.min(...v));
    if(hi-lo<=best)continue;
    best=hi-lo;
    const level=(hi+lo)/2;
    const stations=cut.map(({a,b})=>{
      const t=(level-a.x*n.x-a.y*n.y)/((b.x-a.x)*n.x+(b.y-a.y)*n.y);
      return (a.x+(b.x-a.x)*t)*tangent.x+(a.y+(b.y-a.y)*t)*tangent.y;
    });
    const origin={x:n.x*level,y:n.y*level};
    trace=[{a:shift(origin,tangent,Math.min(...stations)-12),b:shift(origin,tangent,Math.max(...stations)+12)}];
  }
  if(trace.length)return trace;
  return cut.map(({a,b})=>{
    const mid={x:(a.x+b.x)/2,y:(a.y+b.y)/2},n=unit(a.y-b.y,b.x-a.x);
    return {a:shift(mid,n,-9),b:shift(mid,n,9)};
  });
}

function layout(p:Problem,body:FreeBody,overview:boolean,pivot:string|null){
  const side=new Set(body.joints);
  const shown=p.joints.filter(j=>overview||side.has(j.id)||j.id===pivot);
  const minX=Math.min(...shown.map(j=>j.x)),maxY=Math.max(...shown.map(j=>j.y));
  const spanX=Math.max(...shown.map(j=>j.x))-minX,spanY=maxY-Math.min(...shown.map(j=>j.y));
  const scale=Math.min(500/(spanX||0.01),265/(spanY||0.01),98);
  const nodes=Object.fromEntries(shown.map(j=>[j.id,{x:(j.x-minX)*scale,y:(maxY-j.y)*scale}]));
  const bars=p.members.filter(m=>nodes[m.start]&&nodes[m.end]&&(overview||side.has(m.start)&&side.has(m.end)));
  const segments=bars.map(m=>({a:nodes[m.start],b:nodes[m.end]}));
  const cut=overview?cutTrace(nodes,side,bars.flatMap((m,i)=>side.has(m.start)!==side.has(m.end)?[segments[i]]:[])):[];
  const obstacles=[...segments,...cut];
  const boxes:Rect[]=Object.values(nodes).map(q=>({left:q.x-7,right:q.x+7,top:q.y-7,bottom:q.y+7}));
  // Member arrows must lie on their actual bars. Place these first, then
  // choose a free side of the line of action for the other forces.
  const ordered=[...body.forces].sort((a,b)=>Number(b.kind==='member')-Number(a.kind==='member'));
  const arrows=(overview?[]:ordered).map(f=>{
    const joint=nodes[f.joint],d={x:f.ux,y:-f.uy},negative=(f.known_kN??1)<-1e-9;
    const direction=shift({x:0,y:0},d,negative?-1:1);
    const vectors=f.kind==='member'?[negative?-1:1]:f.kind==='applied'?[-1,1]:[1,-1];
    const length=body.kind==='joint'?66:44;
    const options=vectors.map(sign=>{
      const a=shift(joint,direction,sign*7),b=shift(joint,direction,sign*(7+length));
      const score=[.25,.5,.75,1].reduce((sum,t)=>{
        const q=shift(a,direction,t*length*sign);
        const box={left:q.x-3,right:q.x+3,top:q.y-3,bottom:q.y+3};
        return sum+Math.min(16,...obstacles.map(s=>segmentRectGap(s,box)),...boxes.map(r=>rectGap(r,box)));
      },0);
      return {a:sign>0?a:b,b:sign>0?b:a,score};
    });
    const arrow=options.sort((a,b)=>b.score-a.score)[0];
    obstacles.push(arrow);
    return {...arrow,f};
  });
  const leaders:Segment[]=[];
  const labels:{at:Point;text:string;joint:boolean}[]=[];
  function place(candidates:ReturnType<typeof arrowTextCandidates>,text:string,joint:boolean,origin:Point){
    const clear=(r:Rect)=>boxes.every(b=>rectGap(r,b)>2)&&obstacles.every(s=>segmentRectGap(s,r)>3);
    let win=candidates.find(c=>clear(c.rect));
    // Finite obstacles and an expanding canvas allow a full-size label even
    // when all adjacent positions are occupied. Reserve its leader as well.
    for(let r=45;!win&&r<=141;r+=12){
      for(let i=0;i<24;i++){
        const a=i*Math.PI/12, size=joint?17:15;
        const c=textCandidate(origin,text,joint?'italic 17px Georgia':'15px Arial',size,r*Math.cos(a),r*Math.sin(a),'middle');
        if(clear(c.rect)){win=c;break}
      }
    }
    if(!win){
      const y=Math.max(...boxes.map(b=>b.bottom),...obstacles.flatMap(s=>[s.a.y,s.b.y]))+28;
      win=textCandidate({x:origin.x,y},text,joint?'italic 17px Georgia':'15px Arial',joint?17:15,0,0,'middle');
    }
    if(!candidates.includes(win)){
      const end={x:Math.max(win.rect.left,Math.min(origin.x,win.rect.right)),y:Math.max(win.rect.top,Math.min(origin.y,win.rect.bottom))};
      const lead={a:origin,b:end};leaders.push(lead);obstacles.push(lead);
    }
    boxes.push(win.rect);labels.push({at:win.anchor,text,joint});
  }
  for(const [id,q] of Object.entries(nodes)){
    const candidates=[18,27,36].flatMap(r=>[225,315,135,45,270,90,0,180].map(a=>textCandidate(q,id,'italic 17px Georgia',17,r*Math.cos(a*Math.PI/180),5+r*Math.sin(a*Math.PI/180),'middle')));
    place(candidates,id,true,q);
  }
  for(const a of arrows){
    const name=symbol(p,a.f),v=a.f.known_kN;
    const label=v===null?name:name+' '+fmt(Number(Math.abs(v).toPrecision(4)))+' kN';
    place(arrowTextCandidates(a,label,'15px Arial',15),label,false,{x:(a.a.x+a.b.x)/2,y:(a.a.y+a.b.y)/2});
  }
  const xs=[...boxes.flatMap(r=>[r.left,r.right]),...obstacles.flatMap(s=>[s.a.x,s.b.x])];
  const ys=[...boxes.flatMap(r=>[r.top,r.bottom]),...obstacles.flatMap(s=>[s.a.y,s.b.y])];
  const x=Math.min(...xs)-14,y=Math.min(...ys)-14,w=Math.max(...xs)-x+14,h=Math.max(...ys)-y+14;
  return {nodes,bars,segments,arrows,leaders,labels,side,cut,view:[x,y,w,h].join(' '),width:w,height:h,left:x,top:y};
}

export function FreeBodyFigure({problem,body,balance,focus,overview=false}:{problem:Problem;body:FreeBody;balance:Balance;focus:string|null;overview?:boolean}){
  const [large,setLarge]=useState(false);
  const g=useMemo(()=>layout(problem,body,overview,balance.pivot),[problem,body,overview,balance.pivot]);
  const joint=body.kind==='joint',section=body.kind==='section',pivot=balance.pivot&&g.nodes[balance.pivot];
  const caption=overview?'Cut location':joint?'Free-body diagram of joint '+body.joints[0]:section?'Isolated section':body.kind==='hinge'?'Isolated hinge half':'Whole-truss free-body diagram';
  const activeForce=focus??(balance.pivot?balance.terms.find(t=>Math.abs(t.coefficient)>1e-9)?.symbol:null);
  const selected=body.forces.find(f=>f.symbol===activeForce),station=selected&&g.nodes[selected.joint];
  const offset=balance.terms.find(t=>t.symbol===activeForce)?.offset;
  const measure=!overview&&pivot&&station&&offset;
  const xDim=measure&&selected&&Math.abs(offset[0]*selected.uy)>1e-9;
  const yDim=measure&&selected&&Math.abs(offset[1]*selected.ux)>1e-9;
  const gutter=yDim?77:0,foot=xDim?38:0;
  const view=[g.left-gutter,g.top,g.width+gutter,g.height+foot].join(' ');
  const dimX=g.left-8,dimY=g.top+g.height+6;
  return <figure className="lesson-figure">
    <figcaption><strong>{caption}</strong><button type="button" aria-pressed={large} onClick={()=>setLarge(!large)}>{large?'Fit diagram':'Enlarge diagram'}</button></figcaption>
    <div className="lesson-scroll" tabIndex={large?0:undefined} aria-label={large?'Enlarged drawing, scroll to inspect':undefined}>
    <svg viewBox={view} style={{width:large?Math.max(720,g.width*1.6):'100%',maxWidth:large?'none':g.width+gutter,height:'auto'}} role="img" aria-label={caption}>
      {g.bars.map(m=><g key={m.id} opacity={overview&&(!g.side.has(m.start)||!g.side.has(m.end))?.42:1}>
        {barSegments(m,g.bars,g.nodes,problem.non_joint_crossings).map(({a,b},i)=><g key={i}>
          <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} className="member-outline"/>
          <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} className="member-fill"/>
        </g>)}</g>)}
      {overview&&g.cut.map((s,i)=><line key={i} {...{x1:s.a.x,y1:s.a.y,x2:s.b.x,y2:s.b.y}} className="lesson-trace"/>)}
      {xDim&&pivot&&station&&offset&&<g className="arm-dimension">
        <path d={'M'+xy(pivot)+'V'+(dimY+4)+' M'+xy(station)+'V'+(dimY+4)}/>
        <line x1={pivot.x} y1={dimY} x2={station.x} y2={dimY}/>
        <text x={(station.x+pivot.x)/2} y={dimY+17} textAnchor="middle">{fmt(Math.abs(offset[0]))} m</text>
      </g>}
      {yDim&&pivot&&station&&offset&&<g className="arm-dimension">
        <path d={'M'+xy(pivot)+'H'+(dimX-4)+' M'+xy(station)+'H'+(dimX-4)}/>
        <line x1={dimX} y1={pivot.y} x2={dimX} y2={station.y}/>
        <text x={dimX-6} y={(station.y+pivot.y)/2} textAnchor="end">{fmt(Math.abs(offset[1]))} m</text>
      </g>}
      {g.arrows.map(a=>{
        const {f}=a,dir=unit(a.b.x-a.a.x,a.b.y-a.a.y),n={x:-dir.y,y:dir.x};
        const relevant=Math.abs(balance.terms.find(t=>t.symbol===f.symbol)?.coefficient??0)>1e-9;
        const zero=f.known_kN!==null&&Math.abs(f.known_kN)<1e-9;
        const foot=shift(a.b,dir,-10);
        return <g key={f.symbol} className={'lesson-vector '+(relevant?'contributing':'neutral')+(activeForce===f.symbol?' chosen':'')}>
          <line className="vector-halo" x1={a.a.x} y1={a.a.y} x2={a.b.x} y2={a.b.y}/>
          <line className={f.kind==='applied'?'load':section&&f.kind==='member'?'cut-force':'body-force'} strokeDasharray={f.known_kN===null?'6 3':zero?'2 3':undefined} x1={a.a.x} y1={a.a.y} x2={zero?a.b.x:foot.x} y2={zero?a.b.y:foot.y}/>
          {!zero&&<polygon points={[a.b,shift(foot,n,4.3),shift(foot,n,-4.3)].map(xy).join(' ')}/>}
        </g>;
      })}
      {Object.entries(g.nodes).map(([id,p])=><g key={id}>{!overview&&balance.pivot===id&&<circle className="lesson-pivot" cx={p.x} cy={p.y} r="11"/>}<circle cx={p.x} cy={p.y} r="4.5" className="joint"/></g>)}
      {g.leaders.map((l,i)=><line key={i} className="lesson-leader" x1={l.a.x} y1={l.a.y} x2={l.b.x} y2={l.b.y}/>)}
      {g.labels.map(l=><text key={l.text} x={l.at.x} y={l.at.y} textAnchor="middle" className={l.joint?'body-joint':'body-label'}>{l.text}</text>)}
    </svg></div>
    <small>{overview?'Dashed cut marks cross the severed bars. The darker portion is retained.':'→ +x   ↑ +y   ↺ +M   ·   Solid: known   ·   Dashed: assumed'+(balance.pivot?'   ·   Moment centre '+balance.pivot:'')}</small>
  </figure>;
}
