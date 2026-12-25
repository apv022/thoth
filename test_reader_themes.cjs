'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.THOTH_TEST_CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox']});
  try{
    for(const [label,viewport] of [['desktop',{width:1000,height:960}],['mobile',{width:390,height:844}]]){
      const page=await browser.newPage({viewport,colorScheme:'dark'});
      const errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      await page.goto(process.argv[2]);
      assert.equal(await page.locator('link[rel="icon"]').getAttribute('href'),'/icon.svg');
      await page.waitForFunction(()=>document.querySelector('header .brand img')?.naturalWidth>0);
      assert.equal(await page.locator('header .brand img').getAttribute('src'),'/icon.svg');
      await page.getByRole('button',{name:'Fixture EPUB'}).click();
      const epub=page.frameLocator('#frame iframe');
      const text=epub.getByText('Choose discernment');
      await text.waitFor();
      await page.waitForFunction(()=>document.querySelector('iframe')?.dataset.ready==='');
      const theme=()=>epub.locator('html').getAttribute('data-thoth-theme');
      assert.equal(await theme(),'dark');
      assert.equal(await epub.locator('html').evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(23, 26, 29)');
      assert.equal(await text.evaluate(el=>getComputedStyle(el).color),'rgb(229, 232, 235)');
      assert.equal(await epub.locator('img').evaluate(el=>getComputedStyle(el).filter),'none');
      await text.evaluate(el=>{const range=el.ownerDocument.createRange(); range.selectNodeContents(el); el.ownerDocument.getSelection().addRange(range);});
      await page.getByRole('button',{name:'Highlight selection'}).click();
      assert.equal(await epub.locator('html').evaluate(el=>el.ownerDocument.defaultView.CSS.highlights.get('saved').size),1);
      await page.locator('#reader-appearance').selectOption('light');
      assert.equal(await theme(),'light');
      await page.locator('#reader-appearance').selectOption('dark');
      assert.equal(await theme(),'dark');
      if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,label+'-epub.png')});
      await epub.getByRole('link',{name:'Next in book'}).click();
      await epub.getByText('Second chapter').waitFor();
      assert.equal(await theme(),'dark');
      await page.reload();
      await page.getByRole('button',{name:'Fixture PDF'}).click();
      assert.equal(await page.locator('#reader-appearance').inputValue(),'dark');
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
      assert.equal(await image.getAttribute('alt'),'PDF page 2 of 2');
      if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,label+'-scan-pdf.png')});
      await page.locator('#pdf-zoom').selectOption('150');
      assert.equal(await page.locator('#pdf-viewport').evaluate(el=>el.style.getPropertyValue('--pdf-zoom')),'150%');
      assert.match(await page.getByRole('link',{name:/Open original PDF/}).getAttribute('href'),/#page=2$/);
      await page.locator('#reader-appearance').selectOption('light');
      assert.equal(await page.locator('#pdf-dark').isVisible(),false);
      assert.match(await page.locator('#frame iframe').getAttribute('src'),/#page=2$/);
      await page.locator('#reader-appearance').selectOption('system');
      await rendered();
      await page.emulateMedia({colorScheme:'light'});
      await page.waitForFunction(()=>document.querySelector('#pdf-dark').hidden);
      assert.deepEqual(errors,[]);
      console.log(label+': Sol staged EPUB contrast, navigation & highlights; text + scanned PDF previews, zoom, page text and original fallback passed');
      await page.close();
    }
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
