import {DiagramMarkers,SupportSymbol} from './EngineeringSymbols';
import { memo,useId, useState } from 'react';
import {DrawingView,type DrawingControls} from './DrawingView';
import type { Problem, Section } from '../api';
import { barSegments, arrowTextCandidates, candidateScore, DIAGRAM_TYPE, measureTextWidth, segmentRectGap,
  textCandidate, type Candidate, type Point, type Rect, type Segment } from './diagramLayout';
import { buildVerticalDimensionPlan, reactionStations, type DimensionLabel } from './geometryDimensions';

type Props = { problem: Problem; section?: Section; joint?: string; reactions?: Record<string, number>; showReactions?: boolean; unknownLoad?: boolean; controls?:DrawingControls;reactionsOnly?:boolean };
type Force = { load: Problem['loads'][number]; number: number; start: Point; end: Point; leader?: Segment; text: string };
type ArrowLabel = { key: string; kind: 'applied' | 'reaction' | 'section'; text: string; number?: number; segment: Segment; candidates: Candidate[]; chosen?: Candidate };


const SUBSCRIPTS = ['₀','₁','₂','₃','₄','₅','₆','₇','₈','₉'];

function forceDirection(load: Problem['loads'][number]): string {
  if (load.fx === 0 && load.fy !== 0) return load.fy > 0 ? 'Up' : 'Down';
  if (load.fy === 0 && load.fx !== 0) return load.fx > 0 ? 'Right' : 'Left';
  return 'Invalid direction';
}

function textRect(x:number,y:number,text:string,font:string,size:number,anchor:'start'|'middle'|'end'):Rect {
  const width=measureTextWidth(text,font,size)+6;
  const left=anchor==='start'?x:anchor==='end'?x-width:x-width/2;
  return {left,right:left+width,top:y-size,bottom:y+size*.35};
}

function pickCandidate(candidates:Candidate[],width:number,height:number,segments:Segment[],occupied:Rect[]):Candidate {
  let best=candidates[0], bestScore=-Infinity;
  for (const candidate of candidates){
    const score=candidateScore(candidate,width,height,segments,occupied,6);
    if(score>=1) return candidate;
    if(score>bestScore){best=candidate;bestScore=score}
  }
  return best;
}

function directionSymbol(number:number):string { return `F${SUBSCRIPTS[number] ?? number}`; }

export const TrussDiagram=memo(function TrussDiagram({ problem, section, joint, reactions, showReactions=false, unknownLoad=false, reactionsOnly=false, controls }:Props) {
  const [enlarged,setEnlarged]=useState(false);
  const markerId=useId().replace(/:/g,'');
  if(joint){
    section={joint_ids:[joint],pivot_joint:joint,member_ids:problem.members
      .filter(m=>m.start===joint||m.end===joint).map(m=>m.id)};
  }
  const sectionJoints=section?new Set(section.joint_ids):undefined;
  const visibleJoints=problem.joints.filter(joint=>!sectionJoints||sectionJoints.has(joint.id));
  if (!visibleJoints.length) return null;

  const xs=visibleJoints.map(joint=>joint.x), ys=visibleJoints.map(joint=>joint.y);
  const minX=Math.min(...xs), maxX=Math.max(...xs), minY=Math.min(...ys), maxY=Math.max(...ys);
  const extentX=Math.max(maxX-minX,1e-9), extentY=Math.max(maxY-minY,1e-9);
  const stations=[...new Set(xs)].sort((a,b)=>a-b);
  const gaps=stations.slice(1).map((x,i)=>x-stations[i]);
  const pitch=gaps.length ? [...gaps].sort((a,b)=>a-b)[Math.floor(gaps.length/2)] : extentY;
  // Reserve room for a force shaft plus its identifier between adjacent stations.
  const modelScale=Math.max(26, Math.min(60, 128/pitch));
  const leftMargin=section?100:200, rightMargin=80;
  const structureWidth=extentX*modelScale;
  const width=Math.ceil(leftMargin+structureWidth+rightMargin);
  const plotLeft=leftMargin+(width-leftMargin-rightMargin-structureWidth)/2;
  const plotTop=82;
  const plotBottom=plotTop+extentY*modelScale;
  const point=(joint:{x:number;y:number}):Point=>({x:plotLeft+(joint.x-minX)*modelScale,y:plotBottom-(joint.y-minY)*modelScale});
  const points:Record<string,Point>=Object.fromEntries(problem.joints.map(joint=>[joint.id,point(joint)]));
  const extensionObstacles=problem.supports.map(s=>{
    const p=points[s.joint];
    return {left:p.x-50,right:p.x+50,top:p.y-50,bottom:p.y+50};
  });
  for(const load of problem.loads){
    const p=points[load.joint];
    if(load.fx>0)extensionObstacles.push({left:p.x-57,right:p.x,top:p.y-10,bottom:p.y+10});
  }
  const required=reactionsOnly?reactionStations(problem):null;
  const yStations=required?.y??visibleJoints;
  const levelBaseline=plotBottom-(Math.min(...yStations.map(j=>j.y))-minY)*modelScale;
  const verticalPlan=section?{levels:[] as number[],segments:[] as Segment[],labels:[] as DimensionLabel[]}
    :buildVerticalDimensionPlan(yStations,plotLeft,levelBaseline,modelScale,extensionObstacles,
      required?[]:problem.members);
  const dimensionY=plotBottom+105;
  const dimensionStations=required?[...new Set(required.x.map(j=>j.x))].sort((a,b)=>a-b):stations;
  const lowerRow=dimensionStations.map(x=>visibleJoints.filter(j=>j.x===x).reduce((a,b)=>a.y<b.y?a:b));
  const visibleMembers=problem.members.filter(member=>!sectionJoints||(sectionJoints.has(member.start)&&sectionJoints.has(member.end)));
  const memberSegments:Segment[]=visibleMembers.map(member=>({a:points[member.start],b:points[member.end]}));
  const dimensionSegments:Segment[]=[...verticalPlan.segments];
  const dimensionLabels:DimensionLabel[]=[...verticalPlan.labels];
  if (!section) {
    const runs:{start:number;end:number;length:number;count:number}[]=[];
    lowerRow.slice(0,-1).forEach((joint,index)=>{
      const next=lowerRow[index+1],a=points[joint.id],b=points[next.id];
      const label=`${Number(Math.abs(next.x-joint.x).toFixed(6)).toString()} m`;
      const extensionY=plotBottom+72;
      dimensionSegments.push({a:{x:a.x,y:extensionY},b:{x:a.x,y:dimensionY}},
        {a:{x:b.x,y:extensionY},b:{x:b.x,y:dimensionY}},
        {a:{x:a.x,y:dimensionY},b:{x:b.x,y:dimensionY}});
      const span=next.x-joint.x, last=runs[runs.length-1];
      const crowded=b.x-a.x<measureTextWidth(label,DIAGRAM_TYPE.dimension.font,DIAGRAM_TYPE.dimension.size)+8;
      if((crowded || controls) && last && Math.abs(last.length-span)<1e-8){last.end=b.x;last.count++;}
      else runs.push({start:a.x,end:b.x,length:span,count:1});
    });
    for(const run of runs){
      const label=(run.count>1?`${run.count} × `:'')+`${Number(run.length.toFixed(6))} m`;
      const x=(run.start+run.end)/2;
      let y=dimensionY+27;
      const box=()=>textRect(x,y,label,DIAGRAM_TYPE.dimension.font,DIAGRAM_TYPE.dimension.size,'middle');
      let rect=box();
      while(dimensionLabels.some(d=>d.rect.right+3>rect.left && rect.right+3>d.rect.left &&
        d.rect.bottom+3>rect.top && rect.bottom+3>d.rect.top)){
        y+=DIAGRAM_TYPE.dimension.size*1.6;rect=box();
      }
      dimensionLabels.push({text:label,x,y,anchor:'middle',rect});
    }
  }
  const height=Math.max(dimensionY+67,...dimensionLabels.map(d=>d.rect.bottom+18));
  const supports=problem.supports.filter(support=>!sectionJoints||sectionJoints.has(support.joint));
  const supportSegments:Segment[]=supports.flatMap(support=>{
    const p=points[support.joint];
    const theta=-(support.surface_deg??0)*Math.PI/180;
    const local=(x:number,y:number)=>({x:p.x+x*Math.cos(theta)-y*Math.sin(theta),
                                       y:p.y+x*Math.sin(theta)+y*Math.cos(theta)});
    return [{a:local(-25,42),b:local(25,42)},{a:local(-16,33),b:local(0,8)},
            {a:local(0,8),b:local(16,33)},{a:local(-16,33),b:local(16,33)}];
  });

  const allLoads=problem.loads.map((load,index)=>({load,number:index+1}))
    .filter(({load})=>(!sectionJoints||sectionJoints.has(load.joint))&&Math.hypot(load.fx,load.fy)>0);
  const forces:Force[]=allLoads.map(({load,number})=>{
    const p=points[load.joint],magnitude=Math.hypot(load.fx,load.fy),ux=load.fx/magnitude,uy=-load.fy/magnitude;
    const obstacles=[...memberSegments,...supportSegments,...dimensionSegments];
    const at=(along:number,offset:number)=>({x:p.x+ux*along-uy*offset,y:p.y+uy*along+ux*offset});
    if(problem.supports.some(s=>s.surface_deg!=null))return {load,number,start:at(-54,0),end:at(-9,0),text:directionSymbol(number)};
    for(const offset of [0,22,-22,36,-36]){
      for(const inward of [true,false]){
        const start=at(inward?-54:9,offset),end=at(inward?-9:54,offset);
        const near=at(inward?-17:17,offset),far=inward?start:end;
        const bounds={left:Math.min(near.x,far.x),right:Math.max(near.x,far.x),
                      top:Math.min(near.y,far.y),bottom:Math.max(near.y,far.y)};
        if(obstacles.some(s=>segmentRectGap(s,bounds)<7))continue;
        return {load,number,start,end,text:directionSymbol(number),
                leader:offset?{a:p,b:inward?end:start}:undefined};
      }
    }
    return {load,number,start:at(-54,0),end:at(-9,0),text:directionSymbol(number)};
  });
  const reactionArrows=reactions&&(section||showReactions)?supports.flatMap(support=>{
    const p=points[support.joint];
    const angle=(support.surface_deg??0)*Math.PI/180;
    const axes:[string,number,number][]=support.kind==='pin'?[['x',1,0],['y',0,1]]:
      [[support.surface_deg==null?'y':'n',-Math.sin(angle),Math.cos(angle)]];
    return axes.flatMap(([axis,nx,ny])=>{
      const key=`R${support.joint}${axis}`, value=reactions[key]??0;
      if(Math.abs(value)<1e-8)return [];
      const ux=nx*Math.sign(value),uy=-ny*Math.sign(value);
      // A wall reaction and an exposed bar can share the same line of action.
      // Approach the support from the other side when the outward ray is occupied.
      const bars=problem.members.filter(m=>m.start===support.joint||m.end===support.joint);
      const inward=bars.some(m=>{
        const q=points[m.start===support.joint?m.end:m.start];
        const dx=q.x-p.x,dy=q.y-p.y;
        return dx*ux+dy*uy>0 && Math.abs(dx*uy-dy*ux)<0.05*Math.hypot(dx,dy);
      });
      const at=(d:number)=>({x:p.x+ux*d,y:p.y+uy*d});
      return [{key,text:key,kind:'reaction' as const,start:at(inward?-52:8),end:at(inward?-8:52)}];
    });
  }):[];
  const cutArrows=section?.member_ids.flatMap(id=>{
    const member=problem.members.find(candidate=>candidate.id===id);
    if (!member) return [];
    const jointId=sectionJoints?.has(member.start)?member.start:member.end;
    const start=points[jointId],other=points[jointId===member.start?member.end:member.start];
    const length=Math.hypot(other.x-start.x,other.y-start.y)||1;
    const end={x:start.x+(other.x-start.x)/length*48,y:start.y+(other.y-start.y)/length*48};
    return [{key:`cut-${id}`,text:`F${member.start}${member.end}`,kind:'section' as const,start,end}];
  })??[];
  const forceSegments:Segment[]=forces.map(force=>({a:force.start,b:force.end}));
  const otherArrowSegments:Segment[]=[...reactionArrows,...cutArrows].map(arrow=>({a:arrow.start,b:arrow.end}));
  const baseSegments=[...memberSegments,...supportSegments,...dimensionSegments,...forces.flatMap(f=>f.leader?[f.leader]:[]),...forceSegments,...otherArrowSegments];
  const dimensionRects=[...dimensionLabels.map(label=>label.rect), ...visibleJoints.map(j=>{
    const p=points[j.id];return {left:p.x-7,right:p.x+7,top:p.y-7,bottom:p.y+7};
  })];

  // Place joint names first: students need these to identify the structure and its members.
  const jointPlacements:Record<string,Candidate>={};
  const occupiedJointRects:Rect[]=[];
  for (const joint of visibleJoints) {
    const p=points[joint.id];
    const {font,size}=DIAGRAM_TYPE.joint;
    const preferred=joint.y===minY ? Math.PI/2 : -Math.PI/2;
    const candidates=[16,20,24,30].flatMap(radius=>Array.from({length:16},(_,i)=>{
      const angle=preferred+Math.PI/8*Math.ceil(i/2)*(i%2?1:-1);
      return textCandidate(p,joint.id,font,size,radius*Math.cos(angle),
                           radius*Math.sin(angle)+size*.35,'middle');
    }));
    const chosen=pickCandidate(candidates,width,height,baseSegments,[...dimensionRects,...occupiedJointRects]);
    jointPlacements[joint.id]=chosen;
    occupiedJointRects.push(chosen.rect);
  }

  const arrowLabels:ArrowLabel[]=[
    ...forces.map(force=>({key:`force-${force.number}`,kind:'applied' as const,number:force.number,text:force.text,
      segment:{a:force.start,b:force.end},candidates:[] as Candidate[]})),
    ...reactionArrows.map(arrow=>({key:arrow.key,kind:arrow.kind,text:arrow.text,segment:{a:arrow.start,b:arrow.end},candidates:[] as Candidate[]})),
    ...cutArrows.map(arrow=>({key:arrow.key,kind:arrow.kind,text:arrow.text,segment:{a:arrow.start,b:arrow.end},candidates:[] as Candidate[]})),
  ];
  const occupiedArrowLabelRects:Rect[]=[];
  for (const label of arrowLabels) {
    const font=DIAGRAM_TYPE.force.font;
    const size=DIAGRAM_TYPE.force.size;
    const widthText=measureTextWidth(label.text,font,size);
    const reference=label.kind==='applied' && problem.supports.some(s=>s.surface_deg!=null)
      ? {a:label.segment.a,b:{x:label.segment.a.x+(label.segment.b.x-label.segment.a.x)*.35,
                             y:label.segment.a.y+(label.segment.b.y-label.segment.a.y)*.35}} : label.segment;
    const candidateList=arrowTextCandidates(reference,label.text,font,size);
    // Use font metrics for force IDs and keep the boxes tight around the visible glyphs.
    label.candidates=candidateList.map(candidate=>{
      const top=candidate.anchor.y-size;
      return {...candidate,rect:{left:candidate.anchor.x-widthText/2-3,right:candidate.anchor.x+widthText/2+3,
        top,bottom:top+size*1.4}};
    });
    const geometryAndArrows=[...memberSegments,...supportSegments,...dimensionSegments,...forces.flatMap(f=>f.leader?[f.leader]:[]),...forceSegments,...otherArrowSegments];
    const chosen=pickCandidate(label.candidates,width,height,geometryAndArrows,
      [...dimensionRects,...occupiedJointRects,...occupiedArrowLabelRects]);
    label.chosen=chosen;
    occupiedArrowLabelRects.push(chosen.rect);
  }
  const forceLegend=allLoads.map(({load,number})=>({number,text:directionSymbol(number),
    magnitude:Math.hypot(load.fx,load.fy),direction:forceDirection(load)}));

  return (
    <div className="truss-diagram">
      {forceLegend.length>0&&<section className="force-legend" aria-label="Applied force legend">
        <h3 style={{font:DIAGRAM_TYPE.legend.font}}>Applied forces</h3>
        <div className="force-legend-grid">
          {forceLegend.map(force=><div className="force-legend-item" key={force.number}>
            <span className="force-legend-id" style={{font:DIAGRAM_TYPE.force.font}}>F<sub style={{fontSize:DIAGRAM_TYPE.force.subscript}}>{force.number}</sub></span>
            <span className="force-legend-magnitude">{unknownLoad?'P (unknown)':force.magnitude.toFixed(1)+' kN'}</span>
            <span className="force-legend-direction">{force.direction}</span>
          </div>)}
        </div>
      </section>}
      {supports.some(s=>s.surface_deg!=null)&&<div className="support-note">{supports.map(s=>
        <span key={s.joint}>{s.kind} at {s.joint}: surface {s.surface_deg}&deg; from +x. </span>)}</div>}
      {section&&!joint&&<p className="support-note">Retained joints {section.joint_ids.join(', ')}. Take moments about {section.pivot_joint}. Cut forces point in assumed tension.</p>}
      {!controls&&<button type="button" className="hint-button" aria-pressed={enlarged} onClick={()=>setEnlarged(!enlarged)}>{enlarged ? "Fit diagram" : "Enlarge diagram"}</button>}
      <div className={enlarged?"diagram-scroll":"diagram-scroll diagram-fit"}>
        <DrawingView width={width} height={height} controls={controls}
          label={joint?'Free-body diagram of joint '+joint+', assuming tension in its members':section?'Free-body diagram of the isolated truss section':showReactions?'Truss free-body diagram with support reactions and applied loads':'Truss diagram with labeled joints, applied force identifiers, supports and dimensions'}>
          <DiagramMarkers id={markerId}/>

          {problem.members.filter(member=>!sectionJoints||(sectionJoints.has(member.start)&&sectionJoints.has(member.end))).map(member=>{
            const visible=sectionJoints?problem.members.filter(m=>sectionJoints.has(m.start)&&sectionJoints.has(m.end)):problem.members;
            const gapSegments=barSegments(member,visible,points,problem.non_joint_crossings);
            return <g key={member.id} data-edge={member.start+member.end} data-ends={member.start+" "+member.end}>{gapSegments.map(({a:start,b:end},index)=><g key={index}>
              <line className="member-outline" x1={start.x} y1={start.y} x2={end.x} y2={end.y}/>
              <line className="member-fill" x1={start.x} y1={start.y} x2={end.x} y2={end.y}/>
            </g>)}</g>;
          })}

          {!reactions&&supports.map(support=>{
            const p=points[support.joint];
            return <SupportSymbol key={support.joint} point={p} kind={support.kind} angle={support.surface_deg??0} at={support.joint}/>;
          })}

          {forces.map(f=>f.leader&&<line key={f.number} className="extension" strokeDasharray="2 2"
            x1={f.leader.a.x} y1={f.leader.a.y} x2={f.leader.b.x} y2={f.leader.b.y}/>)}
          {forces.map(force=><line key={`arrow-${force.number}`} data-owner={force.load.joint} data-joint={force.load.joint} className="load" x1={force.start.x} y1={force.start.y} x2={force.end.x} y2={force.end.y} markerEnd={`url(#${markerId}-load)`}/>)}
          {reactionArrows.map(arrow=><line key={arrow.key} className="reaction" x1={arrow.start.x} y1={arrow.start.y} x2={arrow.end.x} y2={arrow.end.y} markerEnd={`url(#${markerId}-load)`}/>)}
          {section&&!joint&&cutArrows.map(arrow=>{
            const dx=(arrow.end.x-arrow.start.x)/48,dy=(arrow.end.y-arrow.start.y)/48;
            const x=arrow.start.x+dx*22,y=arrow.start.y+dy*22;
            return <line key={arrow.key+'-cut'} className="extension" x1={x-dy*7} y1={y+dx*7} x2={x+dy*7} y2={y-dx*7}/>;
          })}
          {cutArrows.map(arrow=><line key={arrow.key} className="cut-force" x1={arrow.start.x} y1={arrow.start.y} x2={arrow.end.x} y2={arrow.end.y} markerEnd={`url(#${markerId}-load)`}/>)}

          {visibleJoints.map(joint=>{
            const p=points[joint.id];
            return <g key={joint.id}><circle className="joint" data-node={joint.id} data-joint={joint.id} cx={p.x} cy={p.y} r="7"/></g>;
          })}

          {jointPlacements&&visibleJoints.map(joint=>{
            const placement=jointPlacements[joint.id];
            return <text key={`joint-label-${joint.id}`} data-node={joint.id} className="joint-label" style={{font:DIAGRAM_TYPE.joint.font}} textAnchor={placement.textAnchor}
              x={placement.anchor.x} y={placement.anchor.y}>{joint.id}</text>;
          })}
          {arrowLabels.map(label=>{
            const chosen=label.chosen;
            if (!chosen) return null;
            return <text key={`label-${label.key}`} className={label.kind==='applied'?'force-id-label':'force-reference-label'} style={{font:DIAGRAM_TYPE.force.font}}
              textAnchor={chosen.textAnchor} x={chosen.anchor.x} y={chosen.anchor.y}>
              {label.kind==='applied'?<>F<tspan baselineShift="sub" fontSize={DIAGRAM_TYPE.force.subscript}>{label.number}</tspan></>:label.kind==='section'?<>F<tspan baselineShift="sub" fontSize={DIAGRAM_TYPE.force.subscript}>{label.text.slice(1)}</tspan></>:label.text}
            </text>;
          })}

          {!section&&<>
            {lowerRow.slice(0,-1).map((joint,index)=>{
              const next=lowerRow[index+1],a=points[joint.id],b=points[next.id],extensionY=plotBottom+72;
              return <g key={`horizontal-dim-${joint.id}`}>
                <line className="extension" x1={a.x} y1={extensionY} x2={a.x} y2={dimensionY}/>
                <line className="extension" x1={b.x} y1={extensionY} x2={b.x} y2={dimensionY}/>
                <line className="dimension" x1={a.x} y1={dimensionY} x2={b.x} y2={dimensionY}
                  markerStart={`url(#${markerId}-dimension)`} markerEnd={`url(#${markerId}-dimension)`}/>
              </g>;
            })}
            {verticalPlan.segments.map((segment,index)=>{
              const isDimensionLine=Math.abs(segment.a.x-segment.b.x)<1e-9;
              return <line key={`vertical-dim-${index}`} className={isDimensionLine?'dimension':'extension'}
                x1={segment.a.x} y1={segment.a.y} x2={segment.b.x} y2={segment.b.y}
                markerStart={isDimensionLine?`url(#${markerId}-dimension)`:undefined}
                markerEnd={isDimensionLine?`url(#${markerId}-dimension)`:undefined}/>;
            })}
            {dimensionLabels.map((label,index)=><text key={`dimension-label-${index}`} className="dimension-label" style={{font:DIAGRAM_TYPE.dimension.font}}
              textAnchor={label.anchor} x={label.x} y={label.y}>{label.text}</text>)}
          </>}
        </DrawingView>
      </div>
      {!section && <details className="coordinates">
        <summary>Joint coordinates (m)</summary>
        <table><thead><tr><th>Joint</th><th>x</th><th>y</th></tr></thead>
          <tbody>{visibleJoints.map(j=><tr key={j.id}><th>{j.id}</th><td>{j.x}</td><td>{j.y}</td></tr>)}</tbody>
        </table>
      </details>}
    </div>
  );
});
