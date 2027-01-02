(() => {
  const head = document.querySelector('.site-head'),
    menu = document.querySelector('.menu-toggle'),
    nav = document.querySelector('#site-nav');
  menu?.addEventListener('click', () => {
    const open = head.classList.toggle('menu-open');
    menu.setAttribute('aria-expanded', String(open));
    menu.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
  });
  nav?.querySelectorAll('a').forEach((a) =>
    a.addEventListener('click', () => {
      head.classList.remove('menu-open');
      menu?.setAttribute('aria-expanded', 'false');
    }),
  );
  const dialog = document.querySelector('#demo-dialog');
  document
    .querySelectorAll('[data-demo-action]')
    .forEach((b) => b.addEventListener('click', () => dialog?.showModal()));
  dialog?.querySelector('[data-close-dialog]')?.addEventListener('click', () => dialog.close());
  dialog?.addEventListener('click', (e) => {
    if (e.target === dialog) dialog.close();
  });
})();
