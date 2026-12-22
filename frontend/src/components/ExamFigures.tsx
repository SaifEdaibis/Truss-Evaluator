import {useId} from 'react';
import type {Beam, SectionSketch} from '../api';

export function BeamFigure({beam:b}:{beam:Beam}){
  const id=useId();
  const x=58, end=438, y=103;
  const station=x+(end-x)*b.station/b.span;
  return <figure className="exam-figure"><figcaption>Load-transfer beam</figcaption>
    <svg viewBox="0 0 496 172" role="img" aria-label={`Simply supported beam spanning ${b.span} metres from ${b.left} to ${b.right}`}>
      <defs><marker id={id} orient="auto" refX="7" refY="4" markerWidth="5" markerHeight="5" viewBox="0 0 8 8"><path d="M0 0L8 4L0 8Z"/></marker></defs>
      {b.udl>0&&<g><text x={x} y="23">{b.udl} kN/m over full span</text><path d={`M${x} 62H${end}`} stroke="#222"/>
      {Array.from({length:11},(_,i)=>{const at=x+i*(end-x)/10;
        if(b.point && Math.abs(at-station)<8)return null;
        return <line key={i} x1={at} x2={at} y1="62" y2="98" stroke="#222" strokeWidth="1.5" markerEnd={`url(#${id})`}/>})}</g>}
      {b.point>0&&<g><line x1={station} x2={station} y1="43" y2="97" stroke="#111" strokeWidth="2.8" markerEnd={`url(#${id})`}/>
        <text x={station} y="39" textAnchor="middle">{b.point} kN</text></g>}
      <rect x={x} y={y-3} width={end-x} height="6" fill="#888" stroke="#222"/>
      {[x,end].map((at,i)=><g key={at}><path d={`M${at} 108l-9 13h18z`} fill="white" stroke="#222"/>
      {i===1&&[at-4,at+4].map(cx=><circle key={cx} cx={cx} cy="124" r="2" stroke="#222" fill="white"/>)}
      <text x={at} y="146" textAnchor="middle">{i?b.right:b.left}</text></g>)}
      <text x="248" y="138" textAnchor="middle">Span {b.span} m</text>
      {b.point>0&&<text x="248" y="162" textAnchor="middle">Point load {b.station} m from {b.left}</text>}
    </svg></figure>;
}

export function SectionFigure({section:s}:{section:SectionSketch}){
  const circ=s.kind==='circle'||s.kind==='tube';
  const hollow=['tube','square tube','rectangular tube','built-up box'].includes(s.kind);
  const isI=s.kind==='I-section';
  const size=s.size===null?'?':s.size+' mm';
  const wall=s.variable.endsWith('thickness');
  const square=s.kind.includes('square');
  const outerWidth=wall?s.width:(s.size??(s.depth||80)*.65);
  const outerHeight=circ||square?outerWidth:s.depth;
  const scale=Math.min(112/outerWidth,90/outerHeight);
  const w=outerWidth*scale,h=outerHeight*scale,x=85-w/2,y=70-h/2;
  const thickness=(s.size??Math.min(outerWidth,outerHeight)*.075)*scale;
  const flange=isI||s.kind==='built-up box'?s.flange*scale:thickness;
  const shoulder=(w-thickness)/2;
  const dim=(symbol:string,value:number)=>symbol+' = '+value+' mm';
  const labels=[s.variable+' = '+size];
  if(wall)labels.push(dim(circ?'outer diameter D':'outer width b',s.width));
  if(!circ && (wall||s.kind==='rectangle') && s.kind!=='square tube')labels.push(dim('depth h',s.depth));
  if(s.kind==='built-up box'||isI)labels.push(dim('flange f',s.flange));
  return <figure className="exam-figure"><figcaption>Member cross-section · {s.kind}</figcaption>
    <svg viewBox="0 0 410 140" role="img" aria-label={s.kind+' section. '+labels.join(', ')}>
      <g stroke="#202020" strokeWidth="1.5" fill="#aaa">
        {circ?<><circle cx={x+w/2} cy={y+h/2} r={w/2}/>{hollow&&<circle cx={x+w/2} cy={y+h/2} r={w/2-thickness} fill="white"/>}</>
         :isI?<path d={`M${x} ${y}h${w}v${flange}h${-shoulder}v${h-2*flange}h${shoulder}v${flange}h${-w}v${-flange}h${shoulder}v${2*flange-h}h${-shoulder}z`}/>
         :<><rect x={x} y={y} width={w} height={h}/>{hollow&&<rect x={x+thickness} y={y+flange} width={w-2*thickness} height={h-2*flange} fill="white"/>}
         {s.kind==='built-up box'&&[y+flange,y+h-flange].map(yy=><line key={yy} x1={x} x2={x+w} y1={yy} y2={yy}/>)}</>}
      </g>
      {labels.map((label,i)=><text key={label} x="166" y={40+23*i}>{label}</text>)}
    </svg></figure>;
}
