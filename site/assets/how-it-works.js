(() => {
  const section = document.getElementById('how-it-works');
  if (!section) return;
  const tabs = [...section.querySelectorAll('[data-hiw-tab]')];
  const steps = [...section.querySelectorAll('[data-hiw-step]')];
  const titles = [...section.querySelectorAll('[data-hiw-title]')];
  const descriptions = [...section.querySelectorAll('[data-hiw-desc]')];
  const stand = section.querySelector('[data-hiw-stand]');
  const phoneBody = section.querySelector('[data-hiw-screen]');
  const visual = section.querySelector('[data-hiw-visual]');
  const caption = section.querySelector('[data-hiw-caption]');
  const note = section.querySelector('[data-hiw-note]');
  const panel = section.querySelector('[role="tabpanel"]');
  const video = section.querySelector('[data-hiw-video]');

  const media = {
    google: 'assets/hiw-google-demo.mp4',
    social: 'assets/hiw-social-demo.mp4',
    menu: 'assets/hiw-menu-demo.mp4',
  };

  const hiwPosters = {
    google: 'assets/hiw-google-poster.jpg',
    social: 'assets/hiw-social-poster.jpg',
    menu: 'assets/hiw-menu-poster.jpg',
  };
  const standImages = {
    google: stand.getAttribute('src'),
    social: 'assets/hiw-social-stand.webp',
    menu: 'assets/hiw-menu-stand.webp',
  };

  const data = {
    google: {
      alt: 'Google Review NFC Stand',
      steps: [
        ['Customer Taps', 'Hold a compatible phone close to the NFC stand at the restaurant counter.'],
        ['Review Page Opens', 'Your Google review link opens on the phone.'],
        [
          'Rate, Write & Submit',
          'Customer selects a rating, writes about the pizza and friendly staff, then posts it.',
        ],
      ],
      captions: [
        'Unlocked phone approaches the NFC stand',
        'Trattoria Bella review page opens',
        'Five stars, pizza-and-service review, Post and confirmation',
      ],
      note: 'Uploaded Google Review NFC demonstration: the customer taps at the cashier counter, opens Trattoria Bella’s review form, writes a review and submits it.',
    },
    social: {
      alt: 'Instagram NFC Stand',
      steps: [
        ['Customer Taps', 'Hold an unlocked phone near the social media NFC stand.'],
        ['Social Profile Opens', 'The business social profile opens from the NFC link.'],
        ['Tap Follow', 'Customer taps Follow; the button changes to Following.'],
      ],
      captions: [
        'Phone screen ON — approach the stand',
        'Business social profile opens',
        'Follow becomes Following',
      ],
      note: 'Uploaded Instagram NFC demonstration: the customer taps the Instagram stand and opens the restaurant profile to follow it. Facebook, Instagram and TikTok stands are listed separately in Products.',
    },
    menu: {
      alt: 'Food Menu NFC Stand',
      steps: [
        ['Customer Taps', 'Hold an unlocked phone near the table-menu NFC stand.'],
        ['Digital Menu Opens', 'The restaurant menu opens on the phone.'],
        ['Add Items & Order', 'Customer adds two items and completes an order.'],
      ],
      captions: [
        'Phone screen ON — approach the stand',
        'Digital food menu opens',
        'Two items added — order placed',
      ],
      note: 'Uploaded Food Menu demonstration: the customer taps the stand, opens Trattoria Bella’s menu, selects food, reviews the basket and places an order. Live ordering requires a connected checkout system.',
    },
  };

  const screenHTML = (kind, step) => {
    if (step === 0)
      return '<div class="hiw-home-screen"><div><div class="hiw-home-time">9:41</div><div style="font-size:.84em">Thursday · Ready to tap</div></div><div class="hiw-home-ready">◉ &nbsp; Phone unlocked<br><small>Hold near the NFC stand</small></div></div>';
    if (kind === 'google')
      return step === 1
        ? '<div class="hiw-app-top"><span class="hiw-google-g">G</span> Google Reviews</div><div class="hiw-phone-heading">Klinik Harmoni</div><p class="hiw-phone-small">Share your experience</p><div class="hiw-stars" style="color:#c7cdd5">☆☆☆☆☆</div><div class="hiw-input-fake">Tell others about your visit...</div><div class="hiw-primary-fake" style="background:#cbd7e6">Post</div>'
        : '<div class="hiw-app-top"><span class="hiw-google-g">G</span> Google Reviews</div><div class="hiw-phone-heading">Klinik Harmoni</div><p class="hiw-phone-small">Your experience</p><div class="hiw-stars">★★★★★</div><div class="hiw-input-fake">Great service and friendly staff.</div><div class="hiw-success"><span class="hiw-check">✓</span> Review posted</div>';
    if (kind === 'social')
      return (
        '<div class="hiw-app-top">Social profile</div><div class="hiw-profile">B</div><div class="hiw-profile-name">Your Business</div><div class="hiw-metrics">124 posts &nbsp; · &nbsp; 2.3k followers</div><div class="hiw-social-button ' +
        (step === 2 ? 'is-following' : '') +
        '">' +
        (step === 2 ? '✓ Following' : 'Follow') +
        '</div><div class="hiw-social-grid"><i></i><i></i><i></i><i></i><i></i><i></i></div>'
      );
    return step === 1
      ? '<div class="hiw-app-top">☰ &nbsp; Café Menu</div><div class="hiw-phone-heading">Order something good</div><div class="hiw-menu-row"><div><strong>Latte</strong><small>RM 12.00</small></div><span class="hiw-add">+ Add</span></div><div class="hiw-menu-row"><div><strong>Croissant</strong><small>RM 9.00</small></div><span class="hiw-add">+ Add</span></div><div class="hiw-primary-fake">View Cart</div>'
      : '<div class="hiw-app-top">☰ &nbsp; Café Menu</div><div style="text-align:center;margin:16% auto 8%"><span class="hiw-check" style="display:inline-grid;place-items:center;width:46px;height:46px;background:#0fab70;color:#fff;border-radius:50%;font-size:26px">✓</span></div><div class="hiw-phone-heading" style="text-align:center">Order placed!</div><p class="hiw-phone-small" style="text-align:center">Latte × 1<br>Croissant × 1</p><div class="hiw-primary-fake">Order successful</div>';
  };

  let kind = 'google';
  let step = 0;
  let sectionVisible = false;
  const showStage = (nextStep) => {
    step = nextStep;
    const current = data[kind];
    steps.forEach((btn, i) => btn.setAttribute('aria-pressed', String(i === step)));
    phoneBody.innerHTML = screenHTML(kind, step);
    caption.textContent = String(step + 1).padStart(2, '0') + ' / 03 · ' + current.captions[step];
  };
  const updatePlayback = () => {
    if (!media[kind] || !sectionVisible) {
      video.pause();
      return;
    }
    if (video.getAttribute('src') !== media[kind]) {
      video.src = media[kind];
      video.load();
    }
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      video.controls = true;
      return;
    }
    video.play().catch(() => {});
  };
  const showKind = (nextKind) => {
    if (!data[nextKind]) return;
    kind = nextKind;
    tabs.forEach((tab) => {
      const active = tab.dataset.hiwTab === kind;
      tab.setAttribute('aria-selected', String(active));
      tab.tabIndex = active ? 0 : -1;
    });
    panel.setAttribute('aria-labelledby', 'hiw-tab-' + kind);
    visual.dataset.kind = kind;
    stand.src = standImages[kind];
    stand.alt = data[kind].alt;
    data[kind].steps.forEach(([title, description], i) => {
      titles[i].textContent = title;
      descriptions[i].textContent = description;
    });
    note.textContent = data[kind].note;
    video.pause();
    if (hiwPosters[kind]) video.poster = hiwPosters[kind];
    if (media[kind]) {
      visual.classList.add('hiw-video-ready');
    } else {
      video.removeAttribute('src');
      video.load();
      visual.classList.remove('hiw-video-ready');
    }
    showStage(0);
    updatePlayback();
  };
  tabs.forEach((tab, i) => {
    tab.addEventListener('click', () => showKind(tab.dataset.hiwTab));
    tab.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight' && e.key !== 'Home' && e.key !== 'End') return;
      e.preventDefault();
      const target =
        e.key === 'Home'
          ? 0
          : e.key === 'End'
            ? tabs.length - 1
            : (i + (e.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
      tabs[target].focus();
      showKind(tabs[target].dataset.hiwTab);
    });
  });
  const chapterStart = { google: [0, 2.7, 4.0], social: [0, 2.8, 4.6], menu: [0, 2.5, 4.4] };
  video.addEventListener('timeupdate', () => {
    if (!video.duration || !Number.isFinite(video.currentTime)) return;
    const starts = chapterStart[kind];
    const target = video.currentTime < starts[1] ? 0 : video.currentTime < starts[2] ? 1 : 2;
    if (step !== target) showStage(target);
  });
  steps.forEach((button, i) =>
    button.addEventListener('click', () => {
      showStage(i);
      if (video.readyState > 0 && Number.isFinite(video.duration)) video.currentTime = chapterStart[kind][i];
    }),
  );
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        sectionVisible = entries[0].isIntersecting;
        updatePlayback();
      },
      { threshold: 0.15 },
    );
    observer.observe(section);
  } else {
    sectionVisible = true;
  }
  showKind('google');
})();
