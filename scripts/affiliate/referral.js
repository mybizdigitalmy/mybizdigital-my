// Only used by the local preview builder. Never persist a code or credit an order.
const previewReferral = (() => {
  const refs = new URLSearchParams(location.search).getAll('ref');
  if (!refs.length || !document.querySelector('#products')) return null;
  const valid = refs.length === 1 && refs[0] === 'MBD-A0001';
  const panel = document.createElement('div');
  panel.className = 'ref-preview';
  panel.innerHTML = '<strong></strong><a href="affiliate/index.html#referral">Exit preview</a>';
  panel.querySelector('strong').textContent = valid ?
    'Referral preview · MBD-A0001 · Product enquiries stay here.' :
    'Invalid sample code · No referral applied. Product enquiries stay here.';
  document.querySelector('#products').prepend(panel);
  const dialog = document.createElement('dialog');
  dialog.className = 'ref-draft';
  dialog.setAttribute('aria-labelledby','ref-title');
  dialog.innerHTML = '<strong id="ref-title">WhatsApp enquiry preview</strong><p></p><small>No message sent. No referral or commission recorded.</small><button type="button">Close preview</button>';
  document.body.append(dialog);
  dialog.querySelector('button').onclick = () => dialog.close();
  dialog.addEventListener('keydown',event=>event.stopPropagation());
  return message => {
    dialog.querySelector('p').textContent = message + (valid ? '\n\nReferral code: MBD-A0001' : '');
    dialog.showModal();
  };
})();
