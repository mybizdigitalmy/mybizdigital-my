(() => {
  'use strict';
  const prefersReduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  if (prefersReduced) return;

  function prepare(element, start = 180, step = 14) {
    if (!element || element.dataset.mbdRiseReady || element.children.length) return null;
    const text = (element.textContent || '').trim();
    if (!text) return null;
    element.dataset.mbdRiseReady = 'true';
    element.setAttribute('aria-label', text);
    const fragment = document.createDocumentFragment();
    let count = 0;
    const words = text.split(/\s+/);
    words.forEach((word, index) => {
      const wordSpan = document.createElement('span');
      wordSpan.className = 'mbd-entrance-word';
      wordSpan.setAttribute('aria-hidden', 'true');
      for (const char of word) {
        const wrap = document.createElement('span');
        wrap.className = 'mbd-entrance-wrap';
        const face = document.createElement('span');
        face.className = 'mbd-entrance-char';
        face.style.transitionDelay = `${start + Math.min(count * step, 840)}ms`;
        face.textContent = char;
        wrap.appendChild(face);
        wordSpan.appendChild(wrap);
        count++;
      }
      fragment.appendChild(wordSpan);
      if (index < words.length - 1) {
        const space = document.createElement('span');
        space.className = 'mbd-entrance-space';
        space.setAttribute('aria-hidden', 'true');
        space.textContent = '\u00a0';
        fragment.appendChild(space);
      }
    });
    element.replaceChildren(fragment);
    element.classList.add('mbd-page-entrance', 'mbd-rise-ready');
    return element;
  }
  const intro = [
    ['.library-hero h1', 200, 20],
    ['.library-hero .hero-desc', 520, 6],
    ['.about-hero h1', 200, 20],
    ['.about-hero-copy', 520, 6],
    ['.mbd-contact-main > .mbd-contact-container > h1', 200, 20],
    ['.mbd-contact-main > .mbd-contact-container > .mbd-contact-lead', 520, 6],
  ];
  const introEls = intro
    .map(([selector, delay, step]) => prepare(document.querySelector(selector), delay, step))
    .filter(Boolean);
  requestAnimationFrame(() =>
    requestAnimationFrame(() => {
      introEls.forEach((el) => el.classList.add('mbd-rise-visible'));
    }),
  );

  // Observe after the page scripts have populated titles and collected product names.
  // Keep interactive headings and title text inside mockups intact.
  function watchTitles() {
    if (typeof IntersectionObserver === 'undefined') return;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const { target, isIntersecting } of entries) {
          if (!isIntersecting) continue;
          observer.unobserve(target);
          if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) continue;
          // Retain exact text nodes and wrapping for cards, links and long titles.
          const split =
            target.matches('h1,h2') && !target.children.length && !/\S{15,}/.test(target.textContent);
          if (split && prepare(target, 0, 12)) {
            requestAnimationFrame(() =>
              requestAnimationFrame(() => target.classList.add('mbd-rise-visible')),
            );
          } else {
            target.animate?.(
              [
                { opacity: 0, transform: 'translateY(0.65em)', clipPath: 'inset(0 0 100% 0)' },
                { opacity: 1, transform: 'translateY(0)', clipPath: 'inset(-12% 0 -15% 0)' },
              ],
              { duration: 650, easing: 'cubic-bezier(.16,1,.3,1)' },
            );
          }
        }
      },
      { threshold: 0, rootMargin: '0px 0px -12px 0px' },
    );
    document.querySelectorAll('h1,h2,h3,h4,h5,h6,.card-name').forEach((el) => {
      if (
        !el.closest(
          '#mbd-site-footer,.hero-title,[data-mbd-rise-ready],[data-split-ready],.mock-site,[role="dialog"]',
        )
      ) {
        observer.observe(el);
      }
    });
  }
  if (document.readyState === 'complete') watchTitles();
  else document.addEventListener('DOMContentLoaded', watchTitles, { once: true });

  // Reveal each footer item when it reaches the viewport. A tall phone footer
  // can span several screens. Keep the form, live status and hover links intact.
  const footer = document.getElementById('mbd-site-footer');
  if (!footer || typeof IntersectionObserver === 'undefined') return;
  const pending = new Map();
  const running = new Map();
  const motion = window.matchMedia?.('(prefers-reduced-motion: reduce)');
  const observer = new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting } of entries) {
        if (!isIntersecting || !pending.has(target)) continue;
        const { delay, step } = pending.get(target);
        pending.delete(target);
        observer.unobserve(target);
        if (motion?.matches || target.contains(document.activeElement)) continue;
        if (step && prepare(target, delay, step)) {
          requestAnimationFrame(() => requestAnimationFrame(() => target.classList.add('mbd-rise-visible')));
        } else if (target.animate) {
          const animation = target.animate(
            [
              { opacity: 0, transform: 'translateY(14px)' },
              { opacity: 1, transform: 'translateY(0)' },
            ],
            { duration: 610, delay, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'backwards' },
          );
          running.set(target, animation);
          animation.onfinish = animation.oncancel = () => running.delete(target);
        }
      }
      if (!pending.size) observer.disconnect();
    },
    { threshold: 0 },
  );
  const groups = [
    ['.mbd-f-title', 0, 17],
    ['.mbd-f-subtitle', 130, 6],
    ['.mbd-f-newsletter', 100],
    ['.mbd-f-wordmark', 0],
    ['.mbd-f-contact-label', 50, 15],
    ['.mbd-f-contact-link', 95],
    ['.mbd-f-socials > a', 125],
    ['.mbd-f-col-title', 0, 17],
    ['.mbd-f-nav > *', 75],
    ['.mbd-f-bottom > *', 0],
  ];
  for (const [selector, base, step] of groups) {
    footer.querySelectorAll(selector).forEach((el) => {
      const row = Array.from(el.parentElement.children).indexOf(el);
      const delay = base + (step ? 0 : Math.min(row, 4) * 36);
      pending.set(el, { delay, step });
      observer.observe(el);
    });
  }
  // Focused controls must always be visible, even during the stagger.
  footer.addEventListener('focusin', (event) => {
    for (const target of pending.keys()) {
      if (target.contains(event.target)) {
        pending.delete(target);
        observer.unobserve(target);
      }
    }
    for (const [target, animation] of running) {
      if (target.contains(event.target)) animation.cancel();
    }
  });
  motion?.addEventListener?.('change', (event) => {
    if (!event.matches) return;
    observer.disconnect();
    pending.clear();
    for (const animation of running.values()) animation.cancel();
  });
})();
