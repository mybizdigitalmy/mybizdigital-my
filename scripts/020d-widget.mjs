// Operator-only adapter. No auto-mount, address input, Hosting rewrite or credential storage.
import {preview} from '../functions/preview-config.mjs';
export function renderStagingProof(element, widget, onProof) {
  if (globalThis.location?.origin !== 'https://' + preview.host ||
      !element || typeof widget?.render !== 'function' || typeof onProof !== 'function')
    throw Error('Staging widget unavailable');
  return widget.render(element, {sitekey:preview.sitekey,action:preview.action,
    appearance:'interaction-only',size:'flexible',callback:onProof,
    'expired-callback':()=>onProof(null),'error-callback':()=>onProof(null)});
}
