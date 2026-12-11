import { useId, useState } from 'react';
import type { Problem, Section } from '../api';
import { arrowTextCandidates, candidateScore, DIAGRAM_TYPE, measureTextWidth, segmentRectGap,
  textCandidate, type Candidate, type Point, type Rect, type Segment } from './diagramLayout';
import { buildVerticalDimensionPlan, type DimensionLabel } from './geometryDimensions';

type Props = { problem: Problem; section?: Section; joint?: string; reactions?: Record<string, number>; showReactions?: boolean };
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

function candidateSet(point:Point,text:string,font:string,size:number,offsets:number[]):Candidate[] {
  const directions=[
    {dx:0,dy:-1,anchor:'middle' as const},{dx:1,dy:-.55,anchor:'start' as const},
    {dx:1,dy:.35,anchor:'start' as const},{dx:1,dy:.95,anchor:'start' as const},
    {dx:0,dy:1.2,anchor:'middle' as const},{dx:-1,dy:.95,anchor:'end' as const},
    {dx:-1,dy:.35,anchor:'end' as const},{dx:-1,dy:-.55,anchor:'end' as const},
  ];
  return offsets.flatMap((offset)=>directions.map((direction)=>textCandidate(point,text,font,size,
    direction.dx*offset,direction.dy*offset,direction.anchor)));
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

export function TrussDiagram({ problem, section, joint, reactions, showReactions=false }:Props) {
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
  const leftMargin=section?76:144, rightMargin=80;
  const structureWidth=extentX*modelScale;
  const width=Math.ceil(leftMargin+structureWidth+rightMargin);
  const plotLeft=leftMargin+(width-leftMargin-rightMargin-structureWidth)/2;
  const plotTop=82;
  const plotBottom=plotTop+extentY*modelScale;
  const verticalPlan=section?{levels:[] as number[],segments:[] as Segment[],labels:[] as DimensionLabel[]}
    :buildVerticalDimensionPlan(visibleJoints,plotLeft,plotBottom,modelScale);
  const dimensionY=plotBottom+82;
  const height=dimensionY+67;
  const point=(joint:{x:number;y:number}):Point=>({x:plotLeft+(joint.x-minX)*modelScale,y:plotBottom-(joint.y-minY)*modelScale});
  const points:Record<string,Point>=Object.fromEntries(problem.joints.map(joint=>[joint.id,point(joint)]));
  const lowerRow=visibleJoints.filter(joint=>Math.abs(joint.y-minY)<1e-8).sort((a,b)=>a.x-b.x);
  const visibleMembers=problem.members.filter(member=>!sectionJoints||(sectionJoints.has(member.start)&&sectionJoints.has(member.end)));
  const memberSegments:Segment[]=visibleMembers.map(member=>({a:points[member.start],b:points[member.end]}));
  const dimensionSegments:Segment[]=[...verticalPlan.segments];
  const dimensionLabels:DimensionLabel[]=[...verticalPlan.labels];
  if (!section) {
    lowerRow.slice(0,-1).forEach((joint,index)=>{
      const next=lowerRow[index+1],a=points[joint.id],b=points[next.id];
      const label=`${Number(Math.abs(next.x-joint.x).toFixed(6)).toString()} m`;
      const extensionY=Math.max(a.y,b.y)+44;
      dimensionSegments.push({a:{x:a.x,y:extensionY},b:{x:a.x,y:dimensionY}},
        {a:{x:b.x,y:extensionY},b:{x:b.x,y:dimensionY}},
        {a:{x:a.x,y:dimensionY},b:{x:b.x,y:dimensionY}});
      dimensionLabels.push({text:label,x:(a.x+b.x)/2,y:dimensionY+27,anchor:'middle',
        rect:textRect((a.x+b.x)/2,dimensionY+27,label,DIAGRAM_TYPE.dimension.font,DIAGRAM_TYPE.dimension.size,'middle')});
    });
  }
  const supports=problem.supports.filter(support=>!sectionJoints||sectionJoints.has(support.joint));
  const supportSegments:Segment[]=supports.flatMap(support=>{
    const p=points[support.joint];
    return [{a:{x:p.x-25,y:p.y+42},b:{x:p.x+25,y:p.y+42}},
      {a:{x:p.x-16,y:p.y+33},b:{x:p.x,y:p.y+8}},
      {a:{x:p.x,y:p.y+8},b:{x:p.x+16,y:p.y+33}}];
  });

  const allLoads=problem.loads.map((load,index)=>({load,number:index+1}))
    .filter(({load})=>(!sectionJoints||sectionJoints.has(load.joint))&&Math.hypot(load.fx,load.fy)>0);
  const forces:Force[]=allLoads.map(({load,number})=>{
    const p=points[load.joint],magnitude=Math.hypot(load.fx,load.fy),ux=load.fx/magnitude,uy=-load.fy/magnitude;
    const obstacles=[...memberSegments,...supportSegments,...dimensionSegments];
    const at=(along:number,offset:number)=>({x:p.x+ux*along-uy*offset,y:p.y+uy*along+ux*offset});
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
    const components=support.kind==='pin'
      ? [['x',reactions[`R${support.joint}x`]??0],['y',reactions[`R${support.joint}y`]??0]] as const
      : [['y',reactions[`R${support.joint}y`]??0]] as const;
    return components.filter(([,value])=>Math.abs(value)>1e-8).map(([axis,value])=>{
      const start={x:p.x+(axis==='y'?(support.kind==='pin'?-12:12):0),y:p.y+(axis==='x'?-9:0)};
      const end={x:start.x+(axis==='x'?Math.sign(value)*46:0),y:start.y+(axis==='y'?-Math.sign(value)*46:0)};
      return {key:`R${support.joint}${axis}`,text:`R${support.joint}${axis}`,kind:'reaction' as const,start,end};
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
  const momentCandidate=section&&!joint?pickCandidate(candidateSet(points[section.pivot_joint],`M_${section.pivot_joint} = 0`,
    DIAGRAM_TYPE.force.font,DIAGRAM_TYPE.force.size,[23,31]),width,height,baseSegments,dimensionRects):null;
  const occupiedJointRects:Rect[]=momentCandidate?[momentCandidate.rect]:[];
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
    const candidateList=arrowTextCandidates(label.segment,label.text,font,size);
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
            <span className="force-legend-magnitude">{force.magnitude.toFixed(1)} kN</span>
            <span className="force-legend-direction">{force.direction}</span>
          </div>)}
        </div>
      </section>}
      <button type="button" className="hint-button" aria-pressed={enlarged} onClick={()=>setEnlarged(!enlarged)}>{enlarged ? "Fit diagram" : "Enlarge diagram"}</button>
      <div className={enlarged?"diagram-scroll":"diagram-scroll diagram-fit"}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img"
          aria-label={joint?`Free-body diagram of joint ${joint}, assuming tension in its members`:section?'Free-body diagram of the isolated truss section':showReactions?'Truss free-body diagram with support reactions and applied loads':'Truss diagram with labeled joints, applied force identifiers, supports and dimensions'}
          className="diagram-svg" style={joint?{maxWidth:width}:undefined}>
          <defs>
            <marker id={`${markerId}-load`} viewBox="0 0 12 12" refX="10" refY="6" markerWidth="8" markerHeight="8" orient="auto">
              <path d="M0 0L12 6L0 12z" fill="#111"/>
            </marker>
            <marker id={`${markerId}-dimension`} viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M0 0L10 5L0 10z" fill="#444"/>
            </marker>
          </defs>

          {problem.members.filter(member=>!sectionJoints||(sectionJoints.has(member.start)&&sectionJoints.has(member.end))).map(member=>{
            const a=points[member.start],b=points[member.end],crossing=problem.non_joint_crossings?.find(pair=>pair.includes(member.id));
            const other=crossing&&problem.members.find(candidate=>candidate.id!==member.id&&crossing.includes(candidate.id));
            let gapSegments:[Point,Point][]=[[a,b]];
            if (other&&crossing?.[0]===member.id) {
              const c=points[other.start],d=points[other.end];
              const rx=b.x-a.x,ry=b.y-a.y,sx=d.x-c.x,sy=d.y-c.y,den=rx*sy-ry*sx;
              if (Math.abs(den)>1e-9) {
                const t=((c.x-a.x)*sy-(c.y-a.y)*sx)/den;
                if (t>0&&t<1) {const half=9/Math.hypot(rx,ry);gapSegments=[[a,{x:a.x+rx*(t-half),y:a.y+ry*(t-half)}],[{x:a.x+rx*(t+half),y:a.y+ry*(t+half)},b]];}
              }
            }
            return <g key={member.id}>{gapSegments.map(([start,end],index)=><g key={index}>
              <line className="member-outline" x1={start.x} y1={start.y} x2={end.x} y2={end.y}/>
              <line className="member-fill" x1={start.x} y1={start.y} x2={end.x} y2={end.y}/>
            </g>)}</g>;
          })}

          {supports.map(support=>{
            const p=points[support.joint];
            return <g key={support.joint}>
              <path className={support.kind==='pin'?'pin':'roller'} d={`M${p.x} ${p.y+8}l-16 25h32z`}/>
              {support.kind==='roller'&&<g className="rollers"><circle cx={p.x-7} cy={p.y+37} r="3"/><circle cx={p.x+7} cy={p.y+37} r="3"/></g>}
              <line className="ground" x1={p.x-25} y1={p.y+42} x2={p.x+25} y2={p.y+42}/>
            </g>;
          })}

          {forces.map(f=>f.leader&&<line key={f.number} className="extension" strokeDasharray="2 2"
            x1={f.leader.a.x} y1={f.leader.a.y} x2={f.leader.b.x} y2={f.leader.b.y}/>)}
          {forces.map(force=><line key={`arrow-${force.number}`} className="load" x1={force.start.x} y1={force.start.y} x2={force.end.x} y2={force.end.y} markerEnd={`url(#${markerId}-load)`}/>)}
          {reactionArrows.map(arrow=><line key={arrow.key} className="reaction" x1={arrow.start.x} y1={arrow.start.y} x2={arrow.end.x} y2={arrow.end.y} markerEnd={`url(#${markerId}-load)`}/>)}
          {cutArrows.map(arrow=><line key={arrow.key} className="cut-force" x1={arrow.start.x} y1={arrow.start.y} x2={arrow.end.x} y2={arrow.end.y} markerEnd={`url(#${markerId}-load)`}/>)}

          {visibleJoints.map(joint=>{
            const p=points[joint.id];
            return <g key={joint.id}><circle className="joint" cx={p.x} cy={p.y} r="7"/></g>;
          })}

          {jointPlacements&&visibleJoints.map(joint=>{
            const placement=jointPlacements[joint.id];
            return <text key={`joint-label-${joint.id}`} className="joint-label" style={{font:DIAGRAM_TYPE.joint.font}} textAnchor={placement.textAnchor}
              x={placement.anchor.x} y={placement.anchor.y}>{joint.id}</text>;
          })}
          {arrowLabels.map(label=>{
            const chosen=label.chosen;
            if (!chosen) return null;
            return <text key={`label-${label.key}`} className={label.kind==='applied'?'force-id-label':'force-reference-label'} style={{font:DIAGRAM_TYPE.force.font}}
              textAnchor={chosen.textAnchor} x={chosen.anchor.x} y={chosen.anchor.y}>
              {label.kind==='applied'?<>F<tspan baselineShift="sub" fontSize={DIAGRAM_TYPE.force.subscript}>{label.number}</tspan></>:label.text}
            </text>;
          })}

          {!section&&<>
            {lowerRow.slice(0,-1).map((joint,index)=>{
              const next=lowerRow[index+1],a=points[joint.id],b=points[next.id],extensionY=plotBottom+44;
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
          {section&&!joint&&<>
            <path className="moment-arrow" d={`M${points[section.pivot_joint].x+21} ${points[section.pivot_joint].y-5}A22 22 0 1 1 ${points[section.pivot_joint].x-5} ${points[section.pivot_joint].y-21}`} markerEnd={`url(#${markerId}-load)`}/>
            {momentCandidate&&<text className="force-reference-label" style={{font:DIAGRAM_TYPE.force.font}}
              textAnchor={momentCandidate.textAnchor} x={momentCandidate.anchor.x} y={momentCandidate.anchor.y}>M_{section.pivot_joint} = 0</text>}
          </>}
        </svg>
      </div>
      {!section && <details className="coordinates">
        <summary>Joint coordinates (m)</summary>
        <table><thead><tr><th>Joint</th><th>x</th><th>y</th></tr></thead>
          <tbody>{visibleJoints.map(j=><tr key={j.id}><th>{j.id}</th><td>{j.x}</td><td>{j.y}</td></tr>)}</tbody>
        </table>
      </details>}
    </div>
  );
}

