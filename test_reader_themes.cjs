'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.THOTH_TEST_CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox']});
  try{
    for(const [label,viewport] of [['desktop',{width:1000,height:960}],['mobile',{width:390,height:844}]]){
      const page=await browser.newPage({viewport,colorScheme:'dark',hasTouch:label==='mobile',isMobile:label==='mobile'});
      const client=await page.context().newCDPSession(page);
      const swipe=async(x,y,dx,dy=0)=>{
        await client.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y}]});
        for(let i=1;i<=5;i++)await client.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x+dx*i/5,y:y+dy*i/5}]});
        await client.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
      };
      const errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      await page.goto(process.argv[2]);
      assert.equal(await page.locator('link[rel="icon"]').getAttribute('href'),'/icon.svg');
      await page.waitForFunction(()=>document.querySelector('header .brand img')?.naturalWidth>0);
      assert.equal(await page.locator('header .brand img').getAttribute('src'),'/icon.svg');
      const toggle=page.locator('#menu-toggle');
      if(label==='mobile'){
        const rail=page.locator('#library-sidebar');
        assert.equal(await rail.isVisible(),false);
        await swipe(8,220,180);
        await rail.waitFor({state:'visible'});
        assert.equal(await toggle.getAttribute('aria-expanded'),'true');
        assert.equal(await page.locator('main').evaluate(el=>el.inert),true);
        await page.keyboard.press('Tab');
        await page.waitForFunction(()=>document.querySelector('#library-sidebar').contains(document.activeElement));
        await swipe(210,200,-150);
        await rail.waitFor({state:'hidden'});
        await toggle.focus();
        await page.keyboard.press('Enter');
        await rail.waitFor({state:'visible'});
        await page.keyboard.press('Tab');
        await page.waitForFunction(()=>document.querySelector('#library-sidebar').contains(document.activeElement));
        await page.keyboard.press('Escape');
        await rail.waitFor({state:'hidden'});
        await page.waitForFunction(()=>document.activeElement===document.querySelector('#menu-toggle'));
        await toggle.click();
      }
      const sidebar=page.locator('header');
      assert.equal(await sidebar.evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(7, 7, 7)');
      await page.locator('#shelf-nav [data-shelf="Esotericism"]').click();
      await page.locator('#list article').first().waitFor();
      assert.equal(await page.locator('#list article').count(),1);
      assert.equal(await page.locator('#shelf-title').textContent(),'Esotericism');
      await page.locator('#full').check();
      await page.locator('#query').fill('Text PDF');
      await page.locator('#filters button[type=submit],#filters > button').first().click();
      await page.waitForFunction(()=>document.querySelector('#count').textContent.startsWith('0 of'));
      if(label==='mobile')await toggle.click();
      await page.locator('#shelf-nav [data-shelf="Religion"]').click();
      await page.waitForFunction(()=>document.querySelector('#count').textContent.startsWith('1 of'));
      if(label==='mobile')await toggle.click();
      await page.locator('#shelf-nav [data-shelf=""]').click();
      await page.locator('#full').uncheck();
      await page.locator('#query').fill('');
      await page.locator('#list').getByRole('button',{name:'Fixture EPUB'}).click();
      const epub=page.frameLocator('#frame iframe');
      const text=epub.getByText('Choose discernment');
      await text.waitFor();
      await page.waitForFunction(()=>document.querySelector('iframe')?.dataset.ready==='');
      const theme=()=>epub.locator('html').getAttribute('data-thoth-theme');
      assert.equal(await theme(),'dark');
      assert.equal(await epub.locator('html').evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(23, 26, 29)');
      assert.equal(await text.evaluate(el=>getComputedStyle(el).color),'rgb(229, 232, 235)');
      assert.equal(await epub.locator('img').evaluate(el=>getComputedStyle(el).filter),'none');
      await page.locator('#reader-actions summary').click();
      await text.evaluate(el=>{const range=el.ownerDocument.createRange(); range.selectNodeContents(el); el.ownerDocument.getSelection().addRange(range);});
      await page.getByRole('button',{name:'Highlight selection'}).click();
      assert.equal(await epub.locator('html').evaluate(el=>el.ownerDocument.defaultView.CSS.highlights.get('saved').size),1);
      await page.locator('#reader-actions summary').click();
      if(label==='mobile'){const bounds=await page.locator('#controls').evaluate(el=>[...el.children].map(x=>{const r=x.getBoundingClientRect();return [r.top,r.height,r.width]})); assert.equal(new Set(bounds.map(x=>x[0])).size,1);assert.ok(bounds.every(x=>x[1]>=44&&x[2]>=44)); const b=await page.locator('#frame iframe').boundingBox();assert.ok(b.height>=viewport.height*.65);}
      await page.emulateMedia({colorScheme:'light'});
      assert.equal(await theme(),'dark');
      assert.equal(await page.locator('body').evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(16, 16, 16)');
      assert.equal(await page.locator('#reader-appearance, #app-theme').count(),0);
      if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,label+'-epub.png')});
      await epub.getByRole('link',{name:'Next in book'}).click();
      await epub.getByText('Second chapter').waitFor();
      await page.locator('#prev').click();
      await text.waitFor();
      await epub.locator('body').evaluate(el=>el.ownerDocument.defaultView.focus());
      await page.keyboard.press('ArrowRight');
      await epub.getByText('Second chapter').waitFor();
      if(label==='mobile'){
        const b=await page.locator('#frame iframe').boundingBox();
        await swipe(b.x+b.width*.25,b.y+Math.min(140,b.height*.3),b.width*.5);
        await text.waitFor();
        const b2=await page.locator('#frame iframe').boundingBox();
        await swipe(b2.x+b2.width*.75,b2.y+Math.min(140,b2.height*.3),-b2.width*.5);
        await epub.getByText('Second chapter').waitFor();
      }
      assert.equal(await theme(),'dark');
      await page.reload();
      await page.locator('#list').getByRole('button',{name:'Fixture PDF'}).click();
      assert.ok(await page.evaluate(()=>JSON.parse(localStorage.getItem('thoth-recent')).includes('epub')));
      assert.equal(await page.locator('#reading').getAttribute('data-page-theme'),'dark');
      const image=page.locator('#pdf-viewport img');
      const rendered=async()=>{
        await image.waitFor();
        await page.waitForFunction(()=>document.querySelector('#pdf-viewport img')?.naturalWidth>0);
        assert.match(await image.evaluate(el=>getComputedStyle(el).filter),/invert\(1\)/);
      };
      await rendered();
      assert.equal(await image.getAttribute('alt'),'PDF page 1 of 2');
      if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,label+'-text-pdf.png')});
      await page.getByText('Page text (when indexed)').click();
      await page.locator('#pdf-text-body').getByText('Text PDF',{exact:true}).waitFor();
      await page.getByRole('button',{name:'Next PDF page'}).click();
      await rendered();
      await page.locator('#pdf-page').focus();
      await page.keyboard.press('ArrowLeft'); // editing controls must not flip pages
      assert.equal(await image.getAttribute('alt'),'PDF page 2 of 2');
      await page.locator('#pdf-page').blur();
      await page.keyboard.press('ArrowLeft');
      await rendered();
      assert.equal(await image.getAttribute('alt'),'PDF page 1 of 2');
      if(label==='mobile'){
        await image.scrollIntoViewIfNeeded();
        const box=await image.boundingBox();
        const y=Math.max(90,Math.min(viewport.height-100,box.y+120));
        await swipe(box.x+box.width*.75,y,-box.width*.5);
        await rendered();
      }else{
        await page.keyboard.press('ArrowRight');
        await rendered();
      }
      assert.equal(await image.getAttribute('alt'),'PDF page 2 of 2');
      if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,label+'-scan-pdf.png')});
      await page.locator('#pdf-zoom').selectOption('150');
      assert.equal(await page.locator('#pdf-viewport').evaluate(el=>el.classList.contains('zoomed')),true);
      assert.equal(await page.locator('#pdf-viewport').evaluate(el=>el.style.getPropertyValue('--pdf-zoom')),'150%');
      assert.match(await page.getByRole('link',{name:/Open original PDF/}).getAttribute('href'),/#page=2$/);
      await page.emulateMedia({colorScheme:'dark'});
      await rendered();
      await page.emulateMedia({colorScheme:'light'});
      await rendered();
      assert.equal(await page.locator('#pdf-dark').isVisible(),true);
      assert.deepEqual(errors,[]);
      console.log(label+': Sol staged EPUB contrast, navigation & highlights; text + scanned PDF previews, zoom, page text and original fallback passed');
      await page.close();
    }
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
