'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.THOTH_TEST_CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox']});
  try{
    for(const colorScheme of ['dark','light']){
      const page=await browser.newPage({viewport:{width:390,height:844},colorScheme});
      await page.addInitScript(()=>{window.violations=[];document.addEventListener('securitypolicyviolation',e=>window.violations.push(e.violatedDirective));});
      await page.goto(process.argv[2]);
      await page.waitForFunction(()=>document.querySelector('header img')?.naturalWidth>0);
      const image=await page.locator('header img').boundingBox();
      assert.ok(image.width<=40&&image.height<=40);
      const contrast=await page.locator('body').evaluate(el=>{
        const s=getComputedStyle(el);return [s.backgroundColor,s.color];
      });
      assert.notEqual(contrast[0],contrast[1]);
      if(colorScheme==='dark'){
        assert.equal(contrast[0],'rgb(20, 24, 26)');
        assert.equal(contrast[1],'rgb(238, 243, 235)');
      }
      assert.equal(await page.locator('link[rel="icon"]').getAttribute('href'),'/icon.svg');
      await page.getByRole('searchbox',{name:'Search available books'}).fill('Plato');
      await page.waitForFunction(()=>document.querySelector('#count').textContent.includes('EPUB editions'));
      const one=page.getByRole('button',{name:'Get this EPUB'}).first();
      await one.waitFor();assert.equal(await one.isEnabled(),false);
      await page.locator('#rights').check();assert.equal(await one.isEnabled(),true);
      assert.ok(await page.getByRole('heading',{name:'Full offline collection (optional)'}).isVisible());
      const button=await page.getByRole('button',{name:'Import both ZIPs from Downloads'}).boundingBox();
      assert.ok(button.height>=44);
      assert.deepEqual(await page.evaluate(()=>window.violations),[]);
      console.log(colorScheme+': mobile setup under paired-app CSP, bounded glyph, readable controls and explicit book selection passed');
      await page.close();
    }
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
