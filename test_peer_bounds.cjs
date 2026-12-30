'use strict';
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const peer={name:'Peer',origin:'https://catalog.example'};
const row={title:'One',author:'A',edition:'Second',language:'en',date:'2021',format:'text',category:'ARTS',subject:'Design',
  access:{kind:'download',path:'/open/one.txt',media:'txt',rights:'CC0 text fixture'}};
const client=vm.runInNewContext(fs.readFileSync('peers.js','utf8')+';PeerSearch',{
  URL,AbortController,TextDecoder,clearTimeout,setTimeout:(f,t)=>t===3500?setTimeout(f,80):setTimeout(f,t).unref(),
  fetch:async(url,options)=>{
    assert.equal(options.credentials,'omit');
    assert.equal(options.redirect,'error');
    const q=JSON.parse(options.body).q;
    if(q==='slow')await new Promise((_,reject)=>options.signal.addEventListener('abort',reject));
    const records={
      cover:[{...row,cover:{path:'/covers/atlas.png',rights:'Original',sha256:'1'.repeat(64)}}],
      tracker:[{...row,cover:{path:'//untrusted.example/atlas.png',rights:'Original',sha256:'1'.repeat(64)}}],
      wronghash:[{...row,access:{...row.access,sha256:'oops',bytes:12}}],
      huge:[{...row,access:{...row.access,sha256:'1'.repeat(64),bytes:9000000}}],
      valid:[row],badpath:[{...row,access:{...row.access,path:'//other.example/file.txt'}}],
      tooMany:Array(33).fill(row),oversize:[{...row,note:'a'.repeat(100000)}],
      conflict:[{...row,doi:'10.1111/a'},{...row,doi:'10.1111/b'}],
      invalid:[{...row,isbn:'123'}]
    }[q];
    return new Response(JSON.stringify({schema:'bibliotheca-search/1',records}),{headers:{'Content-Type':'application/json'}});
  }
});
(async()=>{
  const test=q=>new Promise(resolve=>client.search([peer],q,(rows,pending,failed)=>resolve({rows,failed})));
  assert.equal((await test('cover')).rows[0].art.url,'https://catalog.example/covers/atlas.png');
  assert.equal((await test('tracker')).rows[0].art,undefined);
  const good=await test('valid');
  assert.equal(good.rows[0].access.url,'https://catalog.example/open/one.txt');
  assert.equal(good.rows[0].tags[0][0],'Arts');
  assert.equal((await test('conflict')).rows.length,2);
  for(const q of ['badpath','wronghash','huge','tooMany','oversize','invalid','slow'])assert.equal((await test(q)).failed,1,q);
  console.log('Approved origin, normalized categories, conflicts, malformed records, page and payload limits, timeout passed');
})().catch(e=>{console.error(e);process.exitCode=1});
