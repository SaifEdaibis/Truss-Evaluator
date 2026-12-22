// Run from frontend after installing a Chromium browser. Both servers are local.
import {verifyFrames} from './frames.mjs';
import {verifyLessons} from './lessons.mjs';
import {verifyReview} from './review.mjs';
import {verifyWorkspace} from './workspace.mjs';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdir } from 'node:fs/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium } from 'playwright-core';

const python = process.env.TEST_PYTHON || (process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python');
const api = 'http://127.0.0.1:18131';
const ui = 'http://127.0.0.1:15173';
const servers = [];
let browser;
try {
  for (const url of [api, ui]) {
    assert.equal(await fetch(url).then(()=>true,()=>false), false, 'Test port already occupied');
  }
  servers.push(spawn(python, ['-m','uvicorn','backend.main:app','--port','18131'], {
    cwd:'..', windowsHide:true, env:{...process.env,TRUSS_ALLOWED_ORIGINS:ui}
  }));
  servers.push(spawn(process.execPath,['node_modules/vite/bin/vite.js','--host','127.0.0.1','--port','15173','--strictPort'], {
    windowsHide:true, env:{...process.env,VITE_API_URL:api}
  }));
  for (const url of [api+'/openapi.json',ui]) {
    for (let i=0;i<100;i++){
      if(await fetch(url).then(r=>r.ok,()=>false)) break;
      await delay(100);
    }
    assert.ok((await fetch(url)).ok);
  }
  browser=await chromium.launch({channel:process.env.TEST_BROWSER || 'msedge',headless:true});
  const page=await browser.newPage();
  await mkdir('.artifacts',{recursive:true});
  await verifyFrames(page,ui);
  await verifyLessons(page,ui);
  await verifyWorkspace(browser,ui,api);
  await verifyReview(browser,ui);
  for (const width of [360,768,1280,1920]){
    await page.setViewportSize({width,height:900});
    const original=[['warren','easy'],['pratt','medium'],['howe','medium'],['gable','hard'],['polygonal','hard'],['crossing','hard'],['diamond','hard'],['k_braced','hard']];
    const added=['cantilever','overhang','inverted','bowstring','hybrid','irregular'];
    for(const [family,level,advanced] of [...added.map(f=>[f,'hard',true]),...original.map(pair=>[...pair,true]),...original.map(pair=>[...pair,false])]){
      const id=(advanced?'v2.42.':'v1.42.')+level+'.'+family+'.mixed';
      await page.goto(ui+'/?problem='+id);
      await page.getByRole('link',{name:id,exact:true}).waitFor();
      const svg=page.locator('.figure-wrap .diagram-svg').first();
      const legend=page.locator('.force-legend-direction');
      assert.deepEqual(await legend.count(), await svg.locator('.load').count());
      assert.ok((await legend.allTextContents()).every(t=>['Up','Down','Left','Right'].includes(t)));
      const directions=await svg.locator('.load').evaluateAll(lines=>lines.map(line=>{
        const dx=line.x2.baseVal.value-line.x1.baseVal.value,dy=line.y2.baseVal.value-line.y1.baseVal.value;
        if(dx!==0 && dy!==0) return 'Oblique';
        return dx>0?'Right':dx<0?'Left':dy>0?'Down':'Up';
      }));
      assert.deepEqual(directions,await legend.allTextContents());
      if(advanced){
        assert.ok(await svg.locator('.load').evaluateAll(lines=>lines.every(l=>{
          const x=l.x2.baseVal.value,y=l.y2.baseVal.value;
          const j=l.ownerSVGElement.querySelector('.joint[data-joint="'+l.dataset.joint+'"]');
          if(!j || Math.abs(Math.hypot(j.cx.baseVal.value-x,j.cy.baseVal.value-y)-9)>0.01)return false;
          // Sample the actual shaft against all drawn member outlines, including collinear bars.
          return [...l.ownerSVGElement.querySelectorAll('.member-outline')].every(bar=>{
            const a=bar.x1.baseVal.value,b=bar.y1.baseVal.value;
            const dx=bar.x2.baseVal.value-a,dy=bar.y2.baseVal.value-b;
            for(let i=0;i<=45;i++){
              const px=x+(l.x1.baseVal.value-x)*i/45,py=y+(l.y1.baseVal.value-y)*i/45;
              const t=Math.max(0,Math.min(1,((px-a)*dx+(py-b)*dy)/(dx*dx+dy*dy)));
              if(Math.hypot(px-a-t*dx,py-b-t*dy)<5)return false;
            }
            return true;
          });
        })));
      }
      const overlaps=await svg.evaluate(node=>{
        const labels=Array.from(node.querySelectorAll('text'));
        return labels.flatMap((a,i)=>labels.slice(i+1).filter(b=>{
          const x=a.getBBox(), y=b.getBBox();
          return x.x<y.x+y.width && y.x<x.x+x.width && x.y<y.y+y.height && y.y<x.y+x.height;
        }).map(b=>[a.textContent,b.textContent]));
      });
      assert.deepEqual(overlaps,[],id);
      assert.ok(await svg.evaluate(node=>{
        const view=node.viewBox.baseVal;
        return [...node.querySelectorAll('text')].every(text=>{
          const b=text.getBBox();
          return b.x>=view.x && b.y>=view.y && b.x+b.width<=view.x+view.width && b.y+b.height<=view.y+view.height;
        });
      }),id+' clipped text');
      const box=await svg.boundingBox();
      assert.ok(box.x>=0 && box.x+box.width<=width+1);
      assert.ok(await page.locator('.answer-row input, .answer-row select').count()>0);
      await page.locator('.figure-wrap').screenshot({path:'.artifacts/'+(advanced?'':'v1-')+family+'-'+width+'.png'});
      if(added.includes(family) && width===1280){
        await page.getByRole('button',{name:/Show worked solution/}).click();
        await page.locator('.solution').waitFor();
        const cuts=page.locator('.step').filter({has:page.locator('.step-title',{hasText:/^(Method of sections|Second section)$/})});
        assert.equal(await cuts.count(),2);
        for(let i=0;i<2;i++){
          await cuts.nth(i).locator(':scope > summary').click();
          assert.equal(await cuts.nth(i).locator('.cut-force').count(),3);
          await cuts.nth(i).locator('.step-body').screenshot({path:'.artifacts/'+family+'-cut-'+i+'.png'});
        }
      }
    }
  }
  const renderMs=await page.evaluate(async (api)=>{
    const {buildVerticalDimensionPlan}=await import('/src/components/geometryDimensions.ts');
    const joints=[{id:'A',x:0,y:0},{id:'B',x:2,y:1},{id:'C',x:4,y:2}];
    const bars=[{start:'A',end:'B'},{start:'B',end:'C'}];
    const levels=points=>buildVerticalDimensionPlan(points,200,300,40,[],bars).levels.join(',');
    if(levels(joints)!=='0,2' || levels([...joints,{id:'D',x:7,y:1}])!=='0,1,2' ||
       levels([joints[0],{...joints[1],y:1.5},joints[2]])!=='0,1.5,2'){
      throw Error('Dimension reduction must retain every independent elevation');
    }
    const React=(await import('/node_modules/.vite/deps/react.js')).default;
    const client=await import('/node_modules/.vite/deps/react-dom_client.js');
    const {TrussDiagram}=await import('/src/components/TrussDiagram.tsx');
    const response=await fetch(api+'/api/problem?seed=42&family=k_braced&difficulty=hard');
    const {problem}=await response.json();
    const host=document.createElement('div');
    document.body.append(host);
    const root=client.default.createRoot(host);
    const start=performance.now();
    for(let i=0;i<10;i++){
      await new Promise(resolve=>root.render(React.createElement('div',{key:i,ref:node=>{if(node)resolve()}},React.createElement(TrussDiagram,{problem}))));
    }
    const ms=(performance.now()-start)/10;
    root.unmount();
    host.remove();
    return ms;
  },api);
  console.log('Mean hard diagram mount (ms)',renderMs);
  await page.getByRole('button',{name:/Show worked solution/}).click();
  await page.locator('.solution').waitFor();
  assert.ok((await page.locator('.solution').textContent()).includes('Zero-force member at'));
  await page.getByRole('button',{name:/Hide worked solution/}).click();
  await page.getByLabel('PROBLEM TYPE').selectOption('reactions');
  await page.waitForURL(/reactions$/);
  await page.getByLabel('DIFFICULTY').selectOption('easy');
  await page.waitForURL(/easy[.]k_braced[.]reactions$/);
  const previous=page.url();
  await page.getByRole('button',{name:'New problem'}).click();
  await page.waitForURL(url=>url.href!==previous);
  await page.getByLabel('PROBLEM TYPE').selectOption('joints');
  await page.waitForURL(/joints$/);
  await page.getByRole('button',{name:/Show worked solution/}).click();
  const joint=page.locator('.step').filter({has:page.locator('.step-title',{hasText:/^Joint /})}).first();
  await joint.locator(':scope > summary').click();
  await joint.getByRole('button',{name:/ΣFy/}).click();
  await joint.getByRole('img',{name:/Free-body diagram of joint/}).waitFor();
  await page.goto(ui+'/?problem=v999.invalid');
  await page.getByRole('alert').waitFor();
  assert.equal(await page.locator('.figure-wrap svg').count(),0);
  console.log('88 family/viewport cases and student workflow passed');
  const exams=['v3.0.easy.mixed','v3.3.easy.mixed','v3.6.easy.mixed','v3.7.medium.mixed',
    'v3.17.medium.mixed','v3.0.hard.mixed','v3.3.hard.mixed','v3.6.hard.mixed','v3.9.hard.mixed','v3.17.hard.mixed'];
  for(const width of [360,1280]){
    await page.setViewportSize({width,height:900});
    for(const id of exams){
      await page.goto(ui+'/?problem='+id);
      await page.getByRole('link',{name:id,exact:true}).waitFor();
      assert.ok(await page.locator('.exam-prompt li').count()>0);
      assert.equal(await page.getByLabel('TRUSS FAMILY').count(),0);
      if(id==='v3.3.easy.mixed')assert.ok((await page.locator('.figure-wrap .dimension-label').allTextContents()).includes('3 × 0.5 m'));
      if(id==='v3.9.hard.mixed'){
        assert.equal(await page.locator('.exam-figure').count(),2);
        assert.equal(await page.locator('.figure-wrap .load').count(),0);
      }
      if(id==='v3.17.hard.mixed')assert.match(await page.locator('.force-legend-magnitude').innerText(),/unknown/);
      const clipped=await page.locator('.figure-wrap svg').evaluateAll(figs=>figs.some(f=>{
        const r=f.getBoundingClientRect();return r.left<0||r.right>innerWidth+1;
      }));
      assert.equal(clipped,false,id);
      await page.locator('.figure-wrap').screenshot({path:'.artifacts/'+id+'-'+width+'.png'});
      await page.getByRole('button',{name:/Show worked solution/}).click();
      await page.locator('.solution').waitFor();
      if(id==='v3.9.hard.mixed'){
        const reactions=page.locator('.step').filter({has:page.getByText('Support reactions',{exact:true})});
        await reactions.locator(':scope > summary').click();
        assert.equal(await reactions.locator('.load').count(),2);
        await page.locator('.solution').screenshot({path:'.artifacts/exam-transfer-solution-'+width+'.png'});
      }
    }
  }
  await page.evaluate(()=>localStorage.clear());
  await page.goto(ui+'/?problem=v3.0.medium.mixed');
  await page.waitForURL(/v3[.].*[.]mixed$/);
  await page.getByLabel('PROBLEM TYPE').selectOption('materials');
  await page.waitForURL(/materials$/);
  assert.ok(await page.locator('.answer-row input, .answer-row select').count()>0);
  console.log('20 exam viewport cases and fresh exam selection passed');
} finally {
  await browser?.close();
  for(const process of servers) process.kill();
}
