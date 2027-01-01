
// Keep nested menu states in sync when Escape, navigation or the main toggle closes the drawer.
(() => {
  const nav=document.querySelector('.site-header');
  if(!nav)return;
  const toggle=nav.querySelector('.mobile-toggle');
  const services=nav.querySelector('.mobile-services');
  const mobile=nav.querySelector('.mobile-services-btn');
  const desktop=nav.querySelector('.services-trigger');
  function sync(){
    const open=nav.classList.contains('menu-open');
    toggle?.setAttribute('aria-label',open?'Close menu':'Open menu');
    if(!open){
      services?.classList.remove('is-open');
      mobile?.setAttribute('aria-expanded','false');
    }
    if(!nav.querySelector('.services-wrap.is-open'))desktop?.setAttribute('aria-expanded','false');
  }
  nav.addEventListener('click',sync);
  document.addEventListener('keydown',e=>{
    if(e.key!=='Escape')return;
    const drawer=nav.classList.contains('menu-open');
    const menu=nav.querySelector('.services-wrap.is-open');
    if(!drawer&&!menu)return;
    nav.classList.remove('menu-open');
    toggle?.setAttribute('aria-expanded','false');
    menu?.classList.remove('is-open');
    sync();
    if(drawer)toggle?.focus({preventScroll:true});
    else desktop?.focus({preventScroll:true});
  },true);
})();
