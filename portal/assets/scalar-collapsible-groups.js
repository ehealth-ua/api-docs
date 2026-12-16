/*
 * scalar-collapsible-groups.js
 * ----------------------------------------------------------------------------
 * Turns Scalar's x-tagGroups headers into collapsible dropdowns, giving a real
 * 3-tier sidebar tree:  Group ▸ Tag ▸ operations.
 *
 * WHY: Scalar standalone renders an x-tagGroups header as a STATIC <div> (the
 * sidebar therefore caps at 2 collapsible tiers), and ignores OpenAPI 3.2
 * tags[].parent. This script makes the group header clickable.
 *
 * SPEC-AGNOSTIC: it keys off Scalar's sidebar DOM structure (the
 * `sidebar-section` group <li> and its `group/button` header), NOT off any tag
 * names — so it works unchanged for any spec that uses x-tagGroups. Just load
 * it once, after Scalar.createApiReference(...).
 *
 * USAGE:
 *   <script src="scalar.standalone.js"></script>
 *   <script>Scalar.createApiReference('#app', { content: spec });</script>
 *   <script src="scalar-collapsible-groups.js"></script>
 *   // optional config BEFORE this script:
 *   // window.ScalarCollapsibleGroups = { indent: 12, duration: 240, easing: 'ease', start: 'expanded' };
 *
 * CAVEAT: depends on Scalar's internal sidebar class names. A major Scalar
 * upgrade could rename them; if collapsing stops working, re-check the two
 * selectors in CONFIG below.
 */
(function (opts) {
  opts = opts || {};
  var INDENT   = opts.indent   != null ? opts.indent   : 12;          // 2nd-level indent (px)
  var DURATION = opts.duration != null ? opts.duration : 240;         // open/close (ms)
  var EASING   = opts.easing   || 'ease';
  var COLLAPSED_BY_DEFAULT = opts.start === 'collapsed';

  // The only Scalar-internal coupling lives here.
  var SECTION = 'li[class*="sidebar-section"]';      // a tag-group container
  var HEADER  = '[class*="group/button"]';           // its header row

  // --- styles (injected once) ---------------------------------------------
  var style = document.createElement('style');
  style.textContent = [
    '.group\\/button[data-eh-toggle]{cursor:pointer;user-select:none;}',
    '.group\\/button[data-eh-toggle]::before{content:"";display:inline-block;width:0;height:0;',
    'margin-right:7px;border-left:5px solid currentColor;border-top:4px solid transparent;',
    'border-bottom:4px solid transparent;transition:transform .22s ease;transform:rotate(90deg);',
    'opacity:.7;flex:none;align-self:center;}',
    'li[data-eh-collapsed] > .group\\/button[data-eh-toggle]::before{transform:rotate(0deg);}',
    // The tag <ul> is a flex item (height recomputed from content); make it a
    // block so its block child .eh-inner can honor an animated height. INDENT
    // is the 2nd-level (tag) indent.
    // flex:0 0 auto is essential: these lists are flex items of the scrolling
    // sidebar column, and min-height:0 (needed for the collapse animation) would
    // otherwise let the column SHRINK them when it overflows — clipping content
    // instead of scrolling. Pinning the basis keeps natural height so the
    // sidebar scrolls normally.
    SECTION + ' > ul{padding-left:' + INDENT + 'px;overflow:hidden;min-height:0;display:block !important;flex:0 0 auto;}',
    '.eh-inner{display:flex;flex-direction:column;gap:1px;overflow:hidden;}',
  ].join('');
  document.head.appendChild(style);

  // --- wiring --------------------------------------------------------------
  function wire(sec) {
    var header = sec.querySelector(':scope > ' + HEADER);
    var list   = sec.querySelector(':scope > ul');
    if (!header || !list || header.dataset.ehToggle) return;          // already wired
    header.dataset.ehToggle = '1';

    // Move the tag rows into a plain block wrapper we can size freely.
    var inner = document.createElement('div');
    inner.className = 'eh-inner';
    while (list.firstChild) inner.appendChild(list.firstChild);
    list.appendChild(inner);

    if (COLLAPSED_BY_DEFAULT) { sec.setAttribute('data-eh-collapsed', ''); inner.style.height = '0px'; }

    var anim = null;
    header.addEventListener('click', function (e) {
      e.preventDefault(); e.stopPropagation();
      var collapsing = !sec.hasAttribute('data-eh-collapsed');
      var full = inner.scrollHeight + 'px';
      if (anim) anim.cancel();
      if (collapsing) {
        sec.setAttribute('data-eh-collapsed', '');
        inner.style.height = '0px';                                   // resting state
        anim = inner.animate(
          [{ height: full, opacity: 1 }, { height: '0px', opacity: 0 }],
          { duration: DURATION, easing: EASING, fill: 'forwards' });
      } else {
        sec.removeAttribute('data-eh-collapsed');
        inner.style.height = 'auto';                                  // resting state
        anim = inner.animate(
          [{ height: '0px', opacity: 0 }, { height: full, opacity: 1 }],
          { duration: DURATION, easing: EASING, fill: 'forwards' });
        anim.onfinish = function () { anim.cancel(); anim = null; };
      }
    });
  }

  function enhance() {
    var sections = document.querySelectorAll(SECTION);
    for (var i = 0; i < sections.length; i++) wire(sections[i]);
  }

  // Scalar mounts async and re-renders; observe and re-apply.
  new MutationObserver(enhance).observe(document.body, { childList: true, subtree: true });
  setTimeout(enhance, 1000);
})(window.ScalarCollapsibleGroups);
