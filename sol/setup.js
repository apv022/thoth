'use strict';
const el=id=>document.getElementById(id);
const tag=(name,text)=>Object.assign(document.createElement(name),{textContent:text});
let books=[], busy=false, shown=40;
function render(){
  const query=el('query').value.trim().toLowerCase();
  const rows=books.filter(b=>[b.title,b.author,b.translator,b.id,b.tags?.flat().join(' ')].join(' ').toLowerCase().includes(query));
  el('count').textContent=rows.length+' EPUB editions in the source catalog';
  el('more').hidden=rows.length<=shown;
  el('books').replaceChildren();
  for(const b of rows.slice(0,shown)){
    const li=tag('li','');
    li.append(tag('h3',b.title),tag('small',[b.author,b.translator&&'Translated by '+b.translator,b.language].filter(Boolean).join(' · ')));
    const actions=tag('div','');actions.className='actions';
    const source=tag('a','Review source and rights ↗');
    source.href='https://www.gutenberg.org/ebooks/'+b.id;source.target='_blank';source.rel='noopener';
    const button=tag('button',b.cached?'Read cached book':'Get this EPUB');
    button.type='button';button.className='primary';button.disabled=busy||(!b.cached&&!el('rights').checked);
    button.onclick=()=>{
      if(b.cached){location.assign('/?book='+encodeURIComponent(b.id));return;}
      if(!el('rights').checked||busy)return;
      download(b);
    };
    actions.append(button,source);li.append(actions);el('books').append(li);
  }
}
async function download(book){
  busy=true;render();
  el('status').textContent='Downloading and checking '+book.title+'…';
  try{
    const response=await fetch('/get-book',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({id:book.id,reviewed:true})});
    const result=await response.json();
    if(!response.ok)throw Error(result.error||'Download unavailable');
    el('status').textContent='Book cached. Opening reading room…';
    location.assign('/?book='+encodeURIComponent(book.id));
  }catch(error){
    el('status').textContent='Could not obtain the edition: '+error.message+'. You can try again or import the full library.';
    busy=false;render();
  }
}
el('query').oninput=()=>{shown=40;render()};
el('rights').onchange=render;
el('more').onclick=()=>{shown+=40;render()};
fetch('/catalog-index').then(r=>{if(!r.ok)throw Error('Catalog unavailable');return r.json()}).then(data=>{
  books=data.books;
  el('full-ready').hidden=!data.full;
  el('individual').hidden=data.full;
  el('library-ready').hidden=!data.ready;
  if(!data.full)render();
}).catch(()=>{el('status').textContent='The source catalog is unavailable. Existing local library archives can still be imported.'});
