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

/** Dense line sampling gives stable text-to-member clearance for horizontal, vertical and inclined bars. */
export function segmentRectGap(segment: Segment, rect: Rect): number {
  let best = Infinity;
  const length = Math.hypot(segment.b.x-segment.a.x, segment.b.y-segment.a.y);
  const samples = Math.max(16, Math.ceil(length/5));
  for (let index = 0; index <= samples; index += 1) {
    const t = index/samples;
    const x = segment.a.x+(segment.b.x-segment.a.x)*t;
    const y = segment.a.y+(segment.b.y-segment.a.y)*t;
    best = Math.min(best, Math.hypot(Math.max(rect.left-x,0,x-rect.right), Math.max(rect.top-y,0,y-rect.bottom)));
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

