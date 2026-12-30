'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const [url,mode,folder]=process.argv.slice(2);
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.THOTH_TEST_CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox']});
  try{
    const mobile=mode==='sol',errors=[];
    const page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1360,height:940},hasTouch:mobile,isMobile:mobile});
    page.setDefaultTimeout(7000);
    page.on('pageerror',e=>errors.push(e.message));
    page.on('request',r=>{
      if(r.url().includes('/file/')||(!r.url().startsWith(url+'/')&&!(mode==='export'&&r.url().endsWith('/v1/search'))))errors.push(r.url());
    });
    const press=selector=>mobile?page.locator(selector).tap():page.locator(selector).click();
    const shot=async tag=>{
      await page.evaluate(()=>scrollTo(0,0));
      await page.waitForTimeout(330);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,'Selected-'+mode+'-'+tag+'.png')});
    };
    const waitCount=async n=>page.waitForFunction(n=>document.querySelectorAll('#list article').length===n,n);
    await page.goto(url);
    const q=page.locator('#query'), select=page.locator('#selection-peer');
    if(mode==='export'){
      await press('#index-view');
      for(const box of await page.locator('#peer-list input').all())await box.check();
      await press('#filters [type=submit]');
      await waitCount(50);
      await press('#selection summary');
      const save=async(i,name)=>{
        await select.selectOption(String(i));
        assert.ok(await page.locator('#selection-action').isDisabled());
        await press('#selection-rights');
        if(name==='west')await shot('preview');
        const [file]=await Promise.all([page.waitForEvent('download'),press('#selection-action')]);
        await file.saveAs(path.join(folder,name+'.json'));
      };
      await save(0,'east');
      await save(1,'west');
      await q.fill('Atlas');
      await press('#filters [type=submit]');
      await waitCount(1);
      await page.waitForFunction(()=>document.querySelector('#peer-status').textContent.includes('1 unavailable'));
      await save(0,'refresh');
    }else{
      if(mobile){
        const apply=async(i,name)=>{
          if(!await page.locator('#selection').evaluate(e=>e.open))await press('#selection summary');
          await select.selectOption(String(i));
          await page.locator('#selection-file').setInputFiles(path.join(folder,name+'.json'));
          await press('#selection-rights');
          if(name==='west')await shot('import');
          const reload=page.waitForEvent('load');
          const [response]=await Promise.all([page.waitForResponse(r=>r.url().endsWith('/selected-page')),press('#selection-action')]);
          assert.equal(response.status(),200);
          await reload;
          await page.locator('#selection summary').waitFor();
        };
        await apply(0,'east');
        await apply(1,'west');
      }
      await press('[data-scope="metadata"]');
      await waitCount(50);
      await shot('offline');
      await q.fill('Atlas of Distant Suns');
      await waitCount(1);
      await press('#list article button');
      await page.locator('#edition-dialog[open]').waitFor();
      const facts=await page.locator('#edition-facts').innerText();
      assert.match(facts,/Synthetic East/);assert.match(facts,/Synthetic West/);
      assert.equal(await page.locator('#edition-read').isVisible(),false);
      assert.equal(await page.locator('#edition-external a').count(),0);
      await shot('detail');
      await press('#edition-close');
      if(mobile){
        await q.fill('');
        await press('#selection summary');
        await select.selectOption('0');
        await page.locator('#selection-file').setInputFiles(path.join(folder,'refresh.json'));
        await press('#selection-rights');
        await shot('confirm');
        const reload=page.waitForEvent('load');
        await press('#selection-action');
        await reload;
        await press('[data-scope="metadata"]');
        await waitCount(26);
        await shot('refreshed');
      }
    }
    assert.deepEqual(errors,[]);
    console.log(mode,'passed');
    await page.close();
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
