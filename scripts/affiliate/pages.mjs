const products=[['google-review','Google Review'],['facebook','Facebook'],['instagram','Instagram'],['tiktok','TikTok'],['food-menu','Digital Menu']];
const contact='<a class="ask" href="mailto:affiliates@mybizdigital.my">affiliates@mybizdigital.my</a>';
const apply='<a class="pill" href="apply.html">Become an affiliate ↗</a>';
const policy='<a class="ask" href="terms.html">Terms and commission policy</a>';
const faq=[
 ['Is it free to join?','Yes. There are no registration fees, membership charges or compulsory purchases.'],
 ['How much can I earn?','You earn 10% of eligible product sales after discounts. A qualifying RM100 stand earns RM10. Shipping, taxes and refunded amounts are excluded.'],
 ['Do I need a minimum number of followers?','No. You can recommend products to your own business network, regardless of audience size.'],
 ['Do I need to own a stand?','No. Approved affiliates will receive product images, videos and sharing guides.'],
 ['How do I receive my referral link?','Once approved, you’ll receive a personal link and code at your registered email address.'],
 ['How are referrals tracked?','We record the code in the customer’s first verified enquiry. Their first eligible purchase must take place within 30 days. A link click alone does not establish a referral.'],
 ['Can I share a link on WhatsApp?','Yes. Share with people who welcome recommendations, disclose your commission and avoid unsolicited bulk messages.'],
 ['When will I get paid?','Approved balances of RM50 or more are scheduled for bank transfer by the 15th of the next month. Smaller balances carry forward.'],
 ['Can I refer myself?','No. Your own purchases and artificial transactions do not qualify.'],
 ['What happens if an order is cancelled or refunded?','A cancelled or fully refunded order earns no commission. A partial refund reduces the commission proportionately.'],
 ['Can I apply from outside Malaysia?','The pilot is open to Malaysian residents aged 18 and above.'],
 ['Is there a monthly sales target?','No. Promote at your own pace.'],
 ['Can I promote website or software services?','Only the five listed NFC products qualify for this pilot.']
];
function row(id,title,price,qty){
 return `<div class="line" data-price="${price}"><div><label for="${id}">${title}</label><small>RM${price.toLocaleString('en-US')} each</small></div>
 <div class="counter"><button type="button" data-step="-1" aria-label="Decrease ${title}">−</button><input id="${id}" type="text" inputmode="numeric" autocomplete="off" value="${qty}" aria-describedby="calc-error"><button type="button" data-step="1" aria-label="Increase ${title}">+</button></div>
 <span class="subtotal">RM${price*qty/10}</span></div>`;
}
const grid=(items,cls='')=>`<div class="columns ${cls}">${items.map(([h,p],i)=>`<div>${cls?'':'<span class="number">0'+(i+1)+'</span>'}<h3>${h}</h3><p>${p}</p></div>`).join('')}</div>`;
export const landing=`<section class="intro"><div class="eyebrow">Affiliate Program · Preview</div>
<h1>Share. Recommend. Earn.</h1>
<p>Introduce businesses to MyBizDigital NFC Smart Stands and earn <strong>10% commission</strong> on eligible first purchases.</p>
<small>Free to join · No minimum followers · No monthly targets</small>
<div class="hero-actions">${apply}<a class="ask" href="#estimate">Estimate earnings ↓</a></div>
</section>
<section id="estimate" aria-labelledby="calc-title"><div class="sheet">
<h2 id="calc-title">Estimate your earnings</h2>
<div class="headings"><span>Product</span><span>Quantity</span><span>Commission</span></div>
${row('stands','Individual NFC stands',100,20)}${row('bundles','Digital Menu bundles',800,2)}
<div id="calc-error" class="error" role="alert"></div>
<div class="reset-row"><small>Each bundle includes 10 stands.</small><button type="button" id="reset">Reset</button></div></div>
<div class="total"><span>Estimated commission</span><output for="stands bundles" aria-live="polite" aria-atomic="true">RM360.00</output>
<span id="basis">10% of RM3,600 in eligible sales</span>
<small>Illustration only. Actual earnings depend on eligible completed purchases and are not guaranteed.</small></div></section>
<noscript>Enable JavaScript to change the sample quantities.</noscript>
<section><h2>Why join MyBizDigital?</h2>${grid([
 ['Free to join','Start without fees or compulsory purchases.'],
 ['Earn 10%','Earn commission on each eligible referral.'],
 ['Share your way','Use social media, your website or personal recommendations.'],
 ['We handle the rest','We manage enquiries, orders, delivery and after-sales support.']
],'steps')}</section>
<section><h2>How it works</h2>${grid([
 ['Join','Tell us how you plan to introduce MyBizDigital to your audience. We review each application.'],
 ['Share','Use your personal link or code. Ask the customer to include the code in their first WhatsApp enquiry.'],
 ['Earn','We verify the first purchase and delivery, then include approved commissions in the monthly payout cycle.']
])}<p class="below">${policy}</p></section>
<section><h2>Products you can promote</h2><div class="catalog">${products.map(([id,name],i)=>`<a href="../index.html#stand-${id}"><img loading="lazy" width="1586" height="992" src="../assets/${id}-front.webp" alt="${name} NFC Smart Stand"><strong>${name}</strong><small>${i===4?'10 stands · RM800':'NFC stand · RM100'}</small><span>Earn RM${i===4?'80':'10'}</span><small>View product ↗</small></a>`).join('')}</div>
<p class="below">Estimates use current promotional prices. Commission is based on the eligible amount paid after discounts, excluding delivery and taxes.</p></section>
<section class="columns resources"><div><h2>Who can join?</h2><p>Malaysian residents aged 18 and above are welcome, including creators, students, freelancers, business owners and existing customers. No previous affiliate experience is required.</p></div>
<div><h2>What you’ll receive</h2><p>Approved affiliates receive product photographs, videos, pricing, sample captions and brand guidelines, along with a personal referral link and code.</p></div></section>
<section class="trial" id="referral"><h2>Try a sample referral</h2>
<p>Open the shop with sample code <strong>MBD-A0001</strong>. Choose “Enquire on WhatsApp” on a product to see a draft here in your browser. This test does not contact WhatsApp, register a referral or earn commission.</p>
<a href="../index.html?ref=MBD-A0001#products" class="pill">Preview referral ↗</a></section>
<section class="questions"><h2>Frequently asked questions</h2>${faq.map(([q,a])=>`<details><summary>${q}</summary><p>${a}</p></details>`).join('')}</section>
<section class="interest"><h2>Ready to get started?</h2><p>Preview the application before the program opens.</p>${apply}<p>Questions? ${contact}</p></section>`;
const fields=labels=>labels.map(([label,type='text',optional=false])=>
 `<label>${label}${optional?' (optional)':''}<input type="${type}" maxlength="250"${optional?'':' required'}></label>`).join('');
const options=(items,required=false)=>items.map(item=>`<label class="check"><input type="checkbox"${required?' required':''}><span>${item}</span></label>`).join('');
const states=['Johor','Kedah','Kelantan','Kuala Lumpur','Labuan','Melaka','Negeri Sembilan','Pahang','Penang','Perak','Perlis','Putrajaya','Sabah','Sarawak','Selangor','Terengganu'];
export const application=`<section class="application"><div class="eyebrow">Affiliate Program</div><h1>Become a MyBizDigital affiliate</h1>
<p class="notice"><strong>Local preview only.</strong> Use sample information. No application is sent or saved. All fields are required unless marked optional.</p>
<form id="affiliate-form" autocomplete="off" novalidate>
<fieldset disabled><legend>Personal information</legend><div class="fields">
${fields([['Full name'],['Email address','email'],['WhatsApp number','tel']])}
<label>State or Federal Territory<select required><option value="">Select your location</option>${states.map(s=>'<option>'+s+'</option>').join('')}</select></label>
${fields([['City'],['Occupation','text',true]])}</div></fieldset>
<fieldset disabled data-choice><legend>Where will you promote?</legend><p>Select at least one channel.</p>
<div class="fields">${options(['TikTok','Instagram','Facebook','YouTube','WhatsApp','Website or blog','Business network','Personal recommendations','Other'])}</div></fieldset>
<fieldset disabled><legend>Your audience</legend><div class="fields">
${fields([['Social profile or website URL','url',true],['Audience size','number',true],['Previous affiliate experience','text',true]])}</div></fieldset>
<fieldset disabled data-choice><legend>Products of interest</legend><p>Select at least one product.</p><div class="fields">${options(products.map(p=>p[1]))}</div></fieldset>
<fieldset disabled><legend>Your approach</legend><label>How would you introduce our NFC Smart Stands to potential customers?<textarea rows="4" maxlength="1500" required></textarea></label></fieldset>
<fieldset disabled><legend>Declaration</legend><p>${policy} · <a class="ask" href="terms.html#privacy">Affiliate privacy notice</a></p>
<div class="fields">${options(['I am at least 18 and reside in Malaysia.','I agree to the terms and commission policy.','I acknowledge the affiliate privacy notice.','I will promote products honestly and disclose my commission.','My application details are accurate.'],true)}</div></fieldset>
<div class="hero-actions"><button type="submit" class="pill" disabled>Check application →</button><button type="reset" class="ask" disabled>Clear form</button></div>
<p role="status" tabindex="-1"></p></form>
<noscript>Enable JavaScript to check the form locally.</noscript>
<p class="below">Questions? ${contact}</p></section>`;
const rules=[
 ['Operator and eligibility','MYBIZ DIGITAL SOLUTIONS operates MyBizDigital.my. Malaysian residents aged 18 or older may apply. Participation requires our approval and accurate information. One account per person unless agreed in writing.'],
 ['Independent participation','Joining is free. No purchase or recruitment is required. Affiliates cover their own promotional expenses and cannot enter contracts, take payments, offer warranties or make commitments for MyBizDigital.'],
 ['Referral attribution','Use your assigned link or code. We credit the first verified enquiry for a new customer with a valid code. A later code cannot replace it. The customer’s first purchase must be made within 30 days of that enquiry. Only one commission applies per transaction, including any field sales commission. No repeat or self-referrals qualify.'],
 ['Eligible sales','Commission is 10% of the amount actually paid for eligible NFC products after discounts. Delivery, taxes, services, cancellations, refunds and fraudulent orders are excluded. Customers pay shipping separately based on quantity and destination.'],
 ['Verification and payment','We verify payment and hold commission for 14 days after confirmed delivery. Unresolved disputes may extend the hold. Approved balances of RM50 or more at month-end are scheduled for transfer to a verified Malaysian bank account by the 15th of the next month. Smaller balances carry forward without routine expiry while active. Incorrect bank details can delay payment.'],
 ['Refunds','Full refunds remove the commission. Partial refunds reduce it proportionally. If already paid, a documented adjustment may be applied to future commissions, subject to law and an opportunity to dispute the adjustment.'],
 ['Promotion and disclosure','Use accurate pricing and authorised materials. Disclose the relationship clearly at the start of each promotion in its language. For example, “Ad · I may earn a commission if you purchase through this link.” Obtain prior written approval for paid advertising.'],
 ['Prohibited activities','No unsolicited bulk messages, artificial transactions, fake reviews, misleading product claims, guaranteed earnings, impersonation, unauthorised discounts, disclosure of confidential information, recruitment commissions or sub-affiliates.'],
 ['Brand assets','You have limited permission to use approved materials only while participating. Ownership stays with the respective rights holders.'],
 ['Withdrawal and suspension','You may withdraw by email. We may suspend or end participation for fraud, material breaches or misuse. After reconciliation we will pay legitimate undisputed balances, including amounts below RM50 at closure.'],
 ['Changes and disputes','We will give reasonable advance notice of changes. Changes apply prospectively and do not reduce commissions already earned. Email us within 30 days of receiving a statement to request review. Include your affiliate ID and transaction reference.'],
 ['Governing law','Malaysian law applies. These terms preserve rights that cannot legally be excluded.']
];
export const terms=`<section class="application"><div class="eyebrow">Affiliate Program · Draft for review</div><h1>Terms and commission policy</h1>
<p class="notice">Preview only. The program has not launched. No commissions are being recorded or paid.</p>
${rules.map(([h,p],i)=>`<h2>${i+1}. ${h}</h2><p>${p}</p>`).join('')}
<h2 id="privacy">Affiliate privacy notice</h2>
<p>When registration opens, MYBIZ DIGITAL SOLUTIONS will use your contact details, location, promotional channels and application answers to assess eligibility and manage participation. Required details allow us to assess your application. Optional information can be omitted. We will use referral records and verified payment details to verify sales, process payments, prevent fraud and meet legal obligations. We may share necessary details with authorised staff, service providers, banks and authorities where required. Registration does not subscribe you to marketing.</p>
<p>Contact us to request access or correction, withdraw consent or ask about your choices. Withdrawal may prevent us from managing your participation. See our <a class="ask" href="../privacy-policy.html">Privacy Policy</a>.</p>
<div lang="ms"><h2>Notis privasi ahli gabungan</h2>
<p>Apabila pendaftaran dibuka, MYBIZ DIGITAL SOLUTIONS akan menggunakan maklumat hubungan, lokasi, saluran promosi dan jawapan anda untuk menilai kelayakan serta mengurus penyertaan. Maklumat wajib diperlukan untuk menilai permohonan. Maklumat pilihan boleh ditinggalkan. Rekod rujukan dan butiran pembayaran yang disahkan akan digunakan untuk mengesahkan jualan, memproses bayaran, mencegah penipuan dan memenuhi kewajipan undang-undang. Maklumat yang diperlukan boleh dikongsi dengan kakitangan yang diberi kuasa, penyedia perkhidmatan, bank dan pihak berkuasa jika perlu. Pendaftaran tidak melanggan anda kepada e-mel pemasaran.</p>
<p>Hubungi kami untuk meminta akses atau pembetulan, menarik balik persetujuan atau bertanya tentang pilihan anda. Penarikan persetujuan mungkin menyebabkan kami tidak dapat mengurus penyertaan anda.</p></div>
<p>${contact}</p></section>`;
