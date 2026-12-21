// Serialized into the existing product gallery closure by the Phase 1 builder.
export function bindGallerySwipe(media, advance) {
  let contact = null;
  media.addEventListener('touchstart', event => {
    contact = null;
    if (event.touches.length !== 1 || event.target.closest('button')) return;
    const {identifier, clientX, clientY} = event.touches[0];
    contact = {identifier, clientX, clientY, axis:null};
  }, {passive:true});
  media.addEventListener('touchmove', event => {
    if (!contact) return;
    const point = event.touches[0];
    if (event.touches.length !== 1 || point.identifier !== contact.identifier) {
      contact = null;
      return;
    }
    const x = Math.abs(point.clientX - contact.clientX);
    const y = Math.abs(point.clientY - contact.clientY);
    if (!contact.axis && Math.max(x,y) >= 8) contact.axis = x > y * 1.2 ? 'x' : 'y';
    if (contact.axis === 'x' && event.cancelable) event.preventDefault();
  }, {passive:false});
  media.addEventListener('touchcancel', () => { contact = null; }, {passive:true});
  media.addEventListener('touchend', event => {
    const start = contact;
    contact = null;
    const end = event.changedTouches[0];
    if (!start || start.axis === 'y' || !end || end.identifier !== start.identifier || event.touches.length) return;
    const dx = end.clientX - start.clientX;
    const dy = end.clientY - start.clientY;
    if (Math.abs(dx) < 34 || Math.abs(dx) <= Math.abs(dy) * 1.2) return;
    if (event.cancelable) event.preventDefault();
    advance(dx < 0 ? 1 : -1);
  }, {passive:false});
}
