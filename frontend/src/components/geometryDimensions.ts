import { DIAGRAM_TYPE, measureTextWidth, type Rect, type Segment } from './diagramLayout';

export type DimensionLabel = { text: string; x: number; y: number; anchor: 'start'|'middle'|'end'; rect: Rect };
export type VerticalDimensionPlan = { levels: number[]; segments: Segment[]; labels: DimensionLabel[] };

function formatLength(value:number):string {
  return `${Number(value.toFixed(6)).toString()} m`;
}

function labelRect(x:number,y:number,text:string):Rect {
  const width=measureTextWidth(text,DIAGRAM_TYPE.dimension.font,DIAGRAM_TYPE.dimension.size)+6;
  return {left:x-width,right:x,top:y-DIAGRAM_TYPE.dimension.size,bottom:y+DIAGRAM_TYPE.dimension.size*.35};
}

/**
 * A minimal chain dimension for every distinct joint elevation. Each segment
 * starts at the preceding level, so no height is redundantly measured from
 * the baseline. One shared external dimension line serves every truss family.
 */
export function buildVerticalDimensionPlan(
  joints:ReadonlyArray<{x:number;y:number}>,plotLeft:number,plotBottom:number,scale:number,
):VerticalDimensionPlan {
  const sorted=[...joints].map(joint=>joint.y).sort((a,b)=>a-b);
  const levels:number[]=[];
  for (const elevation of sorted) {
    if (!levels.length||Math.abs(elevation-levels[levels.length-1])>1e-7) levels.push(elevation);
  }
  if (levels.length<2) return {levels,segments:[],labels:[]};

  const dimensionX=plotLeft-24;
  const extensionEnd=plotLeft-8;
  const screenY=(elevation:number)=>plotBottom-(elevation-levels[0])*scale;
  const segments:Segment[]=[];
  const labels:DimensionLabel[]=[];
  levels.forEach(elevation=>{
    const y=screenY(elevation);
    segments.push({a:{x:dimensionX,y},b:{x:extensionEnd,y}});
  });
  for (let index=1;index<levels.length;index+=1) {
    const lower=levels[index-1],upper=levels[index];
    const yLower=screenY(lower),yUpper=screenY(upper);
    segments.push({a:{x:dimensionX,y:yLower},b:{x:dimensionX,y:yUpper}});
    const text=formatLength(upper-lower);
    // Alternate the two text tracks. This keeps adjacent short chain labels
    // legible without adding another dimension line or reducing font size.
    const x=dimensionX-10-(index%2)*68;
    const y=(yLower+yUpper)/2+DIAGRAM_TYPE.dimension.size*.35;
    labels.push({text,x,y,anchor:'end',rect:labelRect(x,y,text)});
  }
  return {levels,segments,labels};
}

