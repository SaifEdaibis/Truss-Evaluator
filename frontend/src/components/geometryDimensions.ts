import type {Problem} from '../api';
import { DIAGRAM_TYPE, measureTextWidth, rectGap, type Rect, type Segment } from './diagramLayout';

export type DimensionLabel = { text: string; x: number; y: number; anchor: 'start'|'middle'|'end'; rect: Rect };
export type VerticalDimensionPlan = { levels: number[]; segments: Segment[]; labels: DimensionLabel[] };
type Joint = {id:string;x:number;y:number};
type Bar = {start:string;end:string};

/** Find uninterrupted inclined chains through each joint. Two known end
 * elevations and the dimensioned x stations determine every point between. */
function necessaryLevels(joints:ReadonlyArray<Joint>,bars:ReadonlyArray<Bar>):number[] {
  const levels=[...new Set(joints.map(j=>j.y))].sort((a,b)=>a-b);
  if(levels.length<=2 || !bars.length)return levels;
  const byId=new Map(joints.map(j=>[j.id,j]));
  const adjacent=new Map(joints.map(j=>[j.id,[] as Joint[]]));
  for(const bar of bars){
    adjacent.get(bar.start)!.push(byId.get(bar.end)!);
    adjacent.get(bar.end)!.push(byId.get(bar.start)!);
  }
  const ends=(origin:Joint,dx:number,dy:number)=>{
    let at=origin;
    while(true){
      const next=adjacent.get(at.id)!.find(p=>{
        const x=p.x-at.x,y=p.y-at.y;
        return dx*x+dy*y>0 && Math.abs(dx*y-dy*x)<1e-9;
      });
      if(!next)return at;
      at=next;
    }
  };
  const bounds=joints.map(j=>adjacent.get(j.id)!.flatMap(p=>{
    const dx=p.x-j.x,dy=p.y-j.y;
    if(!dx||!dy)return [];
    const a=ends(j,dx,dy), b=ends(j,-dx,-dy);
    return b===j?[]:[[a.y,b.y]];
  }));
  const kept=new Set(levels);
  for(const level of levels.slice(1,-1)){
    kept.delete(level);
    const recoverable=joints.every((j,i)=>kept.has(j.y)||bounds[i].some(([a,b])=>kept.has(a)&&kept.has(b)));
    if(!recoverable)kept.add(level);
  }
  return levels.filter(level=>kept.has(level));
}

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
  joints:ReadonlyArray<Joint>,plotLeft:number,plotBottom:number,scale:number,
  obstacles:ReadonlyArray<Rect> = [],
  bars:ReadonlyArray<Bar> = [],
):VerticalDimensionPlan {
  const levels=necessaryLevels(joints,bars);
  if (levels.length<2) return {levels,segments:[],labels:[]};

  const dimensionX=plotLeft-70;
  const screenY=(elevation:number)=>plotBottom-(elevation-levels[0])*scale;
  const segments:Segment[]=[];
  const labels:DimensionLabel[]=[];
  levels.forEach(elevation=>{
    const y=screenY(elevation);
    const extensionEnd=Math.min(plotLeft-8,...obstacles.filter(r=>y>=r.top && y<=r.bottom).map(r=>r.left-3));
    segments.push({a:{x:dimensionX,y},b:{x:extensionEnd,y}});
  });
  for (let index=1;index<levels.length;index+=1) {
    const lower=levels[index-1],upper=levels[index];
    const yLower=screenY(lower),yUpper=screenY(upper);
    segments.push({a:{x:dimensionX,y:yLower},b:{x:dimensionX,y:yUpper}});
    const text=formatLength(upper-lower);
    // Use a second text track only for crowded intervals. This keeps labels
    // legible without adding another dimension line or reducing font size.
    const x=dimensionX-9;
    const y=(yLower+yUpper)/2+DIAGRAM_TYPE.dimension.size*.35;
    let textX=x, box=labelRect(x,y,text);
    while(labels.some(label=>rectGap(label.rect,box)<3)){
      textX-=box.right-box.left+9;
      box=labelRect(textX,y,text);
    }
    labels.push({text,x:textX,y,anchor:'end',rect:box});
  }
  return {levels,segments,labels};
}
/** Taking moments about the pin eliminates both pin reactions. A vertical
 * force needs only an x arm, and a horizontal force needs only a y arm.
 * This reduction applies exclusively to whole-truss reaction questions. */
export function reactionStations(p:Problem){
 const pin=p.supports.find(s=>s.kind==='pin'),bearing=p.supports.find(s=>s.kind!=='pin');
 if(!pin||!bearing||p.supports.length!==2)return null;
 const horizontal=new Set([pin.joint]),vertical=new Set([pin.joint]);
 for(const load of p.loads){
  if(load.fy)horizontal.add(load.joint);
  if(load.fx)vertical.add(load.joint);
 }
 const a=(bearing.surface_deg??0)*Math.PI/180;
 if(Math.abs(Math.cos(a))>1e-9)horizontal.add(bearing.joint);
 if(Math.abs(Math.sin(a))>1e-9)vertical.add(bearing.joint);
 return {x:p.joints.filter(j=>horizontal.has(j.id)),y:p.joints.filter(j=>vertical.has(j.id))};
}
