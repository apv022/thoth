'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const [url,east,west]=process.argv.slice(2);
const filesize=Number(process.argv[5]);
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.THOTH_TEST_CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox']});
  try{
    for(const [device,width,height] of [['desktop',1360,940],['mobile',390,844]]){
      const mobile=device==='mobile';
      const page=await browser.newPage({viewport:{width,height},isMobile:mobile,hasTouch:mobile});
      const errors=[],images=[],files=[],downloads=[];
      const press=async loc=>mobile?loc.tap():loc.click();
      const click=s=>press(page.locator(s));
      const book=name=>page.getByRole('button',{name,exact:true});
      page.on('pageerror',e=>errors.push(e.message));
      page.on('download',d=>downloads.push(d));
      page.on('request',r=>{
        const u=new URL(r.url());
        if(u.protocol==='blob:')return;
        if(u.pathname.startsWith('/covers/'))images.push(r.url());
        if(u.pathname.startsWith('/open/'))files.push(r.url());
        if(u.origin===url){
          if(/^\/(covers|open|file)\//.test(u.pathname))errors.push(r.url());
        }else if(![east,west].includes(u.origin))errors.push(r.url());
      });
      const shot=async tag=>{
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        await page.waitForTimeout(300);
        if(process.env.THOTH_TEST_SCREENSHOTS)await page.screenshot({path:path.join(process.env.THOTH_TEST_SCREENSHOTS,'Artwork-'+device+'-'+tag+'.png')});
      };
      page.setDefaultTimeout(6500);
      await page.goto(url);
      await click('#index-view');
      await click('#peer-list label:first-child');
      await click('#peer-list label:last-child');
      await click('#filters [type=submit]');
      await page.waitForFunction(()=>document.querySelectorAll('#list article').length===50);
      assert.equal(images.length,0);
      assert.equal(files.length,0);
      await shot('off');
      await click('#peer-covers');
      await page.waitForFunction(()=>document.querySelectorAll('#list canvas').length>=Math.min(5,Math.floor(innerWidth/120)));
      await page.waitForTimeout(500);
      const visible=await page.locator('#list .jacket').evaluateAll(els=>els.filter(el=>el.getBoundingClientRect().top<innerHeight).length);
      const loaded=await page.locator('#list canvas').count();
      assert.equal(loaded,images.length);
      assert.ok(loaded>=3&&loaded<=visible&&loaded<24);
      assert.equal(new Set(images).size,images.length);
      console.log(device,'visible',visible,'PNG requests',images.length,'before opt-in 0');
      await shot('covers');
      const first=book('Atlas of Distant Suns');
      await press(first);
      await page.locator('#edition-art canvas').waitFor();
      assert.match(await page.locator('#edition-facts').textContent(),/Provider illustration/);
      assert.equal(images.length,loaded);
      await shot('detail');
      async function save(i){
        const [dl]=await Promise.all([page.waitForEvent('download'),click('#edition-external button')]);
        assert.equal(dl.suggestedFilename(),i+'.txt');
        assert.match(fs.readFileSync(await dl.path(),'utf8'),/Original Bibliotheca Solis fixture/);
        await click('#edition-close');
      }
      await save(0);
      await press(book('The Night Meridian'));
      await save(1);
      assert.deepEqual(files,[east+'/open/0.txt',west+'/open/1.txt']);
      await page.evaluate(()=>scrollTo(0,0));
      await click('#peer-covers');
      assert.equal(await page.locator('#list canvas').count(),0);
      await page.route('**/covers/0.png',r=>r.fulfill({status:404,body:''}));
      await page.route('**/covers/7.png',r=>r.fulfill({contentType:'image/png',body:'tampered'}));
      await click('#peer-covers');
      await page.waitForFunction(()=>document.querySelectorAll('#list [data-art="unavailable"]').length>=2);
      assert.equal(await first.locator('canvas').count(),0);
      assert.equal(await first.locator('strong').first().innerText(),'Atlas of Distant Suns');
      await shot('fallback');
      await press(first);
      for(const [type,body] of [['text/html','bad'],['text/plain','wrong digest']]){
        await page.route('**/open/0.txt',r=>r.fulfill({contentType:type,body:body.padEnd(filesize,' ')}));
        await click('#edition-external button');
        await page.locator('#edition-external [role=status]').filter({hasText:'Nothing saved'}).waitFor();
      }
      assert.equal(downloads.length,2);
      assert.deepEqual(errors,[]);
      console.log(device,'both providers saved verified originals, missing and corrupt covers fell back, bad transfers refused');
      await page.close();
    }
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
