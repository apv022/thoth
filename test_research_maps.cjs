'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const js=read('study.js');
new Function(js);
new Function(read('board.js'));
const modelSrc=js.slice(js.indexOf('function researchMapModel'),js.indexOf('function researchMap(t)'));
const ctx=vm.createContext({});
vm.runInContext(modelSrc,ctx);
const model=ctx.researchMapModel;
const graphs=['core-study','psychology'].map(n=>JSON.parse(read('seeds/'+n+'.json')));
const ts=new Map(graphs.flatMap(g=>g.topics).map(t=>[t.id,t]));
const ss=new Map(graphs.flatMap(g=>g.sources).map(s=>[s.id,s]));
for(const mobile of [false,true])for(const t of ts.values()){
  const m=model(t,ts,ss,0,0,mobile),by=new Map(m.nodes.map(n=>[n.id,n]));
  assert.equal(by.size,m.nodes.length);
  assert.equal(m.nodes.filter(n=>n.kind==='claim').length,Math.min(t.claims.length,12));
  assert.equal(m.nodes.filter(n=>n.kind==='source').length,new Set(t.claims.slice(0,12).map(c=>c.source)).size);
  assert.equal(m.edges.filter(e=>e.label==='Reading').length,m.nodes.filter(n=>n.kind==='claim').length);
  assert.equal(m.edges.filter(e=>e.label==='Cites').length,m.nodes.filter(n=>n.kind==='claim').length);
  for(const e of m.edges){assert.ok(by.has(e.from)&&by.has(e.to));if(e.label==='Cites')assert.equal(by.get(e.from).data.source,by.get(e.to).data.id)}
  for(const x of m.nodes){
    assert.ok(x.x>=0&&x.y>=0&&x.x+x.w<=m.width&&x.y+x.h<=m.height);
    assert.ok(x.h>=96&&x.w>=180);
    for(const y of m.nodes)if(x.id!==y.id)assert.ok(x.x+x.w<=y.x||y.x+y.w<=x.x||x.y+x.h<=y.y||y.y+y.h<=x.y,'overlap '+x.id+' '+y.id);
  }
}
const mind=model(ts.get('mind'),ts,ss);
assert.equal(mind.nodes.filter(n=>n.kind==='claim').length,4);
assert.equal(mind.nodes.filter(n=>n.kind==='source').length,4);
const huge={...ts.get('mind'),claims:Array.from({length:25},(_,i)=>({...ts.get('mind').claims[0],id:'c'+i}))};
assert.equal(model(huge,ts,ss).nodes.filter(n=>n.kind==='claim').length,12);
assert.equal(model(huge,ts,ss,24).nodes.filter(n=>n.kind==='claim').length,1);
const female=ts.get('psy-q-female-map'),fm=model(female,ts,ss);
const related=fm.nodes.filter(n=>n.kind==='related');
assert.equal(related.length,12);
assert.equal(new Set(related.map(n=>n.y)).size,3);
assert.equal(new Set(related.map(n=>n.x)).size,4);
const phone=model(female,ts,ss,0,0,true);
assert.equal(new Set(phone.nodes.filter(n=>n.kind==='related').map(n=>n.y)).size,6);
const initial=ctx.researchMapInitialScale;
assert.ok(initial(1208,fm.width)>.95);
assert.ok(initial(360,phone.width)>=.86);
console.log(ts.size+' topic maps at desktop and phone widths: citation edges, source deduplication, layout, readable initial scale, pagination OK.');
