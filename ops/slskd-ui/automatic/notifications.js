/* Standalone policy for upstream React-Toastify markup; no bundle patch needed. */
(() => {
  'use strict';
  if (window.__slskdNotificationPolicy) return;
  window.__slskdNotificationPolicy = true;

  const lifetime = 4000;
  const cooldown = 10000;
  const recent = new Map();
  const tracked = new WeakMap();
  let current;

  const style = document.createElement('style');
  style.textContent = `
    .Toastify__toast[data-slskd-toast-hidden="true"] {
      visibility: hidden !important;
      position: absolute !important;
      pointer-events: none !important;
    }
  `;
  document.head.append(style);

  const dismiss = (node) => {
    const state = tracked.get(node);
    if (!state || state.closed) return;
    state.closed = true;
    clearTimeout(state.timer);
    node.removeAttribute('data-slskd-toast-visible');
    node.setAttribute('data-slskd-toast-hidden', 'true');
    // Let React remove its own node after the exit animation.
    const close = node.querySelector('.Toastify__close-button');
    (close || node).click();
    if (current === node) current = undefined;
  };

  const inspect = (node) => {
    const body = node.querySelector('.Toastify__toast-body') || node;
    const content = body.cloneNode(true);
    content.querySelectorAll('.Toastify__close-button, .Toastify__progress-bar, .Toastify__progress-bar--wrp')
      .forEach((child) => child.remove());
    const type = [...node.classList].find((name) =>
      /^Toastify__toast--(error|warning|info|success|default)$/.test(name));
    const key = `${type}:${content.textContent.trim()}`;
    const previous = tracked.get(node);
    if (previous?.key === key || previous?.closed) return;
    if (previous) clearTimeout(previous.timer);
    tracked.set(node, { key, closed: false });

    const now = Date.now();
    for (const [message, timestamp] of recent) {
      if (now - timestamp >= cooldown) recent.delete(message);
    }
    if (recent.has(key)) {
      dismiss(node);
      return;
    }
    if (recent.size >= 100) recent.delete(recent.keys().next().value);
    recent.set(key, now);
    if (current && current !== node) dismiss(current);
    current = node;
    node.removeAttribute('data-slskd-toast-hidden');
    node.setAttribute('data-slskd-toast-visible', 'true');
    tracked.get(node).timer = setTimeout(() => dismiss(node), lifetime);
  };

  const scan = () => {
    document.querySelectorAll('.Toastify__toast').forEach(inspect);
    if (current && !current.isConnected) {
      clearTimeout(tracked.get(current)?.timer);
      current = undefined;
    }
  };
  const start = () => {
    new MutationObserver(scan).observe(document.body, {
      childList: true,
      characterData: true,
      subtree: true,
    });
    scan();
  };
  if (document.body) start();
  else document.addEventListener('DOMContentLoaded', start, { once: true });
})();

// Policy revision 3: maintained separately from the installed upstream UI.
