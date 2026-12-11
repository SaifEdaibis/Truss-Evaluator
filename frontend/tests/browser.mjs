// Run from frontend after installing a Chromium browser. Both servers are local.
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
  for (const width of [1280,390]){
    await page.setViewportSize({width,height:900});
    for(const [family,level] of [['warren','easy'],['pratt','medium'],['howe','medium'],['gable','hard'],['polygonal','hard'],['crossing','hard'],['diamond','hard'],['k_braced','hard']]){
      const id='v1.42.'+level+'.'+family+'.mixed';
      await page.goto(ui+'/?problem='+id);
      await page.getByRole('link',{name:id,exact:true}).waitFor();
      const svg=page.locator('svg').first();
      const legend=page.locator('.force-legend-direction');
      assert.deepEqual(await legend.count(), await svg.locator('.load').count());
      assert.ok((await legend.allTextContents()).every(t=>['Up','Down','Left','Right'].includes(t)));
      const directions=await svg.locator('.load').evaluateAll(lines=>lines.map(line=>{
        const dx=line.x2.baseVal.value-line.x1.baseVal.value,dy=line.y2.baseVal.value-line.y1.baseVal.value;
        if(dx!==0 && dy!==0) return 'Oblique';
        return dx>0?'Right':dx<0?'Left':dy>0?'Down':'Up';
      }));
      assert.deepEqual(directions,await legend.allTextContents());
      const overlaps=await svg.evaluate(node=>{
        const labels=Array.from(node.querySelectorAll('text'));
        return labels.flatMap((a,i)=>labels.slice(i+1).filter(b=>{
          const x=a.getBBox(), y=b.getBBox();
          return x.x<y.x+y.width && y.x<x.x+x.width && x.y<y.y+y.height && y.y<x.y+x.height;
        }).map(b=>[a.textContent,b.textContent]));
      });
      assert.deepEqual(overlaps,[],id);
      const box=await svg.boundingBox();
      assert.ok(box.x>=0 && box.x+box.width<=width+1);
      assert.equal(await page.locator('input,textarea').count(),0);
      await page.locator('.figure-wrap').screenshot({path:'.artifacts/'+family+'-'+width+'.png'});
    }
  }
  const renderMs=await page.evaluate(async (api)=>{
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
  const joint=page.locator('.step').filter({has:page.getByText('Joint free-body diagram (tension assumed)',{exact:true})}).first();
  await joint.locator(':scope > summary').click();
  await joint.getByText('Joint free-body diagram (tension assumed)',{exact:true}).click();
  await joint.getByRole('img',{name:/Free-body diagram of joint/}).waitFor();
  await page.goto(ui+'/?problem=v999.invalid');
  await page.getByRole('alert').waitFor();
  assert.equal(await page.locator('.figure-wrap svg').count(),0);
  console.log('16 family/viewport cases and student workflow passed');
} finally {
  await browser?.close();
  for(const process of servers) process.kill();
}
