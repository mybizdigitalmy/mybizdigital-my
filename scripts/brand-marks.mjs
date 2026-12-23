// Original illustrative symbols. The adjoining business name supplies the accessible text.
const shapes = {
 KH:'<path fill="currentColor" d="M15 2h14v13h13v14H29v13H15V29H2V15h13Z"/><path class="cut" d="M22 31C8 21 18 13 22 19c5-6 14 2 0 12Z"/>',
 UC:'<g fill="none" stroke="currentColor" stroke-width="3.4"><circle cx="10" cy="33" r="6"/><circle cx="32" cy="33" r="6"/></g><path fill="currentColor" d="M13 29 37 2q1 7-4 12L16 32Zm17 2L10 14Q5 10 6 3l27 25Z"/><circle class="cut" cx="22" cy="21" r="1.5"/>',
 KI:'<path fill="currentColor" d="M2 20h40q-3 15-20 15T2 20m11 17h18v3H13Z"/><path stroke="currentColor" stroke-width="2.5" fill="none" stroke-linecap="round" d="M12 16C6 10 17 10 12 5m9 10c-6-5 6-7 1-13m8 16L41 6m-6 11 7-5"/>',
 AR:'<g transform="rotate(36 22 22)"><ellipse cx="22" cy="22" rx="14" ry="21" fill="currentColor"/><path class="cut" d="M20 1c18 15-11 26 4 42C2 29 35 15 20 1"/></g>',
 KS:'<path fill="currentColor" d="M6 6Q11 0 22 5Q38-2 40 12c1 8-4 29-10 29-4 0-3-16-8-16s-4 16-8 16C8 41-2 14 6 6"/><path class="cut" d="M10 15q12 7 24 0-11 14-24 0"/>',
 BB:'<g fill="currentColor"><path d="M3 21h30v3q11-2 8 6-2 5-11 4-5 5-12 5Q3 38 3 21M6 40h28v2H6Z" fill-rule="evenodd"/><circle cx="18" cy="6" r="5"/><circle cx="12" cy="11" r="5"/><circle cx="24" cy="11" r="5"/><circle cx="18" cy="15" r="5"/></g><circle class="cut" cx="18" cy="11" r="3"/><path class="cut" d="M33 27h5q1 4-6 4Z"/>',
 PC:'<path fill="currentColor" d="M3 16h38v4H3zm2 6h34q-2 10-13 13l7 5H11l7-5Q7 32 5 22m14-8L33 2q6-2 5 5L27 14Z"/><path class="cut" d="M20 23h4v3h3v3h-3v3h-4v-3h-3v-3h3z"/>',
 G:'<path fill="currentColor" d="M22 32Q9 19 22 1q13 18 0 31M20 36Q2 32 2 12q15 6 18 24m4 0q3-18 18-24 0 20-18 24M2 32q12 3 20 8 8-5 20-8-20 19-40 0"/>',
 FC:'<g transform="rotate(-32 22 22)" fill="currentColor"><rect x="1" y="16" width="4" height="12" rx="2"/><rect x="7" y="10" width="6" height="24" rx="2"/><rect x="15" y="19" width="14" height="6"/><rect x="31" y="10" width="6" height="24" rx="2"/><rect x="39" y="16" width="4" height="12" rx="2"/></g>',
 HP:'<g fill="currentColor"><ellipse cx="6" cy="18" rx="4.5" ry="6"/><ellipse cx="16" cy="10" rx="5" ry="7"/><ellipse cx="28" cy="10" rx="5" ry="7"/><ellipse cx="38" cy="18" rx="4.5" ry="6"/><path d="M22 20c7 0 19 15 11 19-5 3-7-1-11-1s-7 4-11 1c-8-4 4-19 11-19"/></g><path class="cut" d="M22 35q-10-7-4-8 2-1 4 1 2-2 4-1 6 1-4 8"/>',
 FB:'<path fill="currentColor" d="M2 17h40v5H2zm3 7h34l-4 16H9Zm15-9Q6 16 5 5q14-1 15 10m3 0Q24 0 39 2q-1 13-16 13"/><path class="cut" d="M13 27h3v10h-3zm8 0h3v10h-3zm8 0h3v10h-3z"/>',
 PP:'<path fill="currentColor" d="m2 12 20-10 20 10-20 10Zm0 10 6-3 14 7 14-7 6 3-20 10Zm0 10 6-3 14 7 14-7 6 3-20 10Z"/>'
};
export function markSvg(code){
 if(!shapes[code])throw Error('Unknown slider symbol');
 return `<svg aria-hidden="true" width="40" height="40" viewBox="0 0 44 44">${shapes[code]}</svg>`;
}
