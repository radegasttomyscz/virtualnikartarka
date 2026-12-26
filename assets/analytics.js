(() => {
  const measurementId = 'G-D1CFYHSG59';
  const preferenceKey = 'vk_analytics_consent';
  const consentDays = 180;
  const disableKey = 'ga-disable-' + measurementId;
  const settingsPage = location.pathname === '/cookies.html';
  const denied = {
    analytics_storage: 'denied',
    ad_storage: 'denied',
    ad_user_data: 'denied',
    ad_personalization: 'denied'
  };
  let tracking = false;
  let tagAdded = false;
  let previousFocus;

  function readPreference() {
    try {
      const preference = JSON.parse(localStorage.getItem(preferenceKey));
      if (preference?.until > Date.now() && typeof preference.allowed === 'boolean') {
        return preference.allowed;
      }
    } catch {}
    return null;
  }

  function publicPageLocation() {
    const current = new URL(location.href);
    const page = new URL(current.pathname, current.origin);
    for (const key of ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term']) {
      const value = current.searchParams.get(key);
      if (value && /^[a-z0-9_-]{1,60}$/i.test(value)) page.searchParams.set(key, value);
    }
    return page.href;
  }

  function referrerOrigin() {
    try {
      const referrer = new URL(document.referrer);
      return /^https?:$/.test(referrer.protocol) ? referrer.origin + '/' : '';
    } catch {
      return '';
    }
  }

  function gtag() {
    window.dataLayer.push(arguments);
  }

  function enableTracking() {
    if (settingsPage || tracking) return;
    tracking = true;
    window[disableKey] = false;
    window.dataLayer = window.dataLayer || [];
    if (!tagAdded) {
      gtag('consent', 'default', denied);
      gtag('consent', 'update', { ...denied, analytics_storage: 'granted' });
      gtag('js', new Date());
      gtag('config', measurementId, {
        page_location: publicPageLocation(),
        page_referrer: referrerOrigin(),
        allow_google_signals: false,
        allow_ad_personalization_signals: false,
        cookie_expires: consentDays * 86400,
        cookie_update: false
      });

      const tag = document.createElement('script');
      tag.async = true;
      tag.referrerPolicy = 'no-referrer';
      tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + measurementId;
      document.head.append(tag);
      tagAdded = true;
      return;
    }

    gtag('event', 'page_view');
  }

  function disableTracking() {
    tracking = false;
    window[disableKey] = true;
    const names = ['_ga', '_ga_' + measurementId.slice(2)];
    for (const name of names) {
      document.cookie = name + '=; Max-Age=0; Path=/; Secure; SameSite=Lax';
      document.cookie = name + '=; Max-Age=0; Path=/; Domain=virtualnikartarka.cz; Secure; SameSite=Lax';
    }
  }

  const banner = document.createElement('section');
  banner.className = 'vk-analytics-consent';
  banner.hidden = true;
  banner.setAttribute('aria-labelledby', 'vk-analytics-title');
  banner.innerHTML = [
    '<div>',
    '  <h2 id="vk-analytics-title" tabindex="-1">Měření návštěvnosti</h2>',
    '  <p>S tvým souhlasem použijeme Google Analytics, abychom zjistili, odkud lidé přicházejí a které stránky využívají. Volbu můžeš změnit v <a href="/cookies.html">nastavení cookies</a>.</p>',
    '  <p role="status" data-consent-status></p>',
    '</div>',
    '<div class="vk-analytics-actions">',
    '  <button type="button" class="btn btn-ghost" data-consent-choice="no">Odmítnout</button>',
    '  <button type="button" class="btn btn-ghost" data-consent-choice="yes">Povolit analytiku</button>',
    '</div>'
  ].join('');
  document.body.append(banner);

  function showSettings(trigger) {
    previousFocus = trigger;
    banner.hidden = false;
    if (trigger) banner.querySelector('h2').focus();
  }

  function applyPreference(allowed) {
    if (allowed === true) enableTracking();
    if (allowed === false) disableTracking();
  }

  const initialPreference = readPreference();
  if (initialPreference === null) showSettings();
  else applyPreference(initialPreference);

  document.querySelectorAll('[data-analytics-settings]').forEach((button) => {
    button.hidden = false;
    button.addEventListener('click', () => showSettings(button));
  });

  banner.addEventListener('click', (event) => {
    const choice = event.target.closest('[data-consent-choice]');
    if (!choice) return;
    const allowed = choice.dataset.consentChoice === 'yes';
    try {
      localStorage.setItem(preferenceKey, JSON.stringify({
        allowed,
        until: Date.now() + consentDays * 86400 * 1000
      }));
    } catch {
      banner.querySelector('[data-consent-status]').textContent = 'Volbu se nepodařilo uložit. Měření zůstává vypnuté.';
      disableTracking();
      return;
    }
    applyPreference(allowed);
    banner.hidden = true;
    previousFocus?.focus();
  });

  window.addEventListener('storage', (event) => {
    if (event.key !== preferenceKey && event.key !== null) return;
    const allowed = readPreference();
    if (allowed === null) {
      disableTracking();
      showSettings();
      return;
    }
    applyPreference(allowed);
    banner.hidden = true;
  });

  if (location.pathname === '/tarot-ano-ne.html') {
    document.addEventListener('click', (event) => {
      if (tracking && event.target.closest('a[data-paid-handoff]')) {
        gtag('event', 'paid_reading_click');
      }
    });
  }
})();
