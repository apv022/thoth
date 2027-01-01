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
        await page.waitForTimeout(120); // Lift without flinging. Chromium consumes the next tap to stop a fling.
        await client.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
      };
      const errors=[];
      page.on('request',r=>{if(/^https?:/.test(r.url())&&new URL(r.url()).origin!==process.argv[2])errors.push(r.url())});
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
      await page.locator('#list .illustrated[data-edition="pdf"]').waitFor();
      if(label==='mobile')await toggle.click();
      await page.locator('#shelf-nav [data-shelf=""]').click();
      await page.locator('#full').uncheck();
      await page.locator('#query').fill('');
      await page.locator('#list .illustrated[data-edition="epub"]').waitFor();
      await page.locator('#list .illustrated[data-edition="pdf"]').waitFor();
      await page.locator('#list [data-edition="plain"] img').waitFor({state:'detached'});
      assert.equal(await page.locator('[data-edition="plain"] strong').textContent(),'A Book of Quiet Hours');
      assert.equal(await page.locator('#list .jacket img').first().getAttribute('loading'),'lazy');
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,label+'-covers.png'),fullPage:true});
      const front=page.locator('#list [data-edition="epub"]');
      if(label==='mobile')await front.tap();else await front.click();
      await page.locator('#title').click();
      await page.locator('#edition-cover .illustrated').waitFor();
      if(label==='mobile'){
        await page.setViewportSize({width:320,height:640});
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        await page.setViewportSize(viewport);
      }
      const progress=await page.evaluate(()=>localStorage.getItem('position:epub'));
      await page.getByRole('button',{name:'Use typography'}).click();
      await page.getByText('Using typography.',{exact:true}).waitFor();
      assert.equal(await page.locator('#edition-cover .illustrated').count(),0);
      await page.getByRole('button',{name:'Refresh from book'}).click();
      await page.locator('#edition-cover .illustrated').waitFor();
      assert.equal(await page.evaluate(()=>localStorage.getItem('position:epub')),progress);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,label+'-detail.png')});
      await page.locator('#title').click();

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
      const mobile=label==='mobile';
      const activate=button=>mobile?button.tap():button.click();
      const enter=async()=>{
        await activate(page.getByRole('button',{name:'Enter fullscreen'}));
        await page.getByRole('button',{name:'Exit fullscreen'}).waitFor();
        if(!mobile)await page.waitForFunction(()=>document.fullscreenElement?.id==='reading');
        for(const id of ['library-sidebar','menu-toggle','reader-actions','back','title','swipe-edge']){
          assert.equal(await page.locator('#'+id).isVisible(),false,id);
        }
      };
      const exited=async()=>{
        await page.waitForFunction(()=>!document.fullscreenElement&&!history.state?.thothFullscreen&&!document.documentElement.classList.contains('immersive'));
        assert.ok(await page.locator('#back').isVisible());
      };
      const fits=async selector=>{
        const rect=await page.locator(selector).boundingBox();
        const {width,height}=page.viewportSize();
        assert.ok(rect&&rect.x>=0&&rect.y>=0&&rect.x+rect.width<=width+1&&rect.y+rect.height<=height+1,selector+JSON.stringify(rect));
      };
      if(mobile)await page.evaluate(()=>Object.defineProperty(document,'fullscreenEnabled',{value:false}));
      await page.waitForFunction(()=>document.querySelector('iframe')?.dataset.ready==='');
      const offset=()=>epub.locator('html').evaluate(el=>el.scrollTop);
      await epub.locator('html').evaluate(el=>el.scrollTop=420);
      assert.equal(await offset(),420);
      await enter();
      for(const selector of ['iframe','#prev','#chapter','#next','#fullscreen'])await fits(selector);
      assert.ok(await offset()>0);
      await epub.locator('p').nth(10).evaluate(el=>el.ownerDocument.getSelection().selectAllChildren(el));
      await page.keyboard.press('ArrowLeft');
      assert.equal(await page.locator('#chapter').inputValue(),'1');
      await epub.locator('html').evaluate(el=>el.ownerDocument.getSelection().removeAllRanges());
      if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,label+'-fullscreen.png')});
      if(mobile){
        const pinch=async distance=>client.send('Input.dispatchTouchEvent',{
          type:distance===0?'touchEnd':distance===30?'touchStart':'touchMove',
          touchPoints:distance?[{id:1,x:190-distance,y:300},{id:2,x:190+distance,y:300}]:[]
        });
        for(const distance of [30,50,75,100,125,0])await pinch(distance);
        await page.waitForFunction(()=>visualViewport.scale>1);
        assert.equal(await page.locator('#chapter').inputValue(),'1');
        await client.send('Emulation.setPageScaleFactor',{pageScaleFactor:1});
        await page.setViewportSize({width:844,height:390});
        await fits('iframe');await fits('#fullscreen');
        await page.setViewportSize(viewport);
        await page.goBack();
      }else{
        await epub.locator('body').evaluate(el=>el.ownerDocument.defaultView.focus());
        await page.keyboard.press('Escape');
      }
      await exited();
      assert.equal(await offset(),420);
      await enter();
      if(mobile)await swipe(80,120,180);
      else await page.keyboard.press('ArrowLeft');
      await text.waitFor();
      await activate(page.locator('#fullscreen'));
      await exited();
      assert.equal(await page.locator('#chapter').inputValue(),'0');
      await page.reload();
      await page.locator('#list').getByRole('button',{name:'Fixture EPUB'}).click();
      await text.waitFor();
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
      if(mobile)await page.evaluate(()=>Object.defineProperty(document,'fullscreenEnabled',{value:false}));
      await enter();
      await fits('#pdf-text-body');
      assert.equal(await image.isVisible(),false);
      await activate(page.locator('#pdf-next'));
      await page.getByText('No indexed text for this page.').waitFor();
      await activate(page.locator('#pdf-prev'));
      await page.locator('#pdf-text-body').getByText('Text PDF',{exact:true}).waitFor();
      await activate(page.locator('#fullscreen'));
      await exited();
      await page.locator('#pdf-text summary').click();
      await enter();
      for(const selector of ['#pdf-viewport','#pdf-prev','#pdf-next','#pdf-page','#pdf-zoom','#fullscreen'])await fits(selector);
      if(mobile)await swipe(300,130,-170);
      else await page.keyboard.press('ArrowRight');
      await rendered();
      assert.equal(await image.getAttribute('alt'),'PDF page 2 of 2');
      await activate(page.locator('#fullscreen'));
      await exited();
      assert.equal(await page.evaluate(()=>localStorage.getItem('position:pdf')),'1');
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
      await enter();
      if(mobile){
        await page.setViewportSize({width:844,height:390});
        await fits('#pdf-viewport');await fits('#fullscreen');
        await swipe(450,130,170);
        assert.equal(await page.locator('#pdf-page').inputValue(),'2');
      }
      await page.locator('#pdf-viewport').evaluate(el=>el.scrollTo(100,230));
      await activate(page.locator('#fullscreen'));
      await exited();
      assert.equal(await page.locator('#pdf-zoom').inputValue(),'150');
      assert.ok(await page.locator('#pdf-viewport').evaluate(el=>el.scrollLeft>0));
      assert.ok(await page.evaluate(()=>window.scrollY>0));
      await page.reload();
      await page.locator('#list').getByRole('button',{name:'Fixture PDF'}).click();
      await rendered();
      assert.equal(await page.locator('#pdf-page').inputValue(),'2');
      await page.setViewportSize(viewport);
      await page.goto(process.argv[2]+'/?book=pdf&page=1&other=kept');
      await rendered();
      assert.equal(new URL(page.url()).search,'?other=kept');
      assert.equal(await page.locator('#pdf-page').inputValue(),'1');
      assert.equal(await page.evaluate(()=>localStorage.getItem('position:pdf')),'1');
      await page.reload();
      await page.locator('#list').getByRole('button',{name:'Fixture PDF'}).click();
      await rendered();
      assert.equal(await page.locator('#pdf-page').inputValue(),'2');
      await page.click('#pdf-prev');
      await rendered();
      assert.equal(await page.evaluate(()=>localStorage.getItem('position:pdf')),'0');
      await page.evaluate(()=>localStorage.setItem('position:epub','0'));
      await page.goto(process.argv[2]+'/?book=epub&page=2&anchor=fig1');
      await page.waitForFunction(()=>document.querySelector('iframe')?.dataset.ready==='');
      assert.equal(await page.locator('#chapter').inputValue(),'1');
      await page.waitForFunction(()=>{
        const w=document.querySelector('iframe').contentWindow;
        const top=w.document.getElementById('fig1').getBoundingClientRect().top;
        return w.scrollY>0 && top>=0 && top<w.innerHeight;
      });
      assert.equal(await page.evaluate(()=>localStorage.getItem('position:epub')),'0');
      assert.equal(new URL(page.url()).search,'');
      await page.goto(process.argv[2]+'/?book=epub&page=2');
      await page.waitForFunction(()=>document.querySelector('iframe')?.dataset.ready==='');
      assert.equal(await page.locator('#chapter').inputValue(),'1');
      assert.equal(await page.evaluate(()=>localStorage.getItem('position:epub')),'1');
      await page.click('#back');
      if(mobile)await page.click('#menu-toggle');
      await page.click('#guides-link');
      await page.waitForSelector('a[href="#newton"]');
      assert.equal(await page.locator('h1').textContent(),'Study guides');
      await page.click('a[href="#newton"]');
      await page.waitForSelector('h1:text("Moon")');
      assert.equal(await page.locator('#download').getAttribute('download'),'newton.md');
      assert.ok(await page.locator('#reading a em').count());
      assert.equal(await page.locator('#reading .local').count(),0);
      await page.locator('.skip').evaluate(a=>a.click());
      assert.equal(new URL(page.url()).hash,'#newton');
      await page.fill('#find','Newton');
      assert.ok(await page.locator('#results a').count()>1);
      assert.ok(!(await page.locator('#results').textContent()).includes(']('));
      await page.fill('#find','Who holds the reins');
      await page.locator('#results a[href*="who-holds-the-reins"]').first().click();
      await page.waitForSelector('#section-who-holds-the-reins');
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await page.locator('#reading a[href^="#sources-core-study/"]').first().click();
      await page.waitForSelector('#reading h1:text("Source notes")');
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await page.click('[href="/study.html?thoth"]');
      await page.waitForSelector('.grid');
      if(mobile)await page.click('#toggle');
      await page.fill('#query','ink');
      await page.press('#query','Enter');
      await page.click('[href="#topic/ink"]');
      await page.fill('textarea','Private fixture');
      await page.reload();
      assert.equal(await page.locator('textarea').inputValue(),'Private fixture');
      await page.click('[href="#claim/ink-red"]');
      await page.click('[href="#source/red"]');
      await page.click('[href="#claim/paper-red"]');
      await page.click('[href="#topic/paper"]');
      assert.equal(await page.locator('textarea').inputValue(),'');
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await page.click('[href="#canvas/topic/paper"]');
      await page.waitForSelector('#surface [data-node]');
      const savedCanvas=()=>page.locator('.canvas-area small').filter({hasText:'Saved'}).waitFor();
      await savedCanvas();
      const previous=await page.locator('[data-node]').count();
      const bounds=await page.locator('#surface').boundingBox();
      const px=bounds.x+50,py=bounds.y+60;
      if(mobile){
        await page.touchscreen.tap(px,py); await page.touchscreen.tap(px,py);
      }else await page.mouse.dblclick(px,py);
      await savedCanvas();
      assert.equal(await page.locator('[data-node]').count(),previous+1);
      await page.getByRole('button',{name:'Undo',exact:true}).click();
      await savedCanvas();
      assert.equal(await page.locator('[data-node]').count(),previous);
      await page.getByRole('button',{name:'Redo',exact:true}).click();
      await savedCanvas();
      await page.reload();
      await page.waitForSelector('[data-node]');
      assert.equal(await page.locator('[data-node]').count(),previous+1);
      assert.deepEqual(errors,[]);
      console.log(label+': Local covers, search, detail, fullscreen, resume, Sol staged EPUB contrast, navigation & highlights; text + scanned PDF previews, zoom, page text and original fallback passed');
      await page.close();
    }
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
