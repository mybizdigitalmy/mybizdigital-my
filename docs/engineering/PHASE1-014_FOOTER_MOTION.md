# PHASE1-014 · Footer entrance

Parent bbf238ae645d86d018b170a803ef18dc3fec8682. Only assets/page-entrance.js changes in the local preview compared with 013. All nine main pages share the script.

Existing heading effects trigger per element. The newsletter and its consent/status region move as one group. The brand, contact link, individual social icons, navigation items, copyright and back-to-top link rise into view once each. The black background, form semantics, link hover behaviour and markup remain unchanged. Keyboard focus bypasses or cancels motion on controls. Reduced motion and missing IntersectionObserver leave content visible.

75 Node tests passed including simulated visibility, focus and motion preferences. Actual browser visual QA remains open because local Chromium was unavailable. No new pages, email delivery, deployment, billing or infrastructure changes. Prioritize Blog, Careers and Affiliate Program decisions before newsletter activation.
