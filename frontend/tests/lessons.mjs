import assert from 'node:assert/strict';

export async function verifyLessons(page, ui){
  const cases=[
    ['global','v2.42.hard.irregular.mixed',/^Support reactions$/],
    ['joint','v2.42.medium.diamond.joints',/^Joint /],
    ['cut','v2.42.hard.cantilever.mixed',/^Second section$/],
    ['zero','v2.42.hard.irregular.mixed',/^Zero-force/],
    ['trial','v3.17.hard.mixed',/^1 kN trial/]
  ];
  for(const width of [390,1280]){
    await page.setViewportSize({width,height:900});
    for(const [name,id,title] of cases){
      await page.goto(ui+'/?problem='+id);
      await page.getByRole('link',{name:id,exact:true}).waitFor();
      await page.getByRole('button',{name:/Show worked solution/}).click();
      const step=page.locator('.step').filter({has:page.locator('.step-title',{hasText:title})}).first();
      if(await step.getAttribute('open')===null)await step.locator(':scope > summary').click();
      const figure=step.locator('.lesson-pair .lesson-figure');
      await figure.getByRole('img').waitFor();
      assert.ok(await figure.locator('.lesson-vector').count()>0);
      assert.ok(await step.locator('.lesson-details ol li').count()>0);
      const svg=figure.getByRole('img');
      const errors=await svg.evaluate(el=>{
        const view=el.viewBox.baseVal, errors=[],labels=[];
        for(const text of el.querySelectorAll('text')){
          const b=text.getBBox();
          if(b.x<view.x-1||b.y<view.y-1||b.x+b.width>view.x+view.width+1||b.y+b.height>view.y+view.height+1)
            errors.push('clipped '+text.textContent);
          for(const p of labels){
            if(b.x<p.x+p.width&&p.x<b.x+b.width&&b.y<p.y+p.height&&p.y<b.y+b.height)
              errors.push('overlap '+text.textContent);
          }
          labels.push(b);
        }
        return errors;
      });
      assert.deepEqual(errors,[],id+' '+width);
      await step.locator('.lesson-pair').screenshot({path:'.artifacts/lesson-'+name+'-'+width+'.png'});
      const buttons=step.locator('.balance-nav button');
      if(await buttons.count()>1){
        await buttons.first().click();
        assert.equal(await buttons.first().getAttribute('aria-pressed'),'true');
      }
      await step.locator('.lesson-equations summary').click();
      await step.locator('.force-ledger button').first().click();
      assert.equal(await svg.locator('.chosen').count(),1);
      await figure.getByRole('button',{name:'Enlarge diagram'}).click();
      await figure.getByRole('button',{name:'Fit diagram'}).click();
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
    }
  }
  console.log('10 lesson figures checked for text collisions, bounds, equation focus and enlargement');
}
