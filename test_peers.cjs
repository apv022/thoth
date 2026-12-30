'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.THOTH_TEST_CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox']});
  try{
    for(const [name,width,height] of [['desktop',1360,940],['mobile',390,844]]){
      const mobile=name==='mobile',page=await browser.newPage({viewport:{width,height},hasTouch:mobile,isMobile:mobile});
      const errors=[],posts=[];
      page.on('pageerror',e=>errors.push(e.message));
      page.on('request',r=>{if(r.method()==='POST')posts.push(r.url())});
      const cdp=await page.context().newCDPSession(page);
      const heap=async()=>{await cdp.send('HeapProfiler.collectGarbage');return (await cdp.send('Runtime.getHeapUsage')).usedSize};
      const press=async selector=>mobile?page.locator(selector).tap():page.locator(selector).click();
      const wait=async text=>page.waitForFunction(s=>document.querySelector('#peer-status').innerText.includes(s),text);
      const count=async n=>assert.equal(await page.locator('#list article').count(),n);
      const shot=async tag=>{
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        await page.evaluate(()=>scrollTo(0,0));
        await page.waitForTimeout(350);
        if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,'Peers-'+name+'-'+tag+'.png')});
      };
      page.setDefaultTimeout(6000);
      await page.goto(process.argv[2]);
      await page.locator('#index-view').waitFor();
      const q=page.locator('#query');
      await q.fill('private query');
      await press('#index-view');
      assert.equal(await q.inputValue(),'');
      const submit='#filters [type=submit]';
      assert.ok(await page.locator(submit).isDisabled());
      await press('#peer-list label:first-child');
      await press('#peer-list label:last-child');
      const before=await heap();
      assert.equal(posts.length,0);
      await page.evaluate(()=>{
        window.marks=[];
        const status=document.querySelector('#peer-status');
        new MutationObserver(()=>window.marks.push([status.innerText,performance.now()])).observe(status,{childList:true});
        document.querySelector('#filters').addEventListener('submit',()=>window.start=performance.now(),{once:true});
      });
      await press(submit);
      if(process.argv[3]==='paired'){
        await wait('App policy blocks');
        await shot('policy');
        await press('#catalog-view');
        assert.equal(await q.inputValue(),'private query');
        await q.fill('');
        // Wait for the restored local jackets before closing the paired view.
        for(const id of ['epub','pdf'])await page.locator('#list .illustrated[data-edition="'+id+'"]').waitFor();
        await page.locator('#list .jacket[data-edition="plain"] img').waitFor({state:'detached'});
        await count(3);
        await shot('restored');
        assert.deepEqual(errors,[]);
        console.log(name,'paired CSP denied external query, Library and local EPUB, PDF and fallback covers restored');
        await page.close();
        continue;
      }
      await wait('2 of 2');
      await count(50);
      const after=await heap();
      const timings=await page.evaluate(()=>window.marks.filter(([s])=>s.includes('answered')).map(([,t])=>Math.round(t-window.start)));
      assert.equal(timings.length,2);
      console.log(name,{before,after,timings});
      await shot('categories');
      await press('[data-subject="Science"]');
      await count(12);
      await shot('science');
      await press('[data-subject="Botany"]');
      await count(6);
      await press('#filter-toggle');
      for(const [key,value,n] of [['language','en',6],['provider','Synthetic East',3],['format','epub',1],['year','1986',1]]){
        await page.locator('#'+key).selectOption(value);
        await count(n);
      }
      await press('#facets button');
      await page.waitForFunction(()=>document.querySelectorAll('#list article').length===50);
      await press('#filter-toggle');
      await press(submit);
      await wait('2 of 2');
      assert.equal(posts.length,2);
      await q.fill('Atlas');
      assert.equal(posts.length,2);
      await press(submit);
      await wait('1 unavailable');
      assert.equal(posts.length,4);
      assert.ok(await page.locator('#list article').count()>0);
      await shot('partial');
      await press('#peer-list label:last-child');
      await q.fill('Botany');
      await press(submit);
      await wait('1 of 1');
      await count(3);
      assert.equal(posts.length,5);
      await press('#catalog-view');
      assert.equal(await q.inputValue(),'private query');
      assert.deepEqual(await page.evaluate(()=>[localStorage.length,sessionStorage.length]),[0,0]);
      assert.deepEqual(errors,[]);
      await page.close();
    }
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
