(() => {
  const head = document.querySelector('.demo-head'),
    toggle = document.querySelector('.mobile-menu'),
    nav = document.querySelector('.nav-links'),
    modal = document.querySelector('#concept-modal');
  toggle?.addEventListener('click', () => {
    const v = head.classList.toggle('is-open');
    toggle.setAttribute('aria-expanded', String(v));
  });
  nav?.querySelectorAll('a').forEach((a) =>
    a.addEventListener('click', () => {
      head.classList.remove('is-open');
      toggle?.setAttribute('aria-expanded', 'false');
    }),
  );
  document
    .querySelectorAll('[data-demo-action]')
    .forEach((b) => b.addEventListener('click', () => modal?.showModal()));
  modal?.querySelector('.close')?.addEventListener('click', () => modal.close());
  modal?.addEventListener('click', (e) => {
    if (e.target === modal) modal.close();
  });
})();
document
  .querySelector('[data-close-concept]')
  ?.addEventListener('click', () => document.querySelector('#concept-modal').close());
