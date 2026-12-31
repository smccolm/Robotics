// A single entry point keeps the Compact lab independent of archived viewers.
const $=id=>document.getElementById(id);
const tabs=[...document.querySelectorAll('[data-tab]')];
let selected,compact,wheels,generation=0;
async function openView(){
  const ticket=++generation;
  const hash=location.hash.slice(1);
  const wheel=hash==='wheel'||(hash.startsWith('wheel-')&&hash!=='wheel-still');
  const mode=wheel?'wheel':hash==='drive-demo'?'demo':'compact';
  tabs.forEach(b=>{
    const on=b.dataset.tab===mode;
    b.classList.toggle('active',on);
    b.setAttribute('aria-pressed',String(on));
  });
  if(selected&&selected!==mode)window.dispatchEvent(new Event('leave-compact'));
  if(!wheel)wheels?.pause();
  $('compact').hidden=wheel;$('wheel').hidden=!wheel;
  selected=mode;
  try{
    if(wheel){
      const module=await import('/compact_wheels.js');
      wheels=await module.startWheels();
      if(ticket===generation)wheels.open(hash.slice(6)||'assembled');
    }else{
      const module=await import('/compact.js');
      compact=await module.start();
      if(ticket===generation)compact.byLink(true);
    }
  }catch(error){
    $(wheel?'wheelHint':'afHint').textContent='Unable to load the Compact model. '+error.message;
    console.error(error);
  }
}
for(const b of tabs)b.onclick=()=>{
  const hash={compact:'#compact-studio',wheel:'#wheel-assembled',demo:'#drive-demo'}[b.dataset.tab];
  if(location.hash===hash)openView();else location.hash=hash;
};
window.addEventListener('hashchange',openView);
openView();
