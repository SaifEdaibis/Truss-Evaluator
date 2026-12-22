import assert from 'node:assert/strict';

export async function verifyReview(browser, ui) {
  const context = await browser.newContext({viewport:{width:390,height:844},hasTouch:true,colorScheme:'dark'});
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', e=>errors.push(e.message));
  const url = ui+'/?problem=v3.9.hard.mixed';
  await page.goto(url);
  const svg = page.locator('.figure-wrap .diagram-svg');
  await svg.waitFor();
  const dimensionCases = await page.evaluate(async()=>{
    const {reactionStations}=await import('/src/components/geometryDimensions.ts');
    const joints=[{id:'A',x:0,y:1},{id:'B',x:6,y:3},{id:'C',x:3,y:5},{id:'D',x:2,y:-1}];
    const p={joints,loads:[{joint:'C',fx:0,fy:-4},{joint:'D',fx:-3,fy:0}]};
    const cases=[0,90,45,'pin'].map(angle=>{
      const supports=[{joint:'A',kind:'pin'},{joint:'B',kind:angle==='pin'?'pin':'rocker',surface_deg:angle}];
      const stations=reactionStations({...p,supports});
      return stations?[stations.x.map(j=>j.id).join(''),stations.y.map(j=>j.id).join('')]:null;
    });
    return cases;
  });
  assert.deepEqual(dimensionCases,[['ABC','AD'],['AC','ABD'],['ABC','ABD'],null]);
  await page.locator('.exam-figure').first().screenshot({path:'.artifacts/review-beam-dark.png'});
  await page.locator('.exam-figure').last().screenshot({path:'.artifacts/review-section-dark.png'});
  await svg.focus();
  await page.keyboard.press('ArrowRight');
  await page.locator('.selection-note').getByText(/Selected/).waitFor();
  await page.getByRole('button',{name:'Pan',exact:true}).click();
  await svg.scrollIntoViewIfNeeded();
  let bounds=await svg.boundingBox();
  const x=bounds.x+bounds.width*.5,y=bounds.y+bounds.height*.5;
  const fit=await svg.getAttribute('viewBox');
  const touch=await context.newCDPSession(page);
  for(const [type,points] of [['touchStart',[{x,y}]],['touchMove',[{x:x+35,y:y+20}]],['touchEnd',[]]]){
    await touch.send('Input.dispatchTouchEvent',{type,touchPoints:points});
  }
  await page.waitForFunction(f=>document.querySelector('.figure-wrap .diagram-svg').getAttribute('viewBox')!==f,fit);
  const panned=await svg.getAttribute('viewBox');
  await page.mouse.move(x,y);await page.mouse.wheel(0,-180);
  await page.waitForFunction(f=>document.querySelector('.figure-wrap .diagram-svg').getAttribute('viewBox')!==f,panned);
  await page.getByRole('button',{name:'Fit',exact:true}).click();
  assert.equal(await svg.getAttribute('viewBox'),fit);
  await page.getByRole('button',{name:'Fullscreen',exact:true}).click();
  await page.waitForFunction(()=>!!document.fullscreenElement);
  await page.evaluate(()=>document.exitFullscreen());
  await page.getByRole('button',{name:'FBD tools'}).click();
  await page.getByRole('button',{name:'Isolate joints'}).click();
  await svg.focus();await page.keyboard.press('ArrowDown');await page.keyboard.press('Enter');
  assert.match(await page.locator('.selection-note').innerText(),/Retained joints/);
  assert.ok(await svg.locator('.muted-geometry').count()>0);
  for(const name of ['Force arrow','Reaction arrow','Section line']){
    await page.getByRole('button',{name,exact:true}).click();
    await svg.scrollIntoViewIfNeeded();
    await svg.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}));
    bounds=await svg.boundingBox();
    const sx=bounds.x+bounds.width*.4,sy=bounds.y+bounds.height*.4;
    await page.mouse.move(sx,sy);await page.mouse.down();await page.mouse.move(sx+24,sy+18,{steps:4});await page.mouse.up();
    const expected=['Force arrow','Reaction arrow','Section line'].indexOf(name)+1;
    await page.waitForFunction(n=>document.querySelectorAll('.student-marks line').length===n,expected);
  }
  assert.equal(await svg.locator('.student-marks line').count(),3);
  const lines=svg.locator('.student-marks line');
  assert.ok(await lines.nth(0).getAttribute('marker-end'));assert.ok(await lines.nth(2).getAttribute('stroke-dasharray'));
  await page.getByRole('button',{name:'Clear',exact:true}).click();
  assert.equal(await lines.count(),0);
  await page.getByRole('button',{name:'Show worked solution'}).click();
  await page.getByText('Final answer summary',{exact:true}).click();
  const table=page.locator('.requested-results tbody');
  assert.equal(await table.locator('tr').count(),await page.locator('.answer-row').count());
  assert.ok(await table.getByText('Factored tensile stress',{exact:true}).isVisible());
  await page.getByRole('button',{name:'Hide worked solution'}).click();
  await page.emulateMedia({media:'print'});assert.equal(await page.locator('.settings').isVisible(),false);assert.ok(await svg.isVisible());
  await page.emulateMedia({media:'screen'});
  await page.route('**/api/check/**',route=>route.fulfill({json:{correct:{}}}));
  const row=page.locator('.answer-row').first();
  await row.locator('input').fill('1');await row.getByRole('button').click();
  await page.getByRole('alert').filter({hasText:'answer check was incomplete'}).waitFor();
  assert.equal(await row.locator('output').textContent(),'');
  await page.route('**/api/v3/exam?**',route=>route.abort());
  await page.getByRole('button',{name:'New problem'}).click();
  await page.waitForFunction(()=>document.querySelector('.alert')?.textContent.includes('fetch'));
  assert.ok(await page.getByRole('link',{name:'v3.9.hard.mixed',exact:true}).isVisible());
  await page.unrouteAll();
  const storeChecks=await page.evaluate(async()=>{
    const {activate,recordCheck,loadStore,saveStore}=await import('/src/practice.ts');
    const s=loadStore(),p={problem_id:'v3.2.easy.joints',problem_type:'joints'};
    const fresh=activate(s,p,true).attempts[0];
    const wrong={...fresh,...recordCheck(fresh,{f:false},['f'],1000)};
    const solved={...wrong,...recordCheck(wrong,{f:true},['f'],1100)};
    const reviewed={...solved,revealed:true,hints:1};
    const last=recordCheck(reviewed,{f:false},['f'],1200);
    const retry=activate({...s,attempts:[reviewed]},p,true);
    const legacy={...solved};delete legacy.independent;delete legacy.everCorrect;
    localStorage.setItem('truss.practice.v1',JSON.stringify({...s,version:1,attempts:[{...legacy,revealed:true},legacy]}));
    const migrated=loadStore();
    localStorage.setItem('truss.practice.v1','{invalid');const clean=loadStore();
    const write=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new DOMException('Full','QuotaExceededError')};
    let quota;try{quota=saveStore(s)}finally{Storage.prototype.setItem=write}
    return [last.independent,last.first.f,last.everCorrect.f,last.done,retry.attempts[0].notes,retry.attempts[0].done,migrated.attempts.map(a=>a.independent),clean.attempts.length,quota];
  });
  assert.deepEqual(storeChecks,[true,false,true,1100,'',0,[null,true],0,false]);
  await page.addInitScript(()=>{Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Storage unavailable','SecurityError')}})});
  await page.reload();await page.getByRole('alert').filter({hasText:'Local storage is unavailable'}).waitFor();
  await page.locator('.answer-row').first().waitFor();
  assert.deepEqual(errors,[]);await context.close();
  console.log('Drawing, touch, dimensions, print, migration, grading history and failure recovery passed');
}
