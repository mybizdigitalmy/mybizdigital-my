const field=(label,type='text',optional=false,attrs='')=>{
 const props=(optional?'':' required')+' '+attrs;
 const control=Array.isArray(type)?`<select${props}><option value="">Select</option>${type.map(x=>'<option>'+x+'</option>').join('')}</select>`:
 type==='long'?`<textarea rows="4" maxlength="1500"${props}></textarea>`:
 `<input type="${type}" maxlength="400"${props}>`;
 return `<label class="${type==='long'?'wide':''}">${label}${optional?' (optional)':''}${control}</label>`;
};
const check=(label,optional=false)=>`<label class="check wide"><input type="checkbox"${optional?'':' required'}><span>${label}</span></label>`;
const sales=field('Preferred sales territory')+field('Languages spoken')+field('Availability for field visits')+
 field('Face-to-face sales experience',['New to sales','Less than 1 year','1–3 years','Over 3 years'])+
 check('I have my own transport for field visits.')+check('I can attend online training via Zoom.')+
 check('I understand this is commission-only work with no fixed salary.')+
 check('I understand that monthly sales targets apply.');
function developer(saas){
 return field('Development experience',['Student or recent graduate','Self-taught or new to professional work','Under 2 years','2–5 years','Over 5 years'])+
 field('Portfolio or project link','url')+field('GitHub profile','url',true)+field('AI tools you use')+
 field('Expected project rate and currency')+field('Hours available per week','number',false,'min="1" max="168"')+
 field('Earliest start date','date')+field('Technical skills')+
 (saas?['Frontend frameworks','Backend technologies','Database experience','Cloud infrastructure','Authentication and APIs','Application security','Tell us about a software project you built.'].map((q,i)=>field(q,i===6?'long':'text')).join(''):'');
}
export function form(r,whatsapp){
 const general=r.slug==='general';
 const specific=general?field('Area of interest')+field('Skills and experience')+field('How would you like to contribute?','long')+field('Portfolio link','url',true):
 (r.slug==='field-sales'?sales:developer(r.slug==='saas-developer'))+field(r.question,'long');
 // Unnamed controls, disabled until the preview handler is installed. Never serialize applicant data.
 return `<section class="application"><div class="eyebrow">${general?'Future opportunities':'Application · '+r.meta}</div>
 <h1>${r.title}</h1><p class="notice"><strong>Local preview only.</strong> Use sample details and a sample PDF. Checking this form won’t send or save an application.</p>
 <form autocomplete="off"><fieldset disabled><legend>Your details</legend>
 <p>All fields are required unless marked optional.</p><div class="fields">
 ${field('Full name')}${field('Email address','email')}${field('WhatsApp number with country code','tel',false,'placeholder="+60 12 345 6789" pattern="[+]?[0-9 ]{7,22}"')}${field('City and state')}${field('Country')}
<div class="resume wide">
 <label for="cv">Upload your resume (CV)</label>
 <div class="drop">
  <svg aria-hidden="true" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V3m-5 5 5-5 5 5M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/></svg>
  <span><strong id="cv-action">Choose PDF</strong> or drag and drop</span>
  <small id="cv-limit">One PDF · Maximum 5 MB · Stays on this device</small>
  <input type="file" id="cv" accept=".pdf,application/pdf" required aria-describedby="cv-limit cv-info cv-error">
 </div>
 <div class="selection"><span id="cv-info" aria-live="polite"></span><button type="button" hidden>Remove</button></div>
 <div id="cv-error" class="error" role="alert"></div>
</div>

 </div></fieldset><fieldset disabled><legend>${general?'Your interests':'About your experience'}</legend>
 <div class="fields">${specific}</div></fieldset>
 <fieldset disabled><legend>Recruitment privacy</legend>
 <p>MyBizDigital will use application details to assess suitability and contact applicants. Keep identity documents, banking details and confidential client data out of your answers. <a class="ask" href="../../privacy-policy.html">Privacy Policy</a></p>
 <p lang="ms">MyBizDigital akan menggunakan maklumat permohonan untuk menilai kesesuaian dan menghubungi pemohon. Jangan sertakan dokumen pengenalan, butiran bank atau maklumat sulit pelanggan.</p>
 <div class="fields">${check('I have read the recruitment privacy information.')}${check('I agree to be contacted about future opportunities.'+(general?'':' (optional)'),!general)}</div></fieldset>
 <button class="pill" type="submit" disabled>Check application →</button>
 <p role="status" tabindex="-1"></p></form>
 <noscript>Enable JavaScript to check the preview.</noscript>
 <p class="help">Questions? ${whatsapp} or email <a class="ask" href="mailto:careers@mybizdigital.my">careers@mybizdigital.my</a>. These links open external apps without your form answers.</p></section>`;
}
