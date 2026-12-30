'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const [url,mode]=process.argv.slice(2);
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.THOTH_TEST_CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox']});
  try{
    for(const mobile of [false,true]){
      const page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1360,height:940},hasTouch:mobile,isMobile:mobile});
      page.setDefaultTimeout(5500);
      const errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      page.on('request',r=>{if(!r.url().startsWith(url+'/'))errors.push(r.url())});
      const shot=async name=>{
        if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,
          'Solis-'+mode+'-'+(mobile?'mobile':'desktop')+'-'+name+'.png'),fullPage:name==='catalog'});
      };
      const press=locator=>mobile?locator.tap():locator.click();
      const button=name=>page.getByRole('button',{name,exact:true});
      const q=page.locator('#query');
      const visits=[];
      const body='The sparrow watched the sun rise. Original CC0 test text.';
      await page.context().route('https://provider.example/**',async route=>{
        visits.push([route.request().url(),route.request().headers().referer]);
        await route.fulfill({contentType:'text/plain',body});
      });
      await page.goto(url);
      await button('Pride and Prejudice').waitFor();
      const mark=page.locator(mobile?'#masthead img':'.brand img');
      await mark.waitFor();
      await mark.evaluate(img=>img.decode());
      assert.equal(await mark.getAttribute('src'),'/icon.svg');
      assert.equal(await page.locator('link[rel=icon]').getAttribute('href'),'/icon.svg');
      const logo=await mark.boundingBox();
      assert.ok(logo.width>=28&&logo.width===logo.height&&logo.x>=0&&logo.y>=0);
      assert.ok(await mark.evaluate(img=>img.parentElement.scrollWidth<=img.parentElement.clientWidth));
      if(mode==='sol')await page.locator('.illustrated[data-edition="epub"]').waitFor();
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      const jacket=await page.locator('#list .jacket').first().boundingBox();
      assert.ok(jacket.width>=80&&jacket.width<160&&Math.abs(jacket.height-jacket.width*1.5)<2);
      assert.ok(await page.locator('#list button').evaluateAll(items=>items.every(b=>b.offsetHeight>=44)));
      await shot('catalog');
      for(const [bird,label,path] of [
        ['Sparrow','Download TXT','books/sparrow.txt'],
        ['Wren','Check borrowing options','loans/wren'],
        ['Finch','View provider record','catalog/finch']
      ]){
        await q.fill(bird);
        await press(button('The '+bird+' Observatory'));
        await page.locator('#edition-dialog[open]').waitFor();
        const link=page.locator('#edition-external a');
        assert.equal(await link.textContent(),label);
        assert.equal(await link.getAttribute('href'),'https://provider.example/'+path);
        assert.equal(await page.locator('#edition-read').isVisible(),false);
        assert.equal(await page.locator('#edition-facts a').count(),0);
        if(bird==='Sparrow'){
          assert.match(await page.locator('#edition-facts').textContent(),/Operator reports authorized external access/);
          assert.deepEqual(visits,[]);
          await page.waitForTimeout(350); // Let the browser's touch highlight fade.
          await shot('node');
        }
        const [provider]=await Promise.all([page.waitForEvent('popup'),press(link)]);
        await provider.waitForLoadState();
        assert.equal(provider.url(),'https://provider.example/'+path);
        assert.equal(await provider.evaluate(()=>window.opener===null),true);
        if(bird==='Sparrow')assert.equal(await provider.locator('body').innerText(),body);
        await provider.close();
        assert.deepEqual(visits.pop(),['https://provider.example/'+path,undefined]);
        assert.deepEqual(visits,[]);
        await press(button('Close edition details'));
        await q.fill('');
      }
      console.log(mode,mobile?'touch':'desktop','provider text, loan and reference links opened directly without referrer');
      await press(button('Records'));
      await press(page.locator('#filter-toggle'));
      await page.locator('#language').selectOption('pa');
      await press(page.locator('#filter-toggle'));
      for(const term of ['Japji','ਜਪੁਜੀ','Nanak Jap']){
        await q.fill(term);
        await page.waitForFunction(()=>document.querySelector('#count').textContent.startsWith('1 of'));
        await button('ਜਪੁਜੀ ਸਾਹਿਬ').waitFor();
      }
      await press(button('ਜਪੁਜੀ ਸਾਹਿਬ'));
      await page.locator('#edition-dialog[open]').waitFor();
      assert.ok(page.url().includes('edition=bib-'));
      await page.reload();
      await page.locator('#edition-dialog[open]').waitFor();
      assert.ok((await page.locator('#edition-facts').textContent()).includes('CC0-1.0'));
      assert.equal(await page.locator('#edition-read').isVisible(),false);
      assert.equal(await page.locator('#edition-facts a').getAttribute('href'),'https://www.wikidata.org/wiki/Q972330');
      assert.equal(await page.locator('#edition-external a').count(),0);
      await shot('detail');
      await press(button('Close edition details'));
      await press(button('Read now'));
      const title=mode==='sol'?'Fixture EPUB':'Notes on Daylight';
      await press(button('Details for '+title));
      await press(button('Open reader →'));
      const frame=page.frameLocator('#frame iframe');
      await frame.locator('body').waitFor();
      await press(page.locator('#next'));
      const passage=mode==='sol'?'Second chapter':'At the window';
      await frame.getByText(passage).waitFor();
      await shot('reader');
      await press(page.locator('#back'));
      await press(button('Recent'));
      await press(page.locator('#list').getByRole('button',{name:title,exact:true}));
      await frame.getByText(passage).waitFor();
      assert.deepEqual(errors,[]);
      console.log(mode,mobile?'touch':'desktop','search, filters, edition link, reader, recent shelf and resume passed');
      await page.close();
    }
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
