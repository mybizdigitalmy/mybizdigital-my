(() => {
  'use strict';
  const WHATSAPP_NUMBER = '601128194900';
  const url = (message) => `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(message)}`;
  const escapeText = (text) =>
    String(text ?? '').replace(
      /[&<>"']/g,
      (character) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character],
    );
  const icon =
    '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20.5 11.5a8.5 8.5 0 0 1-12.4 7.6L3.5 20.5l1.4-4.5a8.5 8.5 0 1 1 15.6-4.5Z"/><path d="M8.6 8.1c.4-.4.7-.2 1 .4l.7 1.3c.2.4.1.6-.2.9l-.5.5c.7 1.5 1.8 2.6 3.3 3.2l.6-.6c.3-.3.5-.4.9-.2l1.3.7c.7.4.8.7.4 1.1-.8 1-1.8 1.2-3.1.7-2.6-.9-4.8-3.2-5.6-5.7-.4-1.1-.2-1.9 1.2-2.3Z"/></svg>';
  const openWhatsApp = (message) => {
    const target = url(message);
    // User-triggered only. Customers review and manually send their message.
    return window.open(target, '_blank', 'noopener,noreferrer');
  };
  const purchaseDraft = (product) =>
    `Hello MyBizDigital, I would like to purchase the ${product.name}.\nProduct price: ${product.price}${product.id === 'food' ? ' per 10-stand bundle' : ' per stand'}.\nPlease confirm availability, delivery charges and payment details.`;

  // Direct legacy commerce/account hash paths must never recreate the old workflow.
  if (/^#(?:cart|checkout|login|signup)$/i.test(location.hash)) {
    history.replaceState(
      null,
      '',
      location.pathname + location.search + (document.getElementById('products') ? '#products' : ''),
    );
  }

  // Minimal floating link. Hidden when the footer enters view or mobile menu opens.
  const float = document.createElement('a');
  float.className = 'mbd-whatsapp-float';
  float.href = url('Hello MyBizDigital, I would like to enquire about your products and services.');
  float.target = '_blank';
  float.rel = 'noopener noreferrer';
  float.setAttribute('aria-label', 'Chat with MyBizDigital on WhatsApp');
  float.innerHTML = icon + '<span>WhatsApp</span>';
  document.body.append(float);
  const footer = document.getElementById('mbd-site-footer');
  let footerVisible = false;
  const productSection = document.getElementById('products');
  const heroActions = document.querySelector('.hero-cta');
  const inView = (element) => {
    if (!element) return false;
    const rect = element.getBoundingClientRect();
    return rect.top < window.innerHeight && rect.bottom > 0;
  };
  const syncFloat = () => {
    float.hidden =
      footerVisible ||
      inView(productSection) ||
      (window.innerWidth <= 767 && inView(heroActions)) ||
      !!document.querySelector('.site-header.menu-open') ||
      !!document.querySelector('.mbd-product-root:not([hidden])');
  };
  window.addEventListener('scroll', syncFloat, { passive: true });
  window.addEventListener('resize', syncFloat, { passive: true });
  syncFloat();
  if (footer && 'IntersectionObserver' in window) {
    new IntersectionObserver((entries) => {
      footerVisible = !!entries[0]?.isIntersecting;
      syncFloat();
    }).observe(footer);
  }
  document.querySelector('.mobile-toggle')?.addEventListener('click', () => requestAnimationFrame(syncFloat));
  const header = document.querySelector('.site-header');
  if (header && 'MutationObserver' in window)
    new MutationObserver(syncFloat).observe(header, { attributes: true, attributeFilter: ['class'] });

  // Three identical sets keep manual movement possible in either direction without a visible seam.
  const reviewWindow = document.querySelector('.mbd-marquee-window');
  const reviewTrack = reviewWindow?.querySelector('.mbd-marquee-track');
  if (reviewWindow && reviewTrack) {
    const firstSet = reviewTrack.querySelector('.mbd-marquee-set');
    if (firstSet && reviewTrack.querySelectorAll('.mbd-marquee-set').length === 2) {
      const clone = firstSet.cloneNode(true);
      clone.setAttribute('aria-hidden', 'true');
      clone.inert = true;
      reviewTrack.append(clone);
      reviewWindow.classList.add('mbd-review-scroll');
      let setWidth = 0,
        lastFrame = 0,
        pausedUntil = 0,
        dragging = false,
        lastPointerX = 0;
      const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
      const hold = (duration = 2400) => {
        pausedUntil = performance.now() + duration;
      };
      const measure = () => {
        const previous = setWidth;
        setWidth = firstSet.getBoundingClientRect().width;
        if (setWidth)
          reviewWindow.scrollLeft = setWidth + (previous ? reviewWindow.scrollLeft - previous : 0);
      };
      const wrap = () => {
        if (!setWidth) return;
        if (reviewWindow.scrollLeft < setWidth * 0.35) reviewWindow.scrollLeft += setWidth;
        else if (reviewWindow.scrollLeft > setWidth * 1.65) reviewWindow.scrollLeft -= setWidth;
      };
      const frame = (now) => {
        const delta = lastFrame ? Math.min(now - lastFrame, 80) : 0;
        lastFrame = now;
        wrap();
        if (!reducedMotion.matches && !dragging && now >= pausedUntil && !document.hidden && setWidth) {
          reviewWindow.scrollLeft += (setWidth * delta) / 138000;
          wrap();
        }
        requestAnimationFrame(frame);
      };
      // Keyboard controls are available on the already-tab-focusable review region.
      reviewWindow.addEventListener('keydown', (event) => {
        if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
        event.preventDefault();
        hold();
        reviewWindow.scrollLeft += event.key === 'ArrowLeft' ? -160 : 160;
        wrap();
      });
      reviewWindow.addEventListener('wheel', () => hold(), { passive: true });
      reviewWindow.addEventListener('touchstart', () => hold(3500), { passive: true });
      reviewWindow.addEventListener('touchend', () => hold(), { passive: true });
      reviewWindow.addEventListener('pointerdown', (event) => {
        if (event.pointerType === 'touch') return; // Let the browser handle native touch panning.
        dragging = true;
        lastPointerX = event.clientX;
        hold();
        if (reviewWindow.setPointerCapture) reviewWindow.setPointerCapture(event.pointerId);
      });
      reviewWindow.addEventListener('pointermove', (event) => {
        if (!dragging) return;
        reviewWindow.scrollLeft -= event.clientX - lastPointerX;
        lastPointerX = event.clientX;
        wrap();
      });
      const stop = () => {
        if (dragging) {
          dragging = false;
          hold();
        }
      };
      reviewWindow.addEventListener('pointerup', stop);
      reviewWindow.addEventListener('pointercancel', stop);
      reviewWindow.addEventListener('lostpointercapture', stop);
      window.addEventListener('resize', measure, { passive: true });
      requestAnimationFrame(() => {
        measure();
        requestAnimationFrame(frame);
      });
    }
  }

  const cards = [...document.querySelectorAll('#products .product-card')];
  if (!cards.length) return;
  const ids = ['google', 'facebook', 'instagram', 'tiktok', 'food'];
  if (cards.length !== ids.length) throw Error('unexpected catalogue size');
  const products = cards.map((card, i) => {
    const name = card.querySelector('.product-name')?.textContent.trim();
    const price = card.querySelector('.product-price')?.textContent.trim();
    const description = card.querySelector('.product-benefit')?.textContent.trim();
    const images = [...card.querySelectorAll('[data-product-slide]')]
      .map((node) => {
        const img = node.querySelector('img');
        return { view: node.dataset.view, src: img?.getAttribute('src'), alt: img?.alt };
      })
      .filter((x) => x.src);
    if (!name || !price || !images.length) throw Error('incomplete product data: ' + ids[i]);
    const regular = card.querySelector('.mbd-regular-price').textContent;
    const badge = card.querySelector('.mbd-off').outerHTML;
    return { id: ids[i], name, price, description, images, regular, badge };
  });
  const byId = Object.fromEntries(products.map((product) => [product.id, product]));

  cards.forEach((card, index) => {
    const product = products[index];
    const row = card.querySelector('.product-buy-row');
    const viewButton = row?.querySelector('.product-view-link');
    if (!row || !viewButton) throw Error('product card template changed');
    viewButton.remove();
    const controls = document.createElement('div');
    controls.className = 'mbd-card-actions';
    controls.innerHTML = /* HTML */ `<button
        type="button"
        class="mbd-card-cta mbd-card-cta--outline"
        data-mbd-details="${product.id}"
        aria-label="View ${escapeText(product.name)} details"
      >
        View Details</button
      ><button
        type="button"
        class="mbd-card-cta"
        data-mbd-enquire="${product.id}"
        aria-label="Buy ${escapeText(product.name)} on WhatsApp"
      >
        ${icon}Buy
      </button>`;
    row.append(controls);
  });

  const overlay = document.createElement('div');
  overlay.className = 'mbd-commerce-root mbd-product-root';
  overlay.dataset.mode = 'product';
  overlay.hidden = true;
  overlay.innerHTML = /* HTML */ `<div class="mbd-commerce-backdrop" data-product-close="true"></div>
    <div
      class="mbd-commerce-dialog"
      role="dialog"
      aria-modal="true"
      aria-labelledby="mbd-dialog-title"
      tabindex="-1"
    >
      <div class="mbd-dialog-head">
        <div>
          <p class="mbd-modal-kicker">MYBIZDIGITAL.MY</p>
          <h2 id="mbd-dialog-title">Product details</h2>
        </div>
        <button
          type="button"
          class="mbd-icon-button"
          data-product-close="true"
          aria-label="Close product details"
        >
          ×
        </button>
      </div>
      <div class="mbd-dialog-scroll" id="mbd-dialog-content"></div>
    </div>`;
  document.body.append(overlay);
  const modal = overlay.querySelector('.mbd-commerce-dialog');
  const content = overlay.querySelector('#mbd-dialog-content');
  let active = null,
    previousFocus = null,
    quantity = 1,
    imageIndex = 0;
  function currentImages() {
    const images = active?.images.filter((image) => /^(Front|Left|Back|Right)$/i.test(image.view));
    return images?.length ? images : active?.images || [];
  }
  function setImage(index) {
    const images = currentImages();
    if (!images.length) return;
    imageIndex = Math.max(0, Math.min(index, images.length - 1));
    const image = images[imageIndex];
    const display = content.querySelector('#mbd-detail-image');
    if (display) {
      display.src = image.src;
      display.alt = image.alt || active.name;
    }
    content
      .querySelectorAll('[data-product-image]')
      .forEach((button) =>
        button.setAttribute('aria-pressed', String(Number(button.dataset.productImage) === imageIndex)),
      );
  }
  function renderFoodFields() {
    const holder = content.querySelector('#mbd-food-fields');
    if (!holder) return;
    const selected = content.querySelector('input[name="mbd-food-mode"]:checked')?.value || 'view';
    holder.innerHTML =
      selected === 'view'
        ? '<label class="mbd-field">Optional shared menu URL <input id="mbd-url" type="url" placeholder="https://restaurant.com/menu" maxlength="500"></label>'
        : '<p class="mbd-field-tip">Option B uses ten table-specific ordering URLs supplied by your existing ordering platform. You can share them in WhatsApp.</p><div class="mbd-table-grid">' +
          Array.from(
            { length: 10 },
            (_, i) =>
              `<label class="mbd-field">Table ${String(i + 1).padStart(2, '0')} link (optional)<input id="mbd-table-${i}" type="url" placeholder="https://restaurant.com/order/..."></label>`,
          ).join('') +
          '</div>';
  }
  function openDetails(id) {
    const product = byId[id];
    if (!product) return;
    active = product;
    quantity = 1;
    imageIndex = 0;
    previousFocus = document.activeElement;
    const gallery = currentImages();
    const food = id === 'food';
    const productArt = /* HTML */ `<div class="mbd-product-art">
      <div class="mbd-product-image">
        <img
          id="mbd-detail-image"
          src="${escapeText(gallery[0].src)}"
          alt="${escapeText(gallery[0].alt || product.name)}"
        />
      </div>
      <div class="mbd-gallery-tabs" aria-label="Product image views">
        ${gallery
          .map(
            (img, i) =>
              `<button type="button" data-product-image="${i}" aria-pressed="${i === 0}">${escapeText(img.view)}</button>`,
          )
          .join('')}
      </div>
    </div>`;
    const foodMode = /* HTML */ `<div class="mbd-food-modes" role="group" aria-label="Food Menu setup option">
        <label
          ><input type="radio" name="mbd-food-mode" value="view" checked /> Option A — View Menu Only</label
        ><label
          ><input type="radio" name="mbd-food-mode" value="order" /> Option B — Tap to Order by Table</label
        >
      </div>
      <div id="mbd-food-fields"></div>`;
    const controls = food
      ? '<span class="mbd-bundle-lock">1 bundle · 10 stands</span>'
      : '<div class="mbd-qty-control"><button type="button" data-product-qty="minus" aria-label="Decrease quantity">−</button><output id="mbd-quantity">1</output><button type="button" data-product-qty="plus" aria-label="Increase quantity">+</button></div>';
    content.innerHTML = /* HTML */ `<div class="mbd-product-layout">
      ${productArt}
      <div class="mbd-product-config">
        <h2 class="mbd-config-title">${escapeText(product.name)}</h2>
        <p class="mbd-config-description">${escapeText(product.description)}</p>
        <div class="mbd-price-row">
          <strong>${escapeText(product.price)}</strong
          ><del class="mbd-regular-price">${escapeText(product.regular)}</del>${product.badge}<span
            >${food ? 'per 10-stand bundle' : 'per NFC stand'}</span
          >
        </div>
        <div class="mbd-config-box">
          <h3>Purchase details</h3>
          <p class="mbd-help-copy">
            Buy opens a WhatsApp draft. Confirm your order and payment with our team.
          </p>
          <label class="mbd-field"
            >Business / profile name (optional)
            <input
              id="mbd-business"
              type="text"
              maxlength="100"
              autocomplete="off"
              placeholder="Your business name" /></label
          >${food
            ? foodMode
            : '<label class="mbd-field">Profile / destination link (optional) <input id="mbd-url" type="url" maxlength="500" placeholder="https://example.com"></label>'}
        </div>
        <div class="mbd-config-quantity">
          <div>
            <strong style="font-size:13px">${food ? 'Bundle quantity' : 'Quantity'}</strong>
            <div class="mbd-unit-note">${food ? 'One bundle = 10 NFC stands' : 'Per NFC stand'}</div>
          </div>
          ${controls}
        </div>
        <div class="mbd-config-actions">
          <button type="button" class="mbd-cta mbd-cta--secondary" data-product-close="true">Back</button
          ><button type="button" class="mbd-cta" data-product-whatsapp="true" aria-label="Buy on WhatsApp">
            ${icon}Buy
          </button>
        </div>
        <div
          id="mbd-transfer-status"
          class="mbd-transfer-status"
          role="status"
          aria-live="polite"
          hidden
        ></div>
        <p class="mbd-disclaimer">
          WhatsApp opens a draft message. You choose whether to send it; this website does not collect your
          details.
        </p>
      </div>
    </div>`;
    if (food) renderFoodFields();
    overlay.hidden = false;
    syncFloat();
    document.body.classList.add('mbd-commerce-locked');
    modal.focus({ preventScroll: true });
  }
  function closeDetails() {
    overlay.hidden = true;
    syncFloat();
    active = null;
    document.body.classList.remove('mbd-commerce-locked');
    if (previousFocus?.isConnected) previousFocus.focus({ preventScroll: true });
  }
  // Conservative encoded-URL limit; platform-specific WhatsApp limits are not guaranteed.
  const WHATSAPP_URL_SAFETY_LIMIT = 1800;
  function clearTransferNotice() {
    const status = content.querySelector('#mbd-transfer-status');
    if (status) {
      status.hidden = true;
      status.replaceChildren();
    }
  }
  function showTransferNotice(note, fullMessage = null) {
    const status = content.querySelector('#mbd-transfer-status');
    if (!status) return;
    status.replaceChildren();
    status.hidden = false;
    const paragraph = document.createElement('p');
    paragraph.textContent = note;
    status.append(paragraph);
    if (fullMessage === null) return;
    const draft = document.createElement('textarea');
    draft.readOnly = true;
    draft.rows = 6;
    draft.setAttribute('aria-label', 'Complete WhatsApp enquiry message');
    draft.value = fullMessage;
    status.append(draft);
    const copy = document.createElement('button');
    copy.type = 'button';
    copy.className = 'mbd-cta mbd-cta--secondary';
    copy.textContent = 'Copy complete message';
    const feedback = document.createElement('p');
    feedback.setAttribute('aria-live', 'polite');
    copy.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(draft.value);
        feedback.textContent = 'Complete message copied. Paste it into WhatsApp before sending.';
      } catch {
        draft.focus();
        draft.select();
        feedback.textContent =
          'Automatic copying is unavailable. Select and copy the complete message above manually.';
      }
    });
    status.append(copy);
    const handoff = document.createElement('a');
    handoff.href = `https://wa.me/${WHATSAPP_NUMBER}`;
    handoff.target = '_blank';
    handoff.rel = 'noopener noreferrer';
    handoff.textContent = 'Open WhatsApp to paste message';
    status.append(handoff, feedback);
  }
  function validLink(raw, allowHttp = false) {
    if (!/^https?:\/\/[^/]/i.test(raw) || /[\s\\\u0000-\u001f\u007f]/.test(raw)) return false;
    try {
      const parsed = new URL(raw);
      return (
        (parsed.protocol === 'https:' || (allowHttp && parsed.protocol === 'http:')) &&
        !!parsed.hostname &&
        (allowHttp || parsed.hostname.includes('.')) &&
        !parsed.username &&
        !parsed.password
      );
    } catch {
      return false;
    }
  }
  function optionBMessage(product) {
    const lines = [
      purchaseDraft(product),
      `${product.name} — Option B — Tap to Order by Table`,
      'Package: 1 bundle of 10 NFC stands.',
    ];
    const business = content.querySelector('#mbd-business')?.value.trim();
    if (business) lines.push(`Business: ${business}`);
    for (let table = 1; table <= 10; table++) {
      const raw = content.querySelector(`#mbd-table-${table - 1}`)?.value.trim() || '';
      if (!raw) continue; // Optional fields: do not invent links.
      if (!validLink(raw, true)) {
        showTransferNotice(
          `Table ${String(table).padStart(2, '0')} has an invalid URL. Enter a complete http:// or https:// URL, or leave that optional field empty.`,
        );
        return null;
      }
      lines.push(`Table ${String(table).padStart(2, '0')}: ${raw}`);
    }
    return lines.join('\n');
  }
  function messageFor(product, includeConfig = false) {
    const food = product.id === 'food';
    let message = purchaseDraft(product);
    if (food) message += '\nPackage: 1 bundle of 10 NFC stands.';
    else message += `\nQuantity of NFC stands: ${includeConfig ? quantity : 1}.`;
    if (includeConfig) {
      if (food) {
        const type = content.querySelector('input[name="mbd-food-mode"]:checked')?.value;
        if (type === 'order') return optionBMessage(product);
        message += '\nSetup: Option A — View Menu Only (one shared menu link).';
      }
      const business = content.querySelector('#mbd-business')?.value.trim();
      if (business) message += `\nBusiness name: ${business.slice(0, 100)}.`;
      const raw = content.querySelector('#mbd-url')?.value.trim();
      if (raw) {
        if (raw.length > 500 || !validLink(raw)) {
          showTransferNotice(
            'Enter a complete HTTPS link (up to 500 characters) without login details, or leave the optional field empty.',
          );
          return null;
        }
        message += `\nReference URL: ${raw}`;
      }
    }
    return message;
  }
  document.addEventListener('click', (event) => {
    const details = event.target.closest?.('[data-mbd-details]');
    if (details) {
      event.preventDefault();
      openDetails(details.dataset.mbdDetails);
      return;
    }
    const enquire = event.target.closest?.('[data-mbd-enquire]');
    if (enquire) {
      event.preventDefault();
      const product = byId[enquire.dataset.mbdEnquire];
      if (product) openWhatsApp(messageFor(product));
      return;
    }
    const view = event.target.closest?.('#products .product-view-link');
    if (view) {
      event.preventDefault();
      const card = view.closest('.product-card');
      const i = cards.indexOf(card);
      if (i >= 0) openDetails(products[i].id);
    }
  });
  overlay.addEventListener('click', (event) => {
    if (event.target.closest('[data-product-close]')) {
      closeDetails();
      return;
    }
    if (event.target.closest('[data-product-whatsapp]') && active) {
      clearTransferNotice();
      const message = messageFor(active, true);
      if (message === null) return; // Invalid optional URL was visibly explained.
      const tooLong = url(message).length > WHATSAPP_URL_SAFETY_LIMIT;
      if (
        tooLong ||
        (active.id === 'food' &&
          content.querySelector('input[name="mbd-food-mode"]:checked')?.value === 'order')
      ) {
        showTransferNotice(
          tooLong
            ? 'The complete enquiry may exceed a reliable WhatsApp link length. Copy the full draft below, open WhatsApp and paste it manually. No links have been removed.'
            : 'WhatsApp opens a draft. If any links are missing, copy and paste the complete draft below.',
          message,
        );
        if (tooLong) return; // Avoid silently truncated prefilled WhatsApp messages.
      }
      openWhatsApp(message);
      return;
    }
    const imageButton = event.target.closest('[data-product-image]');
    if (imageButton) {
      setImage(Number(imageButton.dataset.productImage));
      return;
    }
    const q = event.target.closest('[data-product-qty]');
    if (q && active?.id !== 'food') {
      quantity = Math.min(100, Math.max(1, quantity + (q.dataset.productQty === 'plus' ? 1 : -1)));
      const display = content.querySelector('#mbd-quantity');
      if (display) display.textContent = String(quantity);
    }
  });
  overlay.addEventListener('change', (event) => {
    clearTransferNotice();
    if (event.target.name === 'mbd-food-mode') renderFoodFields();
  });
  overlay.addEventListener('input', (event) => {
    if (event.target.matches?.('input')) clearTransferNotice();
  });
  overlay.querySelector('.mbd-commerce-backdrop')?.addEventListener('click', closeDetails);
  document.addEventListener('keydown', (event) => {
    if (overlay.hidden) return;
    if (event.key === 'Escape') {
      event.preventDefault();
      closeDetails();
      return;
    }
    if (event.key !== 'Tab') return;
    const all = [
      ...overlay.querySelectorAll(
        'a[href],button:not([disabled]),input:not([disabled]),textarea:not([disabled]),[tabindex="0"]',
      ),
    ].filter((el) => el.getClientRects().length);
    if (!all.length) return;
    if (event.shiftKey && (document.activeElement === modal || document.activeElement === all[0])) {
      event.preventDefault();
      all.at(-1).focus();
    } else if (!event.shiftKey && document.activeElement === all.at(-1)) {
      event.preventDefault();
      all[0].focus();
    }
  });
  if (/^#product-/.test(location.hash)) {
    const id = location.hash.replace('#product-', '');
    if (byId[id]) openDetails(id);
  }
  window.addEventListener('hashchange', () => {
    if (/^#product-/.test(location.hash)) {
      const id = location.hash.replace('#product-', '');
      if (byId[id]) openDetails(id);
    }
    if (/^#(?:cart|checkout|login|signup)$/i.test(location.hash))
      history.replaceState(null, '', location.pathname + location.search + '#products');
  });
})();

// Keep nested menu states in sync when Escape, navigation or the main toggle closes the drawer.
(() => {
  const nav = document.querySelector('.site-header');
  if (!nav) return;
  const toggle = nav.querySelector('.mobile-toggle');
  const services = nav.querySelector('.mobile-services');
  const mobile = nav.querySelector('.mobile-services-btn');
  const desktop = nav.querySelector('.services-trigger');
  function sync() {
    const open = nav.classList.contains('menu-open');
    toggle?.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    if (!open) {
      services?.classList.remove('is-open');
      mobile?.setAttribute('aria-expanded', 'false');
    }
    if (!nav.querySelector('.services-wrap.is-open')) desktop?.setAttribute('aria-expanded', 'false');
  }
  nav.addEventListener('click', sync);
  document.addEventListener(
    'keydown',
    (e) => {
      if (e.key !== 'Escape') return;
      const drawer = nav.classList.contains('menu-open');
      const menu = nav.querySelector('.services-wrap.is-open');
      if (!drawer && !menu) return;
      nav.classList.remove('menu-open');
      toggle?.setAttribute('aria-expanded', 'false');
      menu?.classList.remove('is-open');
      sync();
      if (drawer) toggle?.focus({ preventScroll: true });
      else desktop?.focus({ preventScroll: true });
    },
    true,
  );
})();
