'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.THOTH_TEST_CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox']});
  try{
    for(const [device,width,height] of [['desktop',1360,940],['mobile',390,844]]){
      const mobile=device==='mobile';
      const page=await browser.newPage({viewport:{width,height},isMobile:mobile,hasTouch:mobile});
      const errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      page.on('request',r=>{if(!r.url().startsWith(process.argv[2]+'/'))errors.push(r.url())});
      await page.goto(process.argv[2]);
      await page.waitForFunction(()=>document.querySelectorAll('#list .illustrated').length>=24);
      await page.evaluate(()=>document.fonts.ready);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,'Local-EPUB-'+device+'.png')});
      const first=page.getByRole('button',{name:'Atlas of Distant Suns',exact:true});
      if(mobile)await first.tap();else await first.click();
      await page.frameLocator('#frame iframe').getByText('The last star vanished as the first bird sang.').waitFor();
      assert.deepEqual(errors,[]);
      console.log(device,'24 embedded EPUB jackets, reader opened, 0 external requests');
      await page.close();
    }
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
