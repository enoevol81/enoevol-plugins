/* Design Steward page measurements. Read-only: changes nothing on the page.
 * Defines window.__DS_MEASURE__(options) and returns plain JSON.
 *   options.targets: CSS selectors to report in detail
 *   options.limit:   max entries per list (default 20)
 * A clean result means these checks found nothing, not that the page is correct. */
window.__DS_MEASURE__ = function (options) {
  'use strict';
  options = options || {};
  var limit = options.limit || 20;
  var canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  var ctx = canvas.getContext('2d', { willReadFrequently: true });

  // Any CSS color (oklch included) to [r, g, b, alpha 0-1], via the browser itself.
  function rgba(color) {
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = 'rgba(0,0,0,0)';
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, 1, 1);
    var d = ctx.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  }
  function over(top, base) {
    return [0, 1, 2].map(function (i) { return top[i] * top[3] + base[i] * (1 - top[3]); }).concat(1);
  }
  function luminance(c) {
    var v = c.slice(0, 3).map(function (x) {
      x /= 255;
      return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function parentOf(n) { return n.parentElement || (n.getRootNode() && n.getRootNode().host) || null; }
  function skip(n) { return !!(n.closest && n.closest('[id^="__critic__"]')); }
  function visible(n) {
    var r = n.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    return n.checkVisibility ? n.checkVisibility({ opacityProperty: true, visibilityProperty: true })
      : getComputedStyle(n).visibility !== 'hidden';
  }
  function name(n) {
    if (n.id) return '#' + CSS.escape(n.id);
    var out = [];
    for (var c = n; c && c.nodeType === 1 && c.tagName !== 'BODY' && out.length < 4; c = c.parentElement) {
      if (c.id) { out.unshift('#' + CSS.escape(c.id)); break; }
      var same = c.parentElement ? Array.from(c.parentElement.children).filter(function (x) { return x.tagName === c.tagName; }) : [];
      out.unshift(c.tagName.toLowerCase() + (same.length > 1 ? ':nth-of-type(' + (same.indexOf(c) + 1) + ')' : ''));
    }
    return out.join(' > ');
  }
  function snippet(n) { return (n.innerText || n.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 60); }

  // null contrast = cannot be measured (image, gradient, filter, blend or opacity involved).
  function contrast(n) {
    var layers = [], cs = getComputedStyle(n), fg = rgba(cs.color);
    if (cs.webkitTextFillColor && cs.webkitTextFillColor !== cs.color) fg = rgba(cs.webkitTextFillColor);
    for (var c = n; c; c = parentOf(c)) {
      var s = getComputedStyle(c);
      if (s.backgroundImage !== 'none' || s.filter !== 'none' || s.mixBlendMode !== 'normal' || +s.opacity < 1) return null;
      var bg = rgba(s.backgroundColor);
      if (bg[3] > 0) layers.push(bg);
      if (bg[3] >= 0.999) break;
      // A positioned box may sit over something other than its ancestors.
      if (s.position === 'fixed' || s.position === 'absolute') return null;
    }
    var base = [255, 255, 255, 1];
    if (!layers.length || layers[layers.length - 1][3] < 0.999) {
      if (getComputedStyle(document.documentElement).colorScheme.indexOf('dark') >= 0) return null;
    }
    while (layers.length) base = over(layers.pop(), base);
    var a = luminance(over(fg, base)), b = luminance(base);
    return Math.round((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05) * 100) / 100;
  }

  var all = Array.from(document.body.querySelectorAll('*')).filter(function (n) { return !skip(n) && visible(n); });
  var width = document.documentElement.clientWidth;
  var lists = { overflow: [], lowContrast: [], smallTargets: [], clippedText: [], images: [], unlabeled: [] };
  var unmeasured = 0;

  // An element past the edge only matters if no ancestor scrolls or clips it.
  function contained(n) {
    for (var c = n.parentElement; c && c !== document.body; c = c.parentElement) {
      if (getComputedStyle(c).overflowX !== 'visible') return true;
    }
    return false;
  }

  all.forEach(function (n) {
    var r = n.getBoundingClientRect(), s = getComputedStyle(n);
    if (r.right > width + 1 && s.position !== 'fixed' && !contained(n)) {
      lists.overflow.push({ element: name(n), pastEdgePx: Math.round(r.right - width) });
    }
    var hasText = Array.from(n.childNodes).some(function (c) { return c.nodeType === 3 && c.textContent.trim(); });
    if (hasText && !n.matches(':disabled, [aria-disabled="true"], option')) {
      var ratio = contrast(n), size = parseFloat(s.fontSize);
      var need = size >= 24 || (size >= 18.66 && parseInt(s.fontWeight, 10) >= 700) ? 3 : 4.5;
      if (ratio === null) unmeasured++;
      else if (ratio < need) lists.lowContrast.push({ element: name(n), text: snippet(n), ratio: ratio, required: need });
      if ((s.overflowX === 'hidden' || s.overflowX === 'clip') && n.scrollWidth > n.clientWidth + 1) {
        lists.clippedText.push({ element: name(n), text: snippet(n), ellipsis: s.textOverflow === 'ellipsis' });
      }
    }
    if (n.matches('a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [role=link], [role=checkbox], [role=switch], [role=tab]')) {
      // Links inside a sentence are exempt from the size rule; so are inputs with a clickable label.
      var inSentence = n.tagName === 'A' && s.display === 'inline' && n.parentElement && snippet(n.parentElement) !== snippet(n);
      if (!inSentence && !(n.labels && n.labels.length) && (r.width < 24 || r.height < 24)) {
        lists.smallTargets.push({ element: name(n), text: snippet(n), width: Math.round(r.width), height: Math.round(r.height) });
      }
      var label = snippet(n) || n.getAttribute('aria-label') || n.getAttribute('aria-labelledby') || n.title ||
        (n.labels && n.labels.length) || (n.tagName === 'INPUT' && /^(submit|reset|button)$/.test(n.type)) ||
        n.alt || n.querySelector('img[alt]:not([alt=""]), svg title, svg[aria-label], [aria-label]');
      if (!label) lists.unlabeled.push({ element: name(n) });
    }
    if (n.tagName === 'IMG') {
      var broken = n.complete && !n.naturalWidth;
      if (broken || !n.hasAttribute('alt')) lists.images.push({ element: name(n), problem: broken ? 'did not load' : 'no alt attribute' });
    }
  });

  var result = {
    url: location.href,
    viewport: { width: innerWidth, height: innerHeight, scale: devicePixelRatio },
    pageScrollsSideways: document.documentElement.scrollWidth > width + 1,
    counts: {}, contrastNotMeasurable: unmeasured
  };
  Object.keys(lists).forEach(function (k) { result.counts[k] = lists[k].length; result[k] = lists[k].slice(0, limit); });

  result.targets = (options.targets || []).map(function (selector) {
    var found;
    try { found = document.querySelectorAll(selector); } catch (e) { return { selector: selector, error: 'invalid selector' }; }
    if (found.length !== 1) return { selector: selector, matches: found.length };
    var n = found[0], r = n.getBoundingClientRect(), s = getComputedStyle(n), style = {};
    ['display', 'color', 'background-color', 'font-family', 'font-size', 'font-weight', 'line-height', 'letter-spacing',
      'text-align', 'padding', 'margin', 'gap', 'border', 'border-radius', 'box-shadow', 'opacity'].forEach(function (p) {
      style[p] = s.getPropertyValue(p);
    });
    return { selector: selector, matches: 1, visible: visible(n), text: snippet(n), contrast: contrast(n),
      box: { x: Math.round(r.x), y: Math.round(r.y + scrollY), width: Math.round(r.width), height: Math.round(r.height) }, style: style };
  });
  return result;
};
