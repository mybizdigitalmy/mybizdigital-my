# PHASE1-013 · Phone layout, business rail, galleries and heading motion

Parent 7eee29b81358b53b85305032659f5675dad24958. The static builder retains the source homepage, all five product galleries and their arrow/dot controls.

- At the existing phone breakpoint (up to 767 CSS pixels), the last benefit spans the row and starts at the left edge below Instant NFC Tap. The check marks align with the first text line. Larger benefit layouts are unaffected.
- Twelve original typographic monograms are keyed to the existing names across four identical groups. These are design marks, not official logos or evidence of endorsements. The grey rail uses 36px marks and 16px bold names on phones, 40px and 17px above. Reduced motion allows manual scrolling.
- Product media reserves horizontal gestures for the gallery while permitting page scroll and pinch zoom. A single finger must travel at least 34px horizontally and exceed vertical travel by 20 percent. Touch cancellation, multiple contacts, and gestures beginning on a control do not advance the slide. The homepage clips incidental horizontal overflow.
- The existing entrance script observes main-site headings individually, retaining existing hero and footer motion. Short plain headings use the current character rise. Other titles rise together to retain inline content and wrapping. Reduced-motion preference bypasses the new animation. Demo pages remain independent.
- 72 automated checks passed, including simulated touch and observer events. Chromium was unavailable. Verify on a phone, tablet and desktop before release. Check both directions, vertical scroll from a product, the transition from 767 to 768px, heading legibility, and the moving brand rail.
- No deployment or newsletter activation. The owner-only offline review mockup remains excluded from the Hosting output.
