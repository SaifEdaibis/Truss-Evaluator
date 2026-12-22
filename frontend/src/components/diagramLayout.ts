import type {Problem} from '../api';
export type Point = { x: number; y: number };
export type Segment = { a: Point; b: Point };
export type Rect = { left: number; right: number; top: number; bottom: number };
export type Candidate = { anchor: Point; rect: Rect; textAnchor: 'start' | 'middle' | 'end' };

/** All values are CSS-pixel sizes because the SVG viewBox matches its pixel dimensions. */
export const DIAGRAM_TYPE = {
  joint: { size: 17, font: 'italic 600 17px Georgia, "Times New Roman", serif' },
  force: { size: 16, subscript: 12, font: '600 16px Inter, Arial, sans-serif' },
  dimension: { size: 16, font: '500 16px Inter, Arial, sans-serif' },
  legend: { size: 16, font: '500 16px Inter, Arial, sans-serif' },
};

let metricsContext: CanvasRenderingContext2D | null | undefined;

export function measureTextWidth(text: string, font: string, fallbackSize: number): number {
  if (typeof document !== 'undefined') {
    if (metricsContext === undefined) metricsContext = document.createElement('canvas').getContext('2d');
    if (metricsContext) {
      metricsContext.font = font;
      return metricsContext.measureText(text).width;
    }
  }
  return text.length * fallbackSize * 0.62;
}

export function rectGap(a: Rect, b: Rect): number {
  return Math.hypot(Math.max(a.left-b.right, b.left-a.right, 0), Math.max(a.top-b.bottom, b.top-a.bottom, 0));
}

/** Distance to a closed rectangle. Clip against its slabs to detect intersection,
 * then test the two endpoints and four corners for the nearest boundary pair. */
export function segmentRectGap({a,b}:Segment, rect:Rect):number {
  const dx=b.x-a.x, dy=b.y-a.y;
  const endpointGap=(p:Point)=>Math.hypot(Math.max(rect.left-p.x,0,p.x-rect.right),
                                          Math.max(rect.top-p.y,0,p.y-rect.bottom));
  let best=Math.min(endpointGap(a),endpointGap(b));
  if (!best) return 0;
  const lengthSquared=dx*dx+dy*dy;
  if (!lengthSquared) return best;
  let enter=0, exit=1;
  for(const [origin,delta,lower,upper] of [[a.x,dx,rect.left,rect.right],[a.y,dy,rect.top,rect.bottom]]){
    if(delta===0){
      if(origin<lower || origin>upper) exit=-1;
    }else{
      const t1=(lower-origin)/delta, t2=(upper-origin)/delta;
      enter=Math.max(enter,Math.min(t1,t2));
      exit=Math.min(exit,Math.max(t1,t2));
    }
  }
  if(enter<=exit) return 0;
  for(const x of [rect.left,rect.right]) for(const y of [rect.top,rect.bottom]){
    const t=Math.max(0,Math.min(1,((x-a.x)*dx+(y-a.y)*dy)/lengthSquared));
    best=Math.min(best,Math.hypot(x-a.x-t*dx,y-a.y-t*dy));
  }
  return best;
}

export function candidateScore(candidate: Candidate, width: number, height: number,
  segments: Segment[], occupied: Rect[], padding = 3): number {
  const { rect } = candidate;
  let score = Math.min(rect.left, width-rect.right, rect.top, height-rect.bottom);
  for (const segment of segments) score = Math.min(score, segmentRectGap(segment, rect)-padding);
  for (const other of occupied) score = Math.min(score, rectGap(rect, other)-padding);
  return score;
}

export function textCandidate(point: Point, text: string, font: string, size: number,
  offsetX: number, offsetY: number, anchor: Candidate['textAnchor']): Candidate {
  const width = measureTextWidth(text, font, size)+4;
  const height = size*1.35;
  const left = anchor === 'start' ? point.x+offsetX
    : anchor === 'end' ? point.x+offsetX-width : point.x+offsetX-width/2;
  const top = point.y+offsetY-size;
  return { anchor:{x:point.x+offsetX,y:point.y+offsetY}, textAnchor:anchor,
    rect:{left,right:left+width,top,bottom:top+height} };
}

/**
 * Candidate placements around an arrow, expressed in font-relative distances.
 * This gives dense diagrams more layout choices without changing text size.
 */
export function arrowTextCandidates(segment: Segment, text: string, font: string, size: number): Candidate[] {
  const dx=segment.b.x-segment.a.x,dy=segment.b.y-segment.a.y;
  const length=Math.hypot(dx,dy)||1;
  const midpoint={x:(segment.a.x+segment.b.x)/2,y:(segment.a.y+segment.b.y)/2};
  const tangent={x:dx/length,y:dy/length},normal={x:-dy/length,y:dx/length};
  const clearances=[.85,1.25,1.8,2.5,3.25].map(multiplier=>size*multiplier);
  const alongOffsets=[-0.65,0,.65].map(multiplier=>size*multiplier);
  return clearances.flatMap(clearance=>[-1,1].flatMap(side=>alongOffsets.map(along=>
    textCandidate(midpoint,text,font,size,
      normal.x*clearance*side+tangent.x*along,
      normal.y*clearance*side+tangent.y*along,'middle'))));
}

/** Open a gap only on the designated unconnected bar when both bars are visible. */
export function barSegments(m:Problem['members'][number],bars:Problem['members'],points:Record<string,Point>,crossings= [] as string[][]):Segment[]{
  const a=points[m.start],b=points[m.end],cross=crossings.find(pair=>pair[0]===m.id);
  const other=cross&&bars.find(candidate=>candidate.id===cross[1]);
  if(other){
    const c=points[other.start],d=points[other.end],rx=b.x-a.x,ry=b.y-a.y,sx=d.x-c.x,sy=d.y-c.y;
    const den=rx*sy-ry*sx,t=((c.x-a.x)*sy-(c.y-a.y)*sx)/den;
    if(Math.abs(den)>1e-9&&t>0&&t<1){
      const half=Math.min(9/Math.hypot(rx,ry),t/2,(1-t)/2);
      return [{a,b:{x:a.x+rx*(t-half),y:a.y+ry*(t-half)}},{a:{x:a.x+rx*(t+half),y:a.y+ry*(t+half)},b}];
    }
  }
  return [{a,b}];
}
