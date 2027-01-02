(() => {
  const header = document.querySelector('.site-header');
  if (!header) return;
  const toggle = header.querySelector('.mobile-toggle');
  const mobileServices = header.querySelector('.mobile-services');
  const mobileServicesBtn = header.querySelector('.mobile-services-btn');
  const desktopServices = header.querySelector('.services-wrap');
  const desktopServicesBtn = header.querySelector('.services-trigger');

  const syncScroll = () => header.classList.toggle('is-scrolled', window.scrollY > 8);
  syncScroll();
  window.addEventListener('scroll', syncScroll, { passive: true });

  toggle?.addEventListener('click', () => {
    const open = header.classList.toggle('menu-open');
    toggle.setAttribute('aria-expanded', String(open));
    if (!open) mobileServices?.classList.remove('is-open');
  });

  mobileServicesBtn?.addEventListener('click', () => {
    const open = mobileServices.classList.toggle('is-open');
    mobileServicesBtn.setAttribute('aria-expanded', String(open));
  });

  desktopServicesBtn?.addEventListener('click', (e) => {
    e.stopPropagation();
    const open = desktopServices.classList.toggle('is-open');
    desktopServicesBtn.setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('click', (e) => {
    if (desktopServices && !desktopServices.contains(e.target)) {
      desktopServices.classList.remove('is-open');
      desktopServicesBtn?.setAttribute('aria-expanded', 'false');
    }
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      header.classList.remove('menu-open');
      desktopServices?.classList.remove('is-open');
      toggle?.setAttribute('aria-expanded', 'false');
    }
  });
  header.querySelectorAll('.mobile-drawer a').forEach((a) =>
    a.addEventListener('click', () => {
      header.classList.remove('menu-open');
      toggle?.setAttribute('aria-expanded', 'false');
    }),
  );
})();

(() => {
  const buildNavRoll = (host, textValue) => {
    if (!host || host.dataset.navRollReady === 'true') return;
    const text = (textValue ?? host.textContent).trim();
    host.textContent = '';
    const chars = [...text];
    const nonSpaceCount = chars.filter((ch) => ch !== ' ').length;
    let visualIndex = 0;

    chars.forEach((char) => {
      if (char === ' ') {
        const space = document.createElement('span');
        space.className = 'roll-space';
        space.setAttribute('aria-hidden', 'true');
        host.appendChild(space);
        return;
      }

      const col = document.createElement('span');
      col.className = 'roll-char';
      col.setAttribute('aria-hidden', 'true');

      const inner = document.createElement('span');
      inner.className = 'roll-char-inner';
      inner.style.setProperty('--i', String(visualIndex));
      inner.style.setProperty('--ri', String(Math.max(0, nonSpaceCount - 1 - visualIndex)));

      const top = document.createElement('span');
      top.className = 'roll-char-face';
      top.textContent = char;

      const bottom = document.createElement('span');
      bottom.className = 'roll-char-face';
      bottom.textContent = char;

      inner.append(top, bottom);
      col.appendChild(inner);
      host.appendChild(col);
      visualIndex++;
    });

    host.dataset.navRollReady = 'true';
    host.setAttribute('aria-label', text);
  };

  document.querySelectorAll('.nav-link .roll, .nav-action .roll').forEach((roll) => {
    const original = roll.querySelector('.roll-stack > span')?.textContent || roll.textContent;
    buildNavRoll(roll, original);
  });

  const login = document.querySelector('.nav-login');
  if (login && !login.querySelector('.roll')) {
    const label = login.textContent.trim();
    login.textContent = '';
    const roll = document.createElement('span');
    roll.className = 'roll';
    login.appendChild(roll);
    buildNavRoll(roll, label);
  }

  const splitElement = (el, baseDelay = 0, charStep = 18) => {
    if (!el || el.dataset.splitReady === 'true') return;
    const text = el.textContent.trim();
    el.textContent = '';
    let idx = 0;
    text.split(' ').forEach((word, wi, words) => {
      const wordSpan = document.createElement('span');
      wordSpan.className = 'reveal-word';
      [...word].forEach((char) => {
        const wrap = document.createElement('span');
        wrap.className = 'reveal-char-wrap';
        const inner = document.createElement('span');
        inner.className = 'reveal-char';
        inner.style.transitionDelay = `${baseDelay + idx * charStep}ms`;
        inner.textContent = char;
        wrap.appendChild(inner);
        wordSpan.appendChild(wrap);
        idx++;
      });
      el.appendChild(wordSpan);
      if (wi < words.length - 1) {
        const space = document.createElement('span');
        space.className = 'reveal-space';
        space.textContent = '\u00A0';
        el.appendChild(space);
      }
    });
    el.dataset.splitReady = 'true';
  };

  const title = document.querySelector('.hero-title');
  const subtitle = document.querySelector('.hero-subtitle');
  const activeProductText = document.querySelector('[data-active-product]');
  const activeDot = document.querySelector('.active-dot');
  const heroSupport = document.querySelector('.hero-support');
  const heroCtaButtons = [...document.querySelectorAll('.hero-cta .btn')];

  splitElement(title, 220, 20);
  splitElement(subtitle, 620, 15);

  // Preserve the dynamic product name so carousel initialization does not wipe
  // the opening character wrappers for the initially selected Google Review card.
  if (activeProductText) {
    activeProductText.dataset.productName = activeProductText.textContent.trim();
    splitElement(activeProductText, 980, 12);
  }

  splitElement(heroSupport, 1080, 6);

  if (activeDot) activeDot.style.transitionDelay = '980ms, 980ms, 0ms';
  heroCtaButtons.forEach((button, index) => {
    button.style.transitionDelay = `${1160 + index * 60}ms, 0ms, 0ms, 0ms`;
  });

  const trustTexts = [...document.querySelectorAll('.trust-benefit > span:last-child')];
  const trustChecks = [...document.querySelectorAll('.trust-check')];
  trustTexts.forEach((el, index) => {
    const delay = 1280 + index * 65;
    splitElement(el, delay, 9);
    if (trustChecks[index]) trustChecks[index].style.transitionDelay = `${delay}ms`;
  });

  requestAnimationFrame(() =>
    requestAnimationFrame(() => {
      title?.classList.add('is-revealed');
      subtitle?.classList.add('is-revealed');
      activeProductText?.classList.add('is-revealed');
      activeDot?.classList.add('is-revealed');
      heroSupport?.classList.add('is-revealed');
      heroCtaButtons.forEach((el) => el.classList.add('is-revealed'));
      trustTexts.forEach((el) => el.classList.add('is-revealed'));
      trustChecks.forEach((el) => el.classList.add('is-revealed'));
    }),
  );
})();

(() => {
  const viewport = document.querySelector('[data-carousel-viewport]');
  const track = document.querySelector('[data-carousel-track]');
  const shell = document.querySelector('.carousel-shell');
  const shadowLayer = document.querySelector('[data-carousel-shadow-layer]');
  const indicator = document.querySelector('[data-active-product]');
  const activeDot = document.querySelector('.active-dot');
  if (!viewport || !track || !shell || !shadowLayer || !indicator) return;

  const PRODUCT_DOT_COLORS = {
    'Google Review NFC Stand': '#4285F4',
    'Facebook NFC Stand': '#0866FF',
    'Instagram NFC Stand': '#E1306C',
    'TikTok NFC Stand': '#25F4EE',
    'Food Menu NFC Stand': '#D9A21B',
  };

  const PRODUCTS = [
    { name: 'Food Menu NFC Stand', image: 'assets/product-card-food-menu.png' },
    { name: 'Instagram NFC Stand', image: 'assets/product-card-instagram.png' },
    { name: 'Google Review NFC Stand', image: 'assets/product-card-google-review.png' },
    { name: 'TikTok NFC Stand', image: 'assets/product-card-tiktok.png' },
    { name: 'Facebook NFC Stand', image: 'assets/product-card-facebook.png' },
  ];
  const SET = PRODUCTS.length;
  const START_INDEX = SET + 2; // Google Review in the middle set.

  let cards = [];
  let activePhysicalIndex = START_INDEX;
  let settleTimer = 0;
  let isRemapping = false;
  let isProgrammatic = false;
  let isDragging = false;
  let didDrag = false;
  let dragStartX = 0;
  let dragStartScroll = 0;
  let suppressClickUntil = 0;
  let animationFrame = 0;
  let touchStartX = 0;
  let touchMoved = false;

  const makeCard = (product, physicalIndex) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'carousel-card';
    button.dataset.physicalIndex = String(physicalIndex);
    button.dataset.logicalIndex = String(physicalIndex % SET);
    button.dataset.name = product.name;
    button.setAttribute('aria-label', `Select ${product.name}`);

    const img = document.createElement('img');
    img.src = product.image;
    img.alt = product.name;
    img.draggable = false;
    img.loading = physicalIndex >= SET && physicalIndex < SET * 2 ? 'eager' : 'lazy';
    button.appendChild(img);
    return button;
  };

  for (let group = 0; group < 3; group++) {
    PRODUCTS.forEach((product, logicalIndex) => {
      track.appendChild(makeCard(product, group * SET + logicalIndex));
    });
  }
  cards = [...track.querySelectorAll('.carousel-card')];

  const shadows = cards.map((card, index) => {
    const shadow = document.createElement('span');
    shadow.className = 'carousel-follow-shadow';
    shadow.dataset.shadowIndex = String(index);
    shadowLayer.appendChild(shadow);
    return shadow;
  });

  const syncShadows = () => {
    if (window.innerWidth < 1024) {
      shadowLayer.style.display = 'none';
      return;
    }
    shadowLayer.style.display = '';

    // Use layer percentages so the shared opening scale is applied only once.
    const bounds = shadowLayer.getBoundingClientRect();
    if (!bounds.width || !bounds.height) return;
    const viewportRect = viewport.getBoundingClientRect();

    cards.forEach((card, index) => {
      const shadow = shadows[index];
      const rect = card.getBoundingClientRect();
      const centerX = ((rect.left + rect.width / 2 - bounds.left) / bounds.width) * 100;

      // Measure the scaled card so its shadow follows the lower edge.

      const shadowTop = ((rect.bottom - bounds.top) / bounds.height) * 100;

      // Clip shadows from the hidden copies of the carousel.

      const visible = rect.right > viewportRect.left && rect.left < viewportRect.right;

      shadow.style.display = visible ? '' : 'none';
      if (!visible) return;

      shadow.style.left = `${centerX}%`;
      shadow.style.top = `calc(${shadowTop}% - 8px)`;
      shadow.classList.toggle('is-active', card.classList.contains('is-active'));
    });
  };

  let shadowFollowRaf = 0;
  const followShadowsThroughTransition = (duration = 420) => {
    cancelAnimationFrame(shadowFollowRaf);
    const started = performance.now();

    const frame = (now) => {
      syncShadows();
      if (now - started < duration) {
        shadowFollowRaf = requestAnimationFrame(frame);
      }
    };

    shadowFollowRaf = requestAnimationFrame(frame);
  };

  const isFinePointer = window.matchMedia('(hover:hover) and (pointer:fine)').matches;

  // The scroll origin excludes the track offset, but offsetLeft includes it.

  const cardContentLeft = (card) => card.offsetLeft - track.offsetLeft;

  const centerScrollLeft = (index) => {
    const card = cards[index];
    if (!card) return viewport.scrollLeft;
    return cardContentLeft(card) - (viewport.clientWidth - card.offsetWidth) / 2;
  };

  const nearestIndex = () => {
    const center = viewport.scrollLeft + viewport.clientWidth / 2;
    let best = 0;
    let dist = Infinity;
    cards.forEach((card, index) => {
      const cardCenter = cardContentLeft(card) + card.offsetWidth / 2;
      const next = Math.abs(cardCenter - center);
      if (next < dist) {
        dist = next;
        best = index;
      }
    });
    return best;
  };

  const updateActiveIndicator = (physicalIndex) => {
    const nextName = cards[physicalIndex]?.dataset.name || '';
    if (!nextName) return;

    if (indicator.dataset.productName !== nextName) {
      indicator.textContent = nextName;
      indicator.dataset.productName = nextName;
    }
    if (activeDot) {
      activeDot.style.backgroundColor = PRODUCT_DOT_COLORS[nextName] || '#4285F4';
    }
  };

  const setActive = (physicalIndex) => {
    activePhysicalIndex = physicalIndex;
    cards.forEach((card, index) => {
      const active = index === physicalIndex;
      card.classList.toggle('is-active', active);
      card.setAttribute('aria-current', active ? 'true' : 'false');
    });
    updateActiveIndicator(physicalIndex);
    syncShadows();
    followShadowsThroughTransition();
  };

  const withSnapDisabled = (fn) => {
    const previous = viewport.style.scrollSnapType;
    viewport.style.scrollSnapType = 'none';
    fn();
    viewport.style.scrollSnapType = previous || '';
  };

  const silentRemap = (fromIndex) => {
    let target = fromIndex;
    if (fromIndex < SET) target = fromIndex + SET;
    if (fromIndex >= SET * 2) target = fromIndex - SET;

    if (target === fromIndex) {
      setActive(fromIndex);
      return false;
    }

    isRemapping = true;
    shell.classList.add('is-remapping');
    viewport.style.scrollSnapType = 'none';
    viewport.style.scrollBehavior = 'auto';
    viewport.scrollLeft = centerScrollLeft(target);
    setActive(target);

    requestAnimationFrame(() =>
      requestAnimationFrame(() => {
        viewport.style.scrollSnapType = isFinePointer ? 'none' : '';
        viewport.style.scrollBehavior = '';
        shell.classList.remove('is-remapping');
        isRemapping = false;
      }),
    );
    return true;
  };

  const settle = () => {
    if (isDragging || isProgrammatic || isRemapping) return;
    const index = nearestIndex();
    if (!silentRemap(index)) setActive(index);
  };

  const scheduleSettle = () => {
    if (isDragging || isProgrammatic || isRemapping) return;
    clearTimeout(settleTimer);
    settleTimer = window.setTimeout(settle, 80);
  };

  const ease = (t) => 1 - Math.pow(1 - t, 4);

  const animateTo = (targetIndex, duration = 280, options = {}) => {
    if (!cards[targetIndex]) return;
    const { remapAfter = true, activateDuringMove = false } = options;

    cancelAnimationFrame(animationFrame);
    clearTimeout(settleTimer);
    isProgrammatic = true;
    viewport.style.scrollSnapType = 'none';
    viewport.style.scrollBehavior = 'auto';

    const start = viewport.scrollLeft;
    const end = centerScrollLeft(targetIndex);
    const delta = end - start;
    const started = performance.now();
    let targetActivated = false;

    const frame = (now) => {
      const t = Math.min(1, (now - started) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      viewport.scrollLeft = start + delta * eased;

      // Delay zoom until the selected card clears the viewport edge.

      if (activateDuringMove && !targetActivated && t >= 0.58) {
        setActive(targetIndex);
        targetActivated = true;
      }

      if (t < 1) {
        animationFrame = requestAnimationFrame(frame);
        return;
      }

      viewport.scrollLeft = end;
      if (!targetActivated) setActive(targetIndex);

      // Hold the scroll lock through the final paint to prevent a second snap.

      requestAnimationFrame(() =>
        requestAnimationFrame(() => {
          viewport.scrollLeft = end;

          if (remapAfter) {
            isProgrammatic = false;
            if (!silentRemap(targetIndex)) {
              viewport.style.scrollSnapType = isFinePointer ? 'none' : '';
              viewport.style.scrollBehavior = '';
            }
          } else {
            viewport.style.scrollBehavior = '';
            viewport.style.scrollSnapType = isFinePointer ? 'none' : '';
            isProgrammatic = false;
            clearTimeout(settleTimer);
          }
        }),
      );
    };

    animationFrame = requestAnimationFrame(frame);
  };

  viewport.addEventListener(
    'scroll',
    () => {
      syncShadows();
      followShadowsThroughTransition(180);
      scheduleSettle();
    },
    { passive: true },
  );
  if (!isFinePointer && 'onscrollend' in window)
    viewport.addEventListener('scrollend', settle, { passive: true });

  // Desktop/fine-pointer drag. Vertical page-wheel scrolling is untouched.
  viewport.addEventListener('pointerdown', (e) => {
    if (e.pointerType !== 'mouse' || e.button !== 0) return;
    isDragging = true;
    didDrag = false;
    dragStartX = e.clientX;
    dragStartScroll = viewport.scrollLeft;
    viewport.classList.add('is-dragging');
    viewport.style.scrollSnapType = 'none';
    // Early pointer capture redirects card clicks to the viewport.
  });

  viewport.addEventListener('pointermove', (e) => {
    if (!isDragging || e.pointerType !== 'mouse') return;
    const dx = e.clientX - dragStartX;
    if (Math.abs(dx) > 5 && !didDrag) {
      didDrag = true;

      try {
        viewport.setPointerCapture(e.pointerId);
      } catch (_) {}
    }
    viewport.scrollLeft = dragStartScroll - dx;
    if (didDrag) e.preventDefault();
  });

  const endMouseDrag = (e) => {
    if (!isDragging || e.pointerType !== 'mouse') return;
    isDragging = false;
    viewport.classList.remove('is-dragging');
    try {
      if (viewport.hasPointerCapture?.(e.pointerId)) viewport.releasePointerCapture(e.pointerId);
    } catch (_) {}

    if (didDrag) {
      suppressClickUntil = performance.now() + 350;
      const target = nearestIndex();
      setActive(target);
      animateTo(target, 210);
    } else {
      viewport.style.scrollSnapType = isFinePointer ? 'none' : '';
    }
  };

  viewport.addEventListener('pointerup', endMouseDrag);
  viewport.addEventListener('pointercancel', endMouseDrag);

  // Touch movement guard prevents a swipe release from being mistaken for a click.
  viewport.addEventListener(
    'touchstart',
    (e) => {
      touchStartX = e.touches[0]?.clientX || 0;
      touchMoved = false;
    },
    { passive: true },
  );

  viewport.addEventListener(
    'touchmove',
    (e) => {
      const x = e.touches[0]?.clientX || touchStartX;
      if (Math.abs(x - touchStartX) > 8) touchMoved = true;
    },
    { passive: true },
  );

  viewport.addEventListener(
    'touchend',
    () => {
      if (touchMoved) suppressClickUntil = performance.now() + 400;
    },
    { passive: true },
  );

  // Move to the matching copy before animating to prevent a second jump.

  const normalizeClickTargetToMiddleSet = (clickedIndex) => {
    let shift = 0;
    if (clickedIndex < SET) shift = SET;
    else if (clickedIndex >= SET * 2) shift = -SET;
    if (!shift) return clickedIndex;

    const normalizedIndex = clickedIndex + shift;
    const cycleDelta = centerScrollLeft(normalizedIndex) - centerScrollLeft(clickedIndex);
    const normalizedActive = activePhysicalIndex + shift;

    isRemapping = true;
    shell.classList.add('is-remapping');
    viewport.style.scrollSnapType = 'none';
    viewport.style.scrollBehavior = 'auto';

    viewport.scrollLeft += cycleDelta;
    if (cards[normalizedActive]) setActive(normalizedActive);

    // Flush the position change before restoring transitions.

    void viewport.offsetWidth;
    shell.classList.remove('is-remapping');
    isRemapping = false;

    return normalizedIndex;
  };

  track.addEventListener('click', (e) => {
    const card = e.target.closest('.carousel-card');
    if (!card || performance.now() < suppressClickUntil || didDrag) return;

    const clickedIndex = Number(card.dataset.physicalIndex);
    if (!Number.isInteger(clickedIndex) || !cards[clickedIndex]) return;

    e.preventDefault();
    clearTimeout(settleTimer);

    const targetIndex = normalizeClickTargetToMiddleSet(clickedIndex);

    updateActiveIndicator(targetIndex);

    animateTo(targetIndex, 280, {
      remapAfter: false,
      activateDuringMove: false,
    });
  });

  const initialize = () => {
    viewport.style.scrollSnapType = 'none';
    viewport.scrollLeft = centerScrollLeft(START_INDEX);
    setActive(START_INDEX);
    syncShadows();

    requestAnimationFrame(() => {
      syncShadows();
      viewport.style.scrollSnapType = isFinePointer ? 'none' : '';
    });

    shell.addEventListener('animationend', syncShadows, { once: true });
  };

  initialize();

  let resizeTimer = 0;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(() => {
      withSnapDisabled(() => {
        viewport.scrollLeft = centerScrollLeft(activePhysicalIndex);
      });
      syncShadows();
    }, 120);
  });
})();
