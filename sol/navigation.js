fetch('/_sol/nav').then(r=>r.json()).then(({home})=>{
  if(!/^https?:\/\//.test(home))return;
  const link=document.getElementById('home');
  link.href=home;
  link.hidden=false;
});
