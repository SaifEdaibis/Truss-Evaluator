import assert from 'node:assert/strict';

export async function verifyFrames(page,ui){
  const problems=['f1.0.easy','f1.1.easy','f1.0.medium','f1.2.medium','f1.8.medium','f1.0.hard','f1.1.hard'];
  for(const width of [390,1280]){
    await page.setViewportSize({width,height:860});
    for(const id of problems){
      await page.goto(ui+'/?problem='+id);
      await page.getByRole('link',{name:id,exact:true}).waitFor();
      assert.equal(await page.getByRole('link',{name:'Frames',exact:true}).getAttribute('aria-current'),'page');
      assert.equal(await page.locator('input,textarea,.answer-row').count(),0);
      const question=page.locator('.frame-question');
      const initial=await question.innerText();
      assert.ok(await question.locator('[data-pin]').count()>0);
      await page.getByRole('button',{name:'Show Solution'}).click();
      const solution=page.getByRole('region',{name:'Worked solution'});
      await solution.waitFor();
      const bodies=await question.locator('[data-body]').count();
      assert.equal(await solution.locator('.frame-figure').count(),bodies+1);
      const invalid=await page.locator('.frame-scroll svg').evaluateAll(nodes=>nodes.flatMap(node=>{
        const bounds=node.getBoundingClientRect();
        const errors=[];
        if(bounds.left<0||bounds.right>innerWidth+1)errors.push('outside viewport');
        const texts=[...node.querySelectorAll('text')];
        for(let i=0;i<texts.length;i++){
          const a=texts[i].getBoundingClientRect(),ra=node.getBoundingClientRect();
          if(a.left<ra.left-1||a.right>ra.right+1||a.top<ra.top-1||a.bottom>ra.bottom+1)errors.push('clipped '+texts[i].textContent);
          for(const b of texts.slice(i+1)){
            const r=b.getBoundingClientRect();
            if(Math.min(a.right,r.right)-Math.max(a.left,r.left)>1&&Math.min(a.bottom,r.bottom)-Math.max(a.top,r.top)>1)
              errors.push('overlap '+texts[i].textContent+'/'+b.textContent);
          }
        }
        return errors.map(s=>node.getAttribute('aria-label')+' '+s);
      }));
      await question.screenshot({path:`.artifacts/frame-${id}-${width}.png`});
      assert.deepEqual(invalid,[],id+' at '+width);
      if(id==='f1.0.hard'||id==='f1.1.hard'){
        await solution.locator('.frame-figure').nth(1).screenshot({path:`.artifacts/fbd-${id}-${width}.png`});
      }
      await page.getByRole('button',{name:'Hide Solution'}).click();
      assert.equal(await solution.count(),0);
      await question.getByRole('button',{name:'Enlarge diagram'}).click();
      assert.ok(await question.locator('.frame-scroll').evaluate(el=>el.scrollWidth>=el.clientWidth));
      await page.reload();await page.getByRole('link',{name:id,exact:true}).waitFor();
      assert.equal(await question.innerText(),initial);
    }
  }
  await page.getByLabel('Difficulty',{exact:true}).selectOption('medium');
  await page.getByRole('button',{name:'Generate Problem'}).click();
  await page.waitForURL(/f1\.\d+\.medium$/);
  await page.getByRole('link',{name:'Trusses',exact:true}).click();
  await page.waitForURL(/problem=v[123]\./);
  await page.getByRole('link',{name:'Frames',exact:true}).click();
  await page.waitForURL(/problem=f1\./);
  await page.goto(ui+'/?problem=f1.bad.hard');
  await page.getByRole('alert').waitFor();
  await page.getByRole('button',{name:'Generate Problem'}).click();
  await page.waitForURL(/problem=f1\.\d+\.easy/);
  await page.route('**/api/f1/frames/*/solution?*',r=>r.fulfill({status:503,body:'unavailable'}));
  await page.getByRole('button',{name:'Show Solution'}).click();
  await page.getByRole('alert').waitFor();
  await page.unroute('**/api/f1/frames/*/solution?*');
  await page.getByRole('button',{name:'Show Solution'}).click();
  await page.getByRole('region',{name:'Worked solution'}).waitFor();
  console.log('14 frame diagram and solution viewport cases, replay, tabs, generation and recovery passed');
}
