// Release-output copy only. All policy text remains a draft for owner/legal review.
const warrantyCounts = {'index.html': 1, 'product-support.html': 3, 'order-support.html': 4};
const privacy = [
  ['2. Personal data we may collect', 'For enquiries we may receive your name, business details, email address, WhatsApp number and any links, messages or files you choose to share. Technical data may include IP addresses, device information and security logs.'],
  ['2. Data peribadi yang mungkin dikumpulkan', 'Untuk pertanyaan, kami mungkin menerima nama, butiran perniagaan, alamat e-mel, nombor WhatsApp serta pautan, mesej atau fail yang anda kongsikan. Data teknikal mungkin termasuk alamat IP, maklumat peranti dan log keselamatan.'],
  ['3. Where the data comes from and what is required', 'We receive information from you and from the systems that deliver this site. You can browse without an account. To respond to a request we need your contact details and enough information about your enquiry. Please do not send payment credentials.'],
  ['3. Sumber data dan maklumat yang diwajibkan', 'Kami menerima maklumat daripada anda dan sistem yang menyediakan laman ini. Anda boleh melayari laman ini tanpa akaun. Untuk menjawab pertanyaan, kami memerlukan maklumat hubungan dan butiran pertanyaan yang mencukupi. Jangan hantar maklumat keselamatan pembayaran.'],
  ['5. Google Sign-In and account information', 'Opening a WhatsApp link passes the draft to WhatsApp. Review the details before sending. Customer sign-in and online checkout are unavailable on this site.', '5. WhatsApp enquiries and accounts'],
  ['5. Log Masuk Google dan maklumat akaun', 'Apabila anda membuka pautan WhatsApp, draf mesej dihantar kepada WhatsApp. Semak butiran sebelum menghantar mesej. Log masuk pelanggan dan daftar keluar dalam talian tidak tersedia di laman ini.', '5. Pertanyaan WhatsApp dan akaun'],
  ['6. Service providers and disclosures', 'Website hosting and email providers process technical requests and correspondence. WhatsApp processes messages and links you open under its own privacy policy. We may disclose information where required or permitted by law.',
    '6. Service providers and disclosures', 'Website newsletter sign-up is currently unavailable. If you opt in to our newsletter, Brevo processes your email address and subscription status to confirm your request and send product updates and promotions. Confirm by email to subscribe. You can unsubscribe through the link in each newsletter. Enquiries do not subscribe you.'],
  ['6. Penyedia perkhidmatan dan pendedahan', 'Penyedia pengehosan dan e-mel memproses permintaan teknikal dan surat-menyurat. WhatsApp memproses mesej dan pautan yang anda buka mengikut dasar privasinya. Kami mungkin mendedahkan maklumat jika diwajibkan atau dibenarkan oleh undang-undang.',
    '6. Penyedia perkhidmatan dan pendedahan', 'Pendaftaran surat berita di laman ini belum tersedia. Jika anda bersetuju untuk melanggan, Brevo memproses alamat e-mel dan status langganan anda untuk mengesahkan permintaan serta menghantar berita produk dan promosi. Sahkan melalui e-mel untuk melanggan. Anda boleh berhenti melanggan melalui pautan dalam setiap surat berita. Pertanyaan tidak mendaftarkan anda sebagai pelanggan surat berita.'],
  ['8. Cookies, local storage and third-party services', 'Hosting and embedded resources may receive technical request information. You can manage cookies and local storage in your browser. This site does not maintain a shopping cart.'],
  ['8. Kuki, storan setempat dan perkhidmatan pihak ketiga', 'Penyedia pengehosan dan sumber terbenam mungkin menerima maklumat permintaan teknikal. Anda boleh mengurus kuki dan storan setempat dalam pelayar anda. Laman ini tidak menyediakan troli beli-belah.']
];
const terms = [
  ['6. Payment security', 'We do not collect payment on this site. Never send card details, banking passwords or one-time codes in an enquiry.'],
  ['6. Keselamatan pembayaran', 'Kami tidak menerima bayaran di laman ini. Jangan hantar butiran kad, kata laluan perbankan atau kod sekali guna dalam pertanyaan.'],
  ['2. Accounts and verification', 'You can browse and request a quotation without creating an account. Customer registration and sign-in are unavailable on this site.'],
  ['2. Akaun dan pengesahan', 'Anda boleh melayari laman ini dan meminta sebut harga tanpa membuka akaun. Pendaftaran dan log masuk pelanggan tidak tersedia di laman ini.'],
  ['5. Shopping cart, checkout and orders', 'Select a product to prepare a WhatsApp enquiry. Review the message before sending it. Opening a draft does not place an order, reserve stock or collect payment. Please confirm pricing, availability and delivery with us before ordering. This site has no shopping cart or online checkout.', '5. Enquiries and orders'],
  ['5. Troli, daftar keluar dan pesanan', 'Pilih produk untuk menyediakan pertanyaan melalui WhatsApp. Semak mesej sebelum menghantarnya. Membuka draf tidak membuat pesanan, menempah stok atau membuat bayaran. Sila sahkan harga, ketersediaan dan penghantaran dengan kami sebelum membuat pesanan. Laman ini tidak menyediakan troli atau daftar keluar dalam talian.', '5. Pertanyaan dan pesanan']
];

function policyDraft(html, changes) {
  for (const [heading, copy, title = heading, extra] of changes) {
    const marker = '<section><h3>' + heading + '</h3>';
    const start = html.indexOf(marker);
    const end = html.indexOf('</section>', start);
    if (start < 0 || end < 0 || start !== html.lastIndexOf(marker) ||
        html.slice(start + marker.length, end).includes('<section')) {
      throw Error('Review changed policy section: ' + heading);
    }
    html = html.slice(0, start) + '<section><h3>' + title + '</h3><p>' + copy + '</p>' +
      (extra ? '<p>' + extra + '</p>' : '') + html.slice(end);
  }
  return html.replace('through the public enquiry form', 'in your enquiry')
    .replace('melalui borang pertanyaan awam', 'dalam pertanyaan anda')
    .replace('Last revised: 27 October 2026', 'Draft for review / Draf untuk semakan');
}

export function phase1Content(page, html) {
  const warranty = /(?:5-Year|5-year|five-year)(?= (?:NFC Chip Warranty|chip warranty|NFC chip warranty|warranty))/g;
  if ((html.match(warranty)?.length ?? 0) !== (warrantyCounts[page] ?? 0)) {
    throw Error('Review changed warranty text on ' + page);
  }
  html = html.replace(warranty, value => value.replace('5', '7').replace('five', 'seven'))
    .replaceAll('aria-label="Open MyBizDigital enquiry form"', 'aria-label="Contact MyBizDigital at support@mybizdigital.my"');
  if (page === 'privacy-policy.html') html = policyDraft(html, privacy);
  if (page === 'terms-and-conditions.html') html = policyDraft(html, terms);
  if (page === 'index.html') {
    const organization = {
      '@context': 'https://schema.org', '@type': 'Organization',
      name: 'MyBizDigital', legalName: 'MYBIZ DIGITAL SOLUTIONS',
      url: 'https://mybizdigital.my/', areaServed: 'Malaysia',
      description: 'NFC Smart Stands, website development and custom business software for Malaysian businesses.'
    };
    html = html.replace('</head>', '<script type="application/ld+json">' + JSON.stringify(organization) + '</script>\n</head>');
  }
  const descriptions = {
    'index.html': 'Compare NFC Smart Stands for Google reviews, social profiles and digital menus in Malaysia. Ask MyBizDigital for a quotation on WhatsApp.',
    'privacy-policy.html': 'How MyBizDigital handles WhatsApp enquiries, email and newsletter consent. Read our privacy notice in English or Bahasa Malaysia.',
    'terms-and-conditions.html': 'MyBizDigital terms for NFC Smart Stand enquiries, quotations, website design and business software in English and Bahasa Malaysia.',
    'web-development.html': 'Explore 15 website design demos for Malaysian businesses and request a custom website quotation from MyBizDigital.',
    'business-apps.html': 'Explore 16 interactive business software demos with sample data and ask MyBizDigital about a custom application for your Malaysian business.'
  };
  if (descriptions[page]) {
    html = html.replace(/<meta\b[^>]*name="description"[^>]*>/i,
      '<meta name="description" content="' + descriptions[page] + '">');
  }
  return html;
}
