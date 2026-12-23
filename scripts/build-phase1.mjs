import {markSvg} from './brand-marks.mjs';
/**
 * PHASE1-001: strictly local, static, enquiry-only release builder.
 * Runs the existing LAUNCH-01 builder first; never edits source HTML/assets or deploys.
 * DESIGN-001 assets from the containing branch are copied unchanged by LAUNCH-01.
 */
import { execFileSync } from 'node:child_process';
import { readFile, writeFile, copyFile, readdir } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { newsletterFooter } from './phase1-newsletter.mjs';
import { bindGallerySwipe } from './phase1-gallery.mjs';
import { phase1Content } from './phase1-content.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const dist = path.join(root, 'dist');
const rootPages = [
  'index.html', 'about.html', 'business-apps.html', 'contact.html',
  'order-support.html', 'privacy-policy.html', 'product-support.html',
  'terms-and-conditions.html', 'web-development.html'
];
const WHATSAPP = 'https://wa.me/601128194900';
const quoteMessage = 'Hello MyBizDigital, I would like to request a business quotation for your digital solutions. Please share the next steps.';
function assert(ok, message) { if (!ok) throw Error('PHASE1-001 release halted: ' + message); }
function replaceOnce(haystack, expression, replacement, reason) {
  const matches = haystack.match(expression);
  assert(matches?.length === 1, `${reason} must appear exactly once (found ${matches?.length || 0})`);
  return haystack.replace(expression, replacement);
}
function preserveNavigationWithoutCommerce(html) {
  // Remove the source elements, not just their CSS visibility. Do not alter the five approved nav items.
  html = html.replace(/<a\b[^>]*class="cart-button"[^>]*>[\s\S]*?<\/a>/g, '');
  html = html.replace(/<a\b[^>]*class="nav-login"[^>]*>[\s\S]*?<\/a>/g, '');
  html = html.replace(/<a\b[^>]*class="btn btn-primary nav-signup"[^>]*>[\s\S]*?<\/a>/g, '');
  html = html.replace(/<div class="mobile-actions">[\s\S]*?<\/div>/g, '');
  // Other pages load a read-only localStorage cart badge, which has no Phase 1 purpose.
  html = html.replace(/<script\s+src="assets\/cart-nav-count\.js"\s+defer><\/script>/g, '');
  assert(!/class="(?:cart-button|nav-login|[^"]*\bnav-signup\b|mobile-actions)"/.test(html), 'commerce/account navigation remains');
  assert(!/href="(?:index\.html)?#(?:login|signup|cart|checkout)"/.test(html), 'account or cart navigation route remains');
  return html;
}
function addTikTokProfile(html) {
  const socials = /<nav\b[^>]*class="mbd-f-socials"[^>]*>[\s\S]*?<\/nav>/g;
  return replaceOnce(html, socials, nav => {
    assert(!/tiktok\.com/i.test(nav), 'TikTok profile already present in footer');
    const link = `<a href="https://www.tiktok.com/@mybizdigital1" target="_blank" rel="noopener noreferrer" aria-label="MyBizDigital on TikTok" title="TikTok"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2h3.5A5.5 5.5 0 0 0 22 7.5V11a9 9 0 0 1-5.5-1.88v6.38A6.5 6.5 0 1 1 10 9v3.5a3 3 0 1 0 3 3Z"/></svg></a>`;
    return nav.replace('</nav>', link + '\n    </nav>');
  }, 'footer social navigation');
}
function addPhase1Assets(html) {
  assert(html.includes('</head>') && html.includes('</body>'), 'missing standard HTML head/body');
  html = html.replace('</head>', '<link rel="stylesheet" href="assets/phase1-site.css"></head>');
  html = html.replace('</body>', '<script src="assets/phase1-site.js" defer></script></body>');
  return html;
}
function fixProductSchema(html) {
  return html.replace(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g, (full, raw) => {
    let data;
    try { data = JSON.parse(raw); } catch { return full; }
    // Not offering online purchasing or asserting stock availability in Phase 1.
    if (data['@type'] === 'Product') {
      delete data.offers;
      return `<script type="application/ld+json">\n${JSON.stringify(data, null, 2)}\n</script>`;
    }
    return full;
  });
}
function phase1013Home(html) {
  html = html.replace('aria-labelledby="trusted-title"', 'aria-label="Business categories"').replace('<h2 class="section-title trusted-title" id="trusted-title">Trusted by Malaysian Businesses &amp; SMEs</h2>', '');
  const marks = new Map([
    ['Klinik Harmoni','KH'], ['Urban Cut Barbershop','UC'], ['Kak Ina Tomyam','KI'],
    ['Artisan Roast','AR'], ['Klinik Pergigian Senyum','KS'], ['Bloom &amp; Bean Café','BB'],
    ['PrimeCare Pharmacy','PC'], ['GlowLab Beauty','G'], ['FitCore Studio','FC'],
    ['Happy Paws Vet','HP'], ['Fresh Basket Grocer','FB'], ['Pixel Print House','PP']
  ]);
  let count = 0;
  html = html.replace(/<span class="business-name">([^<]+)<\/span>/g, (label, name) => {
    const mark = marks.get(name);
    assert(mark, 'Missing business mark for ' + name);
    count++;
    return `<span class="business-mark" data-mark="${mark}" aria-hidden="true">${markSvg(mark)}</span>` + label;
  });
  assert(count === 4 * marks.size, 'Unexpected slider length');
  html = replaceOnce(html, '    let touchStartX = null;', '', 'legacy gallery state');
  return replaceOnce(html, /    media\.addEventListener\('touchstart',[\s\S]*?(?=    show\(0\);)/,
    () => `    (${bindGallerySwipe.toString()})(media, delta => show(index + delta));\n\n`, 'product swipe handlers');
}
function phase1Home(html) {
  html = phase1013Home(html);
  html = replaceOnce(html, /<script id="mbd-purchase-js-v193">[\s\S]*?<\/script>/, '', 'legacy transactional script');
  html = replaceOnce(html,
    /<a class="btn btn-secondary" href="contact\.html" data-mbd-enquiry="general" id="quote">Request Business Quote<\/a>/,
    `<a class="btn btn-secondary" href="${WHATSAPP}?text=${encodeURIComponent(quoteMessage)}" target="_blank" rel="noopener noreferrer" id="quote">Request Business Quote</a>`,
    'business quote CTA');
  // Preserve the existing Shop NFC Stands CTA, #products destination, all card HTML and media.
  assert(html.includes('href="#products" id="shop">Shop NFC Stands</a>'), 'Shop NFC destination changed');
  assert((html.match(/data-product-card=""/g) || []).length === 5, 'five NFC product cards expected');
  html = fixProductSchema(html);
  return phase1005Home(html);
}
function phase1005Home(html) {
  const before = ['RM100', 'RM100', 'RM100', 'RM100', 'RM800 / 10 tables'];
  const promo = ['RM100', 'RM100', 'RM100', 'RM100', 'RM800'];
  const regular = ['RM111', 'RM111', 'RM111', 'RM111', 'RM1,111'];
  let i = 0;
  html = html.replace(/<span class="product-price">([^<]+)<\/span>/g, (_, current) => {
    assert(i < 5 && current === before[i], `unexpected NFC card price at ${i + 1}: ${current}`);
    const amount = value => Number(value.replace(/[^0-9]/g,''));
    const savings = amount(regular[i])-amount(promo[i]);
    const percent = Number((100*savings/amount(regular[i])).toFixed(1));
    const pair = `<span class="mbd-phase1-price-pair"><span class="product-price">${promo[i]}</span><del class="mbd-phase1-regular-price">${regular[i]}</del><span class="mbd-off" title="Save RM${savings}">${percent}% OFF</span></span>`;
    return pair + (i++ === 4 ? '<span class="mbd-phase1-bundle-note">10 NFC stands per bundle</span>' : '');
  });
  assert(i === 5, `expected 5 NFC price presentations, found ${i}`);
  html = replaceOnce(html, 'Rated 5.0 by First-Time Buyers', 'NFC Experiences in Everyday Business', 'review heading');
  html = replaceOnce(html,
    'How MyBizDigital NFC Smart Stands support reviews, social engagement and digital menus. Illustrative feedback for preview only.',
    'How MyBizDigital NFC Smart Stands support reviews, social engagement and digital menus.', 'review subtitle');
  const labels = (html.match(/ · Illustrative<\/span>/g) || []).length;
  assert(labels === 60, `expected 60 sample industry labels across two sets, found ${labels}`);
  html = html.replace(/ · Illustrative<\/span>/g, '</span>');
  html = html.replace(/aria-label="Illustrative ([^"]+) feedback"/g, 'aria-label="Sample $1 feedback"');
  // Preserve the original cards and moving lane. Mark each fictional example
  // where it appears instead of implying a real buyer score.
  const stars = '<span class="mbd-marquee-stars" aria-label="Five stars, illustrative">★★★★★</span>';
  assert(html.split(stars).length === 61, 'unexpected sample card markup');
  html = html.replaceAll(stars, '<span class="mbd-example-label">Example</span>');
  html = html.replace('aria-label="Scrolling illustrative feedback in Bahasa Malaysia and Malaysian English"',
    'aria-label="Sample business feedback scenarios. Scroll horizontally or use the left and right arrow keys."');
  return html;
}
function phase1Contact(html) {
  const message = 'Hello MyBizDigital, I would like to enquire about your NFC products, website design or business software services.';
  const section = `<section class="mbd-launch-enquiry mbd-phase1-contact" role="region" aria-label="Contact MyBizDigital">
<h3>Chat with our team</h3>
<p>Ask about NFC Smart Stands, website development or custom software. Your message opens in WhatsApp for you to review and send.</p>
<a class="mbd-contact-submit mbd-launch-mailto" href="${WHATSAPP}?text=${encodeURIComponent(message)}" target="_blank" rel="noopener noreferrer" aria-label="Chat with MyBizDigital on WhatsApp">Chat on WhatsApp <span aria-hidden="true">↗</span></a>
<p class="mbd-phase1-email-label">Prefer email? <a href="mailto:support@mybizdigital.my?subject=MyBizDigital%20Business%20Enquiry">support@mybizdigital.my</a></p>
<p class="mbd-launch-contact-note">No information is submitted by this website. WhatsApp opens a conversation; you choose whether to send your message.</p>
</section>`;
  html = replaceOnce(html, /<section class="mbd-launch-enquiry"[\s\S]*?<\/section>/, section, 'LAUNCH-01 email fallback');
  html = html.replace('Send an enquiry</h2>', 'Get in touch</h2>');
  html = html.replace('Email us directly and our team will review your enquiry.', 'WhatsApp is the quickest way to reach our team. Email is also available.');
  assert(!/\b<form\b/i.test(html), 'contact form remains in public build');
  return html;
}
function assertStaticReleaseSafety(distFiles) {
  const forbidden = /^(?:\.env(?:\..*)?|\.git\/|\.firebaserc$|firebase\.json$|firebase\.launch\.json$|functions\/|node_modules\/|scripts\/|tests\/|docs\/|ASSET_MANIFEST\.json$|IMAGE_CHANGE_MANIFEST\.json$|netlify\/|netlify\.toml$)/;
  for (const file of distFiles) assert(!forbidden.test(file), 'private/operational file leaked: '+file);
}
async function allFiles(dir, prefix = '') {
  const out = [];
  for (const e of await readdir(dir, { withFileTypes: true })) {
    const rel = path.posix.join(prefix, e.name);
    if (e.isDirectory()) out.push(...await allFiles(path.join(dir, e.name), rel));
    else out.push(rel);
  }
  return out;
}
async function main() {
  // Reuse the exact LAUNCH-01 release builder from this branch. No Firebase CLI or cloud calls.
  execFileSync(process.execPath, ['scripts/build-launch.mjs'], { cwd: root, stdio: 'inherit' });
  await copyFile(path.join(root, 'scripts/phase1-site.js'), path.join(dist, 'assets/phase1-site.js'));
  await copyFile(path.join(root, 'scripts/phase1-site.css'), path.join(dist, 'assets/phase1-site.css'));
  // 761–1023px: keep KPI typography and padding, give values room to fit.
  // Original demo source and all other viewport rules remain unchanged.
  const appCss = path.join(dist, 'assets/app-demo.css');
  await writeFile(appCss, await readFile(appCss, 'utf8') +
    '\n/* PHASE1-007 tablet KPI fit */\n@media (min-width:761px) and (max-width:1023px){.app-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.app-kpi strong{min-width:0;white-space:normal;overflow-wrap:anywhere}}\n');
  const barberDemo = path.join(dist, 'demos/barber-01/index.html');
  const barberHtml = await readFile(barberDemo, 'utf8');
  assert(!/<meta\b[^>]*name=["']robots["']/i.test(barberHtml), 'Barber robots tag changed; review before rebuilding');
  await writeFile(barberDemo, replaceOnce(barberHtml, /<head>/,
    '<head>\n<meta name="robots" content="noindex,nofollow">', 'Barber demo head'));
  const newsletter = JSON.parse(await readFile(path.join(root, 'scripts/phase1-newsletter-config.json'), 'utf8'));
  for (const page of rootPages) {
    const file = path.join(dist, page);
    let html = await readFile(file, 'utf8');
    html = preserveNavigationWithoutCommerce(html);
    if (page === 'index.html') html = phase1Home(html);
    if (page === 'contact.html') html = phase1Contact(html);
    html = phase1Content(page, html);
    html = addTikTokProfile(html);
    html = newsletterFooter(html, newsletter);
    html = addPhase1Assets(html);
    await writeFile(file, html, 'utf8');
  }
  // A retired page script must not remain reachable in the public output if not referenced.
  // (The source and both manifests remain entirely untouched.)
  const { rm } = await import('node:fs/promises');
  await rm(path.join(dist, 'assets/cart-nav-count.js'), { force: true });
  const files = await allFiles(dist);
  assertStaticReleaseSafety(files);
  assert(files.filter(f => f.endsWith('.html')).length === 40, '40 original HTML routes not preserved');
  assert(files.filter(f => f.startsWith('demos/') && f.endsWith('/index.html')).length === 15, '15 website demos not preserved');
  assert(files.filter(f => f.startsWith('apps/') && f.endsWith('/index.html')).length === 16, '16 business demos not preserved');
  console.log(`PHASE1-001: ${files.length} public files, 40 HTML routes, 31 demos. Non-transactional, no deployment.`);
}
await main();
