import type {Point} from './diagramLayout';

export function DiagramMarkers({id}:{id:string}){
  return <defs>
    <marker id={id+'-load'} viewBox="0 0 12 12" refX="10" refY="6" markerWidth="8" markerHeight="8" orient="auto">
      <path d="M0 0L12 6L0 12z" fill="#111"/>
    </marker>
    <marker id={id+'-dimension'} viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0 0L10 5L0 10z" fill="#444"/>
    </marker>
  </defs>;
}

export function SupportSymbol({point:p,kind,angle,at}:{point:Point;kind:string;angle:number;at:string}){
  return <g data-owner={at} transform={`rotate(${-angle} ${p.x} ${p.y})`}>
    {kind==='fixed'?<g stroke="#354345" strokeWidth="2">
      <line x1={p.x-21} x2={p.x+21} y1={p.y} y2={p.y}/>
      {[-18,-9,0,9,18].map(d=><path key={d} d={`M${p.x+d} ${p.y}l-7 9`}/>)}
    </g>:<>
      <path className={kind==='pin'?'pin':'roller'} d={`M${p.x} ${p.y+8}l-16 25h32z`}/>
      {kind==='rocker'&&<path className="roller" d={`M${p.x-16} ${p.y+33} Q${p.x} ${p.y+50} ${p.x+16} ${p.y+33} Z`}/>}
      {kind==='roller'&&<g className="rollers"><circle cx={p.x-7} cy={p.y+37} r="3"/><circle cx={p.x+7} cy={p.y+37} r="3"/></g>}
      <line className="ground" x1={p.x-25} y1={p.y+(kind==='pin'?33:42)} x2={p.x+25} y2={p.y+(kind==='pin'?33:42)}/>
    </>}
  </g>;
}
