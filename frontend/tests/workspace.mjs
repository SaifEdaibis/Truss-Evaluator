import assert from 'node:assert/strict';

export async function verifyWorkspace(browser,ui,api){
 const context=await browser.newContext({viewport:{width:1440,height:900},colorScheme:'light'});
 const page=await context.newPage();
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const id='v3.0.medium.reactions',url=ui+'/?problem='+id;
 await page.goto(url);await page.getByRole('link',{name:id,exact:true}).waitFor();
 for(const [width,height] of [[1440,900],[1920,1080],[1280,720],[940,800],[768,1024],[390,844]]){
  await page.setViewportSize({width,height});
  for(const theme of ['light','dark']){
   if(await page.locator('html').getAttribute('data-theme')!==theme)await page.getByRole('button',{name:'Switch to '+theme+' theme'}).click();
   await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
   const overflow=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,items:[...document.querySelectorAll('body *')].filter(e=>e.scrollWidth>e.clientWidth+1&&e.clientWidth>0).map(e=>[e.tagName,e.className,e.clientWidth,e.scrollWidth]).slice(0,20)}));
   assert.ok(overflow.scroll<=overflow.width+1,JSON.stringify(overflow));
   await page.screenshot({path:'.artifacts/workspace-after-'+width+'-'+theme+'.png'});
  }
 }
 await page.setViewportSize({width:1440,height:900});
 const fig=page.locator('.figure-wrap .diagram-svg'),joint=fig.locator('circle.joint').first();
 await joint.click();assert.match(await page.locator('.selection-note').innerText(),/Selected/);
 const fit=await fig.getAttribute('viewBox');
 await page.getByRole('button',{name:'Zoom in',exact:true}).click();assert.notEqual(await fig.getAttribute('viewBox'),fit);
 await page.getByRole('button',{name:'Fit',exact:true}).click();assert.equal(await fig.getAttribute('viewBox'),fit);
 await page.getByRole('button',{name:'FBD tools',exact:true}).click();await page.getByRole('button',{name:'Text',exact:true}).click();
 await page.getByLabel('Annotation label').fill('trial');await fig.click({position:{x:90,y:40}});
 assert.equal(await fig.locator('.student-marks text').textContent(),'trial');
 await page.getByRole('button',{name:'Undo',exact:true}).click();assert.equal(await fig.locator('.student-marks text').count(),0);
 await page.getByRole('button',{name:'Redo',exact:true}).click();
 await page.getByText('Scratchpad',{exact:true}).click();await page.getByLabel('Notes for this attempt').fill('Moments about A');
 await page.getByRole('button',{name:'☆ Bookmark'}).click();
 const responses=[];page.on('response',r=>responses.push(r.url()));
 const row=page.locator('.answer-row').first();await row.locator('input').fill('99999');await row.getByRole('button').click();
 await row.getByText('× Incorrect').waitFor();assert.ok(!responses.some(url=>url.includes('/solution')));
 await page.getByRole('button',{name:'Show hint',exact:true}).click();await page.getByRole('button',{name:/Next hint/}).click();
 await page.getByRole('button',{name:'Show worked solution'}).click();await page.locator('.solution').waitFor();
 const next=page.getByRole('button',{name:'Next step'});if(await next.isEnabled())await next.click();
 const solved=await fetch(api+'/api/v3/exam/0/solution?difficulty=medium&category=reactions').then(r=>r.json());
 for(const [key,value] of Object.entries(solved.solution.reactions))await page.getByLabel(key,{exact:true}).fill(String(value));
 await page.getByRole('button',{name:'Check all answers'}).click();await page.getByText('Question complete.',{exact:true}).waitFor();
 await page.reload();await page.getByRole('link',{name:id,exact:true}).waitFor();
 assert.equal(await page.getByLabel('Notes for this attempt').inputValue(),'Moments about A');
 assert.equal(await fig.locator('.student-marks text').textContent(),'trial');
 await page.getByRole('button',{name:'★ Saved'}).waitFor();
 await page.getByText('Timed practice',{exact:true}).click();await page.getByLabel('Minutes',{exact:true}).fill('1');
 await page.clock.install();await page.getByRole('button',{name:'Start timed attempt'}).click();
 assert.ok(await page.getByRole('button',{name:'Show hint',exact:true}).isDisabled());
 await page.reload();await page.getByRole('timer').waitFor();await page.clock.fastForward(61000);
 await page.getByText(/Timed attempt ended/).waitFor();assert.ok(await page.locator('.answer-row input').first().isDisabled());
 await page.getByText('Practice history',{exact:true}).click();
 await page.getByRole('button',{name:'Bookmarks only'}).click();await page.locator('.history').getByRole('button',{name:'Resume'}).click();await page.getByRole('button',{name:'★ Saved'}).waitFor();
 assert.equal(await page.getByLabel('Notes for this attempt').inputValue(),'Moments about A');
 await page.getByLabel('DIFFICULTY').selectOption('hard');await page.waitForURL(/hard.reactions/);
 await page.getByLabel('Concept focus').selectOption('hinge');await page.waitForURL(/concept=hinge/);
 await context.grantPermissions(['clipboard-read','clipboard-write'],{origin:ui});
 await page.getByRole('button',{name:'Share link'}).click();
 await page.getByText('Question link copied.',{exact:true}).waitFor();
 assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),page.url());
 const shared=page.url(),title=await page.locator('h1').innerText();
 const other=await browser.newPage();await other.goto(shared);await other.locator('.answer-row').first().waitFor();
 assert.equal(await other.locator('h1').innerText(),title);assert.equal(await other.getByLabel('Concept focus').inputValue(),'hinge');
 await other.getByText('Practice history',{exact:true}).click();
 await other.locator('.history').getByRole('button',{name:'Retry'}).click();
 await other.waitForFunction(()=>document.querySelectorAll('.history li').length===2);
 other.once('dialog',dialog=>dialog.accept());
 await other.getByRole('button',{name:'Clear local practice data'}).click();
 await other.waitForFunction(()=>document.querySelectorAll('.history li').length===1);
 await other.reload();await other.locator('.history li').first().waitFor();
 assert.equal(await other.locator('.history li').count(),1);
 await other.close();assert.deepEqual(errors,[]);await context.close();
 console.log('Practice workflow and twelve desktop, tablet and mobile theme screenshots passed');
}
