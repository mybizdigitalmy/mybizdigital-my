(() => {
  document.querySelectorAll('[data-product-card]').forEach((card) => {
    const media = card.querySelector('[data-product-media]');
    const slides = [...card.querySelectorAll('[data-product-slide]')];
    const dots = [...card.querySelectorAll('[data-gallery-dot]')];
    const prev = card.querySelector('[data-gallery-prev]');
    const next = card.querySelector('[data-gallery-next]');
    const viewName = card.querySelector('[data-view-name]');
    if (!media || !slides.length) return;

    let index = 0;

    const show = (nextIndex) => {
      index = (nextIndex + slides.length) % slides.length;
      slides.forEach((slide, i) => slide.classList.toggle('is-active', i === index));
      dots.forEach((dot, i) => {
        dot.classList.toggle('is-active', i === index);
        dot.setAttribute('aria-current', i === index ? 'true' : 'false');
      });
      card.dataset.currentView = String(index);
      if (viewName) viewName.textContent = slides[index].dataset.view || '';
    };

    prev?.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      show(index - 1);
    });
    next?.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      show(index + 1);
    });
    dots.forEach((dot, i) =>
      dot.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        show(i);
      }),
    );

    (function bindGallerySwipe(media, advance) {
      let contact = null;
      media.addEventListener(
        'touchstart',
        (event) => {
          contact = null;
          if (event.touches.length !== 1 || event.target.closest('button')) return;
          const { identifier, clientX, clientY } = event.touches[0];
          contact = { identifier, clientX, clientY, axis: null };
        },
        { passive: true },
      );
      media.addEventListener(
        'touchmove',
        (event) => {
          if (!contact) return;
          const point = event.touches[0];
          if (event.touches.length !== 1 || point.identifier !== contact.identifier) {
            contact = null;
            return;
          }
          const x = Math.abs(point.clientX - contact.clientX);
          const y = Math.abs(point.clientY - contact.clientY);
          if (!contact.axis && Math.max(x, y) >= 8) contact.axis = x > y * 1.2 ? 'x' : 'y';
          if (contact.axis === 'x' && event.cancelable) event.preventDefault();
        },
        { passive: false },
      );
      media.addEventListener(
        'touchcancel',
        () => {
          contact = null;
        },
        { passive: true },
      );
      media.addEventListener(
        'touchend',
        (event) => {
          const start = contact;
          contact = null;
          const end = event.changedTouches[0];
          if (
            !start ||
            start.axis === 'y' ||
            !end ||
            end.identifier !== start.identifier ||
            event.touches.length
          )
            return;
          const dx = end.clientX - start.clientX;
          const dy = end.clientY - start.clientY;
          if (Math.abs(dx) < 34 || Math.abs(dx) <= Math.abs(dy) * 1.2) return;
          if (event.cancelable) event.preventDefault();
          advance(dx < 0 ? 1 : -1);
        },
        { passive: false },
      );
    })(media, (delta) => show(index + delta));

    show(0);
  });
})();
