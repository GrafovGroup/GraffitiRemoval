/* Local implementation of the preserved interface. No network or storage. */
(() => {
  'use strict';
  const fr = document.documentElement.lang.startsWith('fr');
  const choose = (english, french) => fr ? french : english;
  const node = (tag, className, text) => {
    const element = document.createElement(tag);
    element.className = className;
    if (text) element.textContent = text;
    return element;
  };
  function link(href, classes, text) {
    const a = node('a', classes, text);
    a.href = href;
    return a;
  }
  function toggleClasses(element, enable, names) {
    for (const name of names.split(' ')) element.classList.toggle(name, enable);
  }

  function dropdown(source, index) {
    const heading = [
      choose('Removal Methods', "Méthodes d'enlèvement"),
      choose('Property Sectors', 'Secteurs'),
      choose('Service Areas', 'Zones de service')
    ][index];
    const intro = [
      choose('Pressure washing, chemical, laser, sandblasting and more — rated for Canadian conditions.',
        'Lavage à pression, chimique, laser, sablage et plus — évalués pour les conditions canadiennes.'),
      choose('Commercial, municipal, residential, transit, heritage and retail properties.',
        'Propriétés commerciales, municipales, résidentielles, de transport et patrimoniales.'),
      choose("We serve cities from Victoria to St. John's.", "Entrepreneurs vérifiés de Victoria à St. John's.")
    ][index];
    const outer = node('div', 'hidden lg:block absolute left-0 right-0 top-full bg-white border-t border-slate-200 shadow-lg');
    outer.id = 'header-dropdown';
    const inner = node('div', 'mx-auto max-w-7xl px-6 md:px-10 py-8');
    const columns = node('div', 'grid grid-cols-12 gap-8');
    const sidebar = node('div', 'col-span-3');
    sidebar.append(node('h3', 'text-slate-900 font-bold text-sm mb-2', heading),
      node('p', 'text-slate-500 text-sm leading-relaxed', intro));
    const links = node('div', 'col-span-9 grid grid-cols-2 md:grid-cols-3 ' +
      (index < 2 ? 'gap-x-6 gap-y-1' : 'lg:grid-cols-4 gap-x-6 gap-y-4 max-h-[380px] overflow-y-auto'));
    if (index < 2) {
      for (const item of (index === 0 ? source.products : source.industries)) {
        const a = link(item.href, 'group flex items-center justify-between py-2.5 border-b border-slate-100 text-slate-700 hover:text-emerald-600 text-sm font-medium transition-colors', item.name);
        a.append(node('span', 'text-emerald-500 opacity-0 group-hover:opacity-100 transition-opacity', '→'));
        links.append(a);
      }
    } else {
      for (const group of source.citiesByProvince) {
        const block = node('div', '');
        const list = node('ul', 'space-y-1.5');
        for (const city of group.cities.slice(0, 8)) {
          const li = node('li', '');
          li.append(link(city.href, 'text-sm text-slate-600 hover:text-emerald-600 transition-colors', city.name));
          list.append(li);
        }
        block.append(node('span', 'text-slate-400 text-xs font-semibold uppercase tracking-wide block mb-2', group.province), list);
        links.append(block);
      }
    }
    columns.append(sidebar, links);
    inner.append(columns);
    outer.append(inner);
    return outer;
  }

  function navigation(header) {
    const source = JSON.parse(document.getElementById('nav-menu').textContent);
    const row = header.firstElementChild.firstElementChild;
    const [brand, nav, actions, toggle] = row.children;
    const mobile = header.lastElementChild;
    const phone = brand.querySelector('a[href^="tel"]');
    const quote = actions.lastElementChild;
    const controls = [...nav.querySelectorAll('button[aria-controls]')];
    let active = -1, timeout;
    const panels = controls.map((button, index) => {
      button.parentElement.addEventListener('mouseenter', () => show(index));
      button.addEventListener('click', () => show(active === index ? -1 : index));
      const panel = dropdown(source, index);
      panel.addEventListener('mouseenter', () => clearTimeout(timeout));
      panel.addEventListener('mouseleave', leave);
      return panel;
    });
    function leave() {
      clearTimeout(timeout);
      timeout = setTimeout(() => show(-1), 120);
    }
    function show(index) {
      clearTimeout(timeout);
      if (active === index) return;
      if (active !== -1) panels[active].remove();
      active = index;
      controls.forEach((button, i) => {
        button.setAttribute('aria-expanded', String(index === i));
        button.querySelector('svg').classList.toggle('rotate-180', index === i);
      });
      if (index !== -1) {
        mobile.before(panels[index]);
        panels[index].querySelector('.overflow-y-auto')?.scrollTo(0, 0);
      }
    }
    nav.addEventListener('mouseleave', leave);
    header.addEventListener('focusout', event => {
      if (!header.contains(event.relatedTarget)) show(-1);
    });
    function mobileOpen(open) {
      document.body.style.overflow = open ? 'hidden' : '';
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
      const [top, middle, bottom] = toggle.children;
      toggleClasses(top, open, 'rotate-45 translate-y-[3px]');
      toggleClasses(middle, open, 'opacity-0');
      toggleClasses(bottom, open, '-rotate-45 -translate-y-[5px]');
      toggleClasses(mobile, open, 'opacity-100 pointer-events-auto');
      toggleClasses(mobile, !open, 'opacity-0 pointer-events-none');
      mobile.inert = !open;
    }
    mobile.inert = true;
    toggle.addEventListener('click', () => mobileOpen(mobile.inert));
    mobile.addEventListener('click', e => {
      if (e.target.closest('a')) mobileOpen(false);
    });
    window.addEventListener('resize', () => {
      if (!mobile.inert && !toggle.offsetWidth) mobileOpen(false);
      if (active !== -1 && !nav.offsetWidth) show(-1);
    });
    document.addEventListener('keydown', e => {
      if (e.key !== 'Escape') return;
      if (active !== -1) {
        const button = controls[active];
        show(-1);
        button.focus();
      }
      if (!mobile.inert) {
        mobileOpen(false);
        toggle.focus();
      }
    });

    const dock = node('div', 'fixed bottom-0 left-0 right-0 z-40 lg:hidden');
    const bar = node('div', 'bg-slate-900 border-t border-emerald-500/30 px-4 py-3');
    const buttons = node('div', 'flex gap-3 max-w-lg mx-auto');
    const call = link(phone.getAttribute('href'), 'flex-1 inline-flex items-center justify-center py-3 border border-white/20 rounded-lg text-white text-sm font-semibold transition-all active:scale-95', choose('Call Now', 'Appeler'));
    const ask = link(quote.getAttribute('href'), 'flex-1 inline-flex items-center justify-center gap-2 py-3 bg-emerald-500 rounded-lg text-white text-sm font-semibold transition-all active:scale-95', choose('Free Quote', 'Soumission'));
    ask.append(node('span', '', '→'));
    buttons.append(call, ask);
    bar.append(buttons);
    dock.append(bar);

    let scrolled = false;
    const brandText = brand.querySelector('.font-bold');
    const light = row.querySelectorAll('.text-white');
    function update() {
      if ((scrollY > 40) !== scrolled) {
        scrolled = !scrolled;
        toggleClasses(header, scrolled, 'bg-white/95 backdrop-blur-md shadow-sm');
        toggleClasses(header, !scrolled, 'bg-transparent');
        for (const element of light) {
          toggleClasses(element, scrolled, 'text-slate-700');
          toggleClasses(element, !scrolled, 'text-white');
        }
        toggleClasses(brandText.firstElementChild, scrolled, 'text-slate-800 group-hover:text-slate-900');
        toggleClasses(brandText.firstElementChild, !scrolled, 'text-white/90 group-hover:text-white');
        toggleClasses(brandText.lastElementChild, scrolled, 'text-slate-500 group-hover:text-slate-700');
        toggleClasses(brandText.lastElementChild, !scrolled, 'text-white/60 group-hover:text-white/80');
      }
      if (scrollY > 500 && !dock.isConnected) document.body.append(dock);
      if (scrollY <= 500 && dock.isConnected) dock.remove();
    }
    window.addEventListener('scroll', update, {passive: true});
    update();
  }

  function accordion(button) {
    const group = button.parentElement.parentElement;
    const select = (control, expanded) => {
      const [question, plus] = control.children;
      const answer = control.nextElementSibling;
      control.setAttribute('aria-expanded', String(expanded));
      toggleClasses(question, expanded, 'text-emerald-600');
      toggleClasses(question, !expanded, 'text-[var(--ink)] group-hover:text-emerald-600');
      toggleClasses(plus, expanded, 'rotate-45 text-emerald-500');
      toggleClasses(plus, !expanded, 'text-slate-300');
      toggleClasses(answer, expanded, 'grid-rows-[1fr] pb-6');
      toggleClasses(answer, !expanded, 'grid-rows-[0fr]');
      answer.inert = !expanded;
    };
    button.nextElementSibling.inert = button.getAttribute('aria-expanded') !== 'true';
    button.addEventListener('click', () => {
      const expand = button.getAttribute('aria-expanded') !== 'true';
      for (const control of group.querySelectorAll('button[aria-expanded]')) {
        select(control, control === button && expand);
      }
    });
  }

  // CAD per square foot. These are the ranges used in the captured calculator,
  // independent of any price copy on the guide and city pages.
  const rates = {
    'paint-over': [1, 4], 'pressure-washing': [2, 6], chemical: [3, 8],
    sandblasting: [4, 10], 'anti-graffiti': [3, 12], laser: [8, 20]
  };
  const multipliers = {BC: 1.2, AB: 1.05, SK: 0.8, MB: 0.85, ON: 1.1, QC: 1, NB: 0.9, NS: 0.95, PE: 0.9, NL: 0.95};
  const recommended = {
    brick: ['chemical', 'pressure-washing'], concrete: ['pressure-washing', 'chemical'],
    metal: ['chemical', 'paint-over'], glass: ['chemical'], wood: ['chemical', 'paint-over'],
    stone: ['laser', 'chemical'], stucco: ['paint-over', 'chemical'], painted: ['paint-over', 'chemical']
  };
  const warnings = {
    wood: choose('No sandblasting on wood — destroys grain.', 'Pas de sablage sur le bois — détruit le grain.'),
    stone: choose('Heritage permit may be required.', 'Permis patrimonial possiblement requis.'),
    stucco: choose('EIFS warranty: avoid pressure washing.', 'Garantie EIFS : évitez le lavage à pression.')
  };
  const dollars = amount => '$' + Math.round(amount).toLocaleString();

  function estimate(box) {
    const [surface, method, province] = box.querySelectorAll('select');
    const area = box.querySelector('input[type=number]');
    const rush = box.querySelector('input[type=checkbox]');
    const action = box.querySelector('a[href*="jobType="]');
    const contact = action.pathname;
    const summary = action.previousElementSibling;
    const total = summary.querySelector('div');
    total.setAttribute('aria-live', 'polite');
    const breakdown = summary.lastElementChild;
    const [minimum, note] = breakdown.querySelectorAll('span');
    const labels = new Map([...method.options].map(option => [option.value, option.textContent.replace(/ ✓$/, '')]));
    const tip = node('span', 'text-[13px] text-[var(--muted)] mt-2');
    const detail = node('p', 'text-[13px] text-[var(--muted)] italic mb-6 border-l-2 border-[var(--bronze)] pl-3');
    function update() {
      const material = surface.value;
      const type = method.value;
      const region = province.value;
      const sqft = Math.max(1, Math.min(10000, parseInt(area.value) || 1));
      if (area.value !== String(sqft)) area.value = String(sqft);
      const premium = rush.checked ? 1.5 : 1;
      const advice = recommended[material];
      for (const option of method.options) {
        option.textContent = labels.get(option.value) + (advice.includes(option.value) ? ' ✓' : '');
      }
      if (advice.includes(type)) tip.remove();
      else {
        const names = advice.map(key => labels.get(key)).join(' / ');
        tip.replaceChildren(choose('Tip: ', 'Conseil : '), node('strong', '', names),
          choose(' recommended for this surface.', ' recommandé pour cette surface.'));
        method.after(tip);
      }
      if (warnings[material]) {
        detail.textContent = warnings[material];
        summary.before(detail);
      } else detail.remove();

      const charges = rates[type].map(m => m * sqft * multipliers[region] * premium);
      const costs = charges.map(n => dollars(Math.max(150, n)));
      total.textContent = costs.join(' – ');
      const perFoot = rates[type].map(m => dollars(m * multipliers[region] * premium));
      breakdown.replaceChildren(perFoot.join(' – ') + choose(' / sq ft', ' / pi²'));
      if (charges[0] < 150) breakdown.append(minimum);
      breakdown.append(note);
      const jobType = type === 'anti-graffiti' ? 'coating-install'
        : rush.checked ? 'emergency-removal' : material === 'stone' ? 'heritage' : 'one-time-removal';
      const query = new URLSearchParams({jobType, surface: material, method: type, sqft, province: region, estimate: costs.join('-')});
      if (rush.checked) query.set('emergency', '1');
      action.href = contact + '?' + query;
    }
    box.addEventListener('input', update);
    box.addEventListener('change', update);
    window.addEventListener('pageshow', update);
    update();
  }

  const instructions = {
    'emergency-removal': choose(
      'Tell us: surface type, location/access, photo if possible. We respond within 4 hours during business hours, faster for hate-symbol/profanity content.',
      'Dites-nous : type de surface, emplacement/accès, photo si possible. Réponse en 4 heures (heures ouvrables), plus rapide pour contenu haineux/profanité.'),
    'recurring-management': choose(
      "Tell us: # of properties, current tag frequency, surfaces involved. We'll send a per-property monthly proposal.",
      'Dites-nous : nombre de propriétés, fréquence des marquages, surfaces concernées. Proposition mensuelle par propriété.'),
    'coating-install': choose(
      "Tell us: surface type (brick/concrete/EIFS/glass), approx. sq ft, current tag frequency. We'll quote install + ROI vs per-incident.",
      'Dites-nous : type de surface (brique/béton/EIFS/verre), pi² approximatif, fréquence des marquages. Devis installation + ROI.'),
    'property-manager-bulk': choose(
      'Tell us: portfolio size (# of buildings), geographic spread, current pain points. Bulk pricing for 5+ properties.',
      'Dites-nous : taille du portefeuille (nombre de bâtiments), répartition géographique, points sensibles actuels. Tarif de gros 5+ propriétés.'),
    'municipal-rfp': choose(
      'Tell us: jurisdiction, RFP # or solicitation reference, response deadline. We respond to municipal/government RFPs across Canada.',
      "Dites-nous : juridiction, numéro d'appel d'offres ou référence, date limite. Nous répondons aux appels d'offres pancanadiens."),
    heritage: choose(
      'Tell us: heritage designation level (municipal/provincial/federal), stone or masonry type, permit status. We use heritage-safe methods (laser, pH-neutral poultice).',
      'Dites-nous : niveau de désignation patrimoniale (municipal/provincial/fédéral), type de pierre/maçonnerie, statut du permis. Méthodes sûres pour patrimoine.')
  };

  function prefill(job, message) {
    const q = new URLSearchParams(location.search);
    const type = q.get('jobType');
    const surface = q.get('surface');
    if (!type && !surface) return;
    if ([...job.options].some(option => option.value === type)) job.value = type;
    const method = q.get('method'), sqft = q.get('sqft');
    const region = q.get('province'), amount = q.get('estimate');
    const parts = [];
    if (surface || method || sqft) {
      let line = choose('From cost calculator: ', 'Du calculateur de coût: ');
      if (surface) line += 'surface=' + surface;
      if (method) line += choose(', method=', ', méthode=') + method;
      if (sqft) line += ', ~' + sqft + choose(' sq ft', ' pi²');
      if (region) line += ', province=' + region;
      parts.push(line + '.');
    }
    if (amount) parts.push(choose('Estimate shown: ', 'Estimation affichée : ') + amount + '.');
    // The original's uncontrolled property and timeline selects stayed blank after hydration.
    if (parts.length && !message.value) message.value = parts.join(' ') + '\n\n';
  }

  function phoneValid(value) {
    const raw = value.replace(/[^\d+]/g, '');
    const digits = raw.replace(/\+/g, '');
    if (!digits) return true;
    if (raw.startsWith('+')) return digits.length >= 8 && digits.length <= 15;
    return digits.length === 10 || (digits.length === 11 && digits.startsWith('1'));
  }

  function quote(form) {
    form.noValidate = true;
    const field = name => form.elements.namedItem(name);
    const value = name => field(name).value.trim();
    const job = field('jobType');
    const message = field('message');
    const helper = message.nextElementSibling;
    const standard = message.placeholder;
    const contact = document.querySelector('header a[href^="tel"]');
    const emergency = link(contact.getAttribute('href'), 'px-8 py-3.5 bg-red-600 text-white rounded-lg font-semibold inline-flex items-center justify-center gap-2 hover:bg-red-700 transition-colors', choose('🚨 Call now for emergency', '🚨 Appeler — urgence'));
    const action = form.querySelector('button[type=submit]');
    function selectJob() {
      message.placeholder = helper.textContent = instructions[job.value] || standard;
      if (job.value === 'emergency-removal') action.after(emergency);
      else emergency.remove();
    }
    prefill(job, message);
    selectJob();
    job.addEventListener('change', selectJob);
    window.addEventListener('pageshow', selectJob);

    const summary = form.querySelector('[aria-live=assertive]');
    function showError(input, text) {
      const key = input.id + '-error';
      document.getElementById(key)?.remove();
      if (text) {
        const error = node('p', 'text-sm text-red-600 mt-1.5', text);
        error.id = key;
        input.after(error);
        input.setAttribute('aria-invalid', 'true');
        input.setAttribute('aria-describedby', key);
      } else {
        input.removeAttribute('aria-invalid');
        input.removeAttribute('aria-describedby');
      }
      const count = form.querySelectorAll('[aria-invalid=true]').length;
      summary.textContent = !count ? '' : count === 1
        ? choose('Please fix the highlighted field above.', 'Veuillez corriger le champ indiqué ci-dessus.')
        : choose('Please fix the ' + count + ' highlighted fields above.', 'Veuillez corriger les ' + count + ' champs indiqués ci-dessus.');
    }
    function emailError() {
      if (!value('email')) return choose('Please enter your email address.', 'Veuillez entrer votre adresse courriel.');
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value('email'))) return choose('Please enter a valid email address.', 'Veuillez entrer une adresse courriel valide.');
      return '';
    }
    field('email').addEventListener('blur', () => {
      if (value('email')) showError(field('email'), emailError());
    });
    const status = node('p', 'text-sm font-semibold text-emerald-600', choose(
      'Offline preview. Validation passed. No request was sent or saved.',
      'Aperçu hors ligne. Validation réussie. Aucune demande envoyée ni enregistrée.'));
    status.setAttribute('role', 'status');
    form.addEventListener('input', e => {
      status.remove();
      if (e.target.hasAttribute('aria-invalid')) showError(e.target, '');
    });
    form.addEventListener('submit', e => {
      e.preventDefault();
      status.remove();
      const errors = {
        jobType: !value('jobType') && choose('Please choose what you need.', 'Veuillez choisir ce dont vous avez besoin.'),
        name: !value('name') && choose('Please enter your full name.', 'Veuillez entrer votre nom complet.'),
        email: emailError(),
        phone: !phoneValid(value('phone')) && choose('Please enter a valid phone number.', 'Veuillez entrer un numéro de téléphone valide.'),
        city: !value('city') && choose('Please enter your city.', 'Veuillez entrer votre ville.'),
        message: value('message').length < 10 && choose('Please describe your project (at least 10 characters).', 'Veuillez décrire votre projet (au moins 10 caractères).')
      };
      for (const [name, text] of Object.entries(errors)) showError(field(name), text);
      const invalid = form.querySelector('[aria-invalid=true]');
      if (invalid) return invalid.focus();
      form.append(status);
      status.scrollIntoView({block: 'nearest'});
    });
  }

  document.addEventListener('submit', e => e.preventDefault(), true);
  const header = document.querySelector('header.fixed');
  if (header) navigation(header);
  document.querySelectorAll('main button[aria-expanded]').forEach(accordion);
  document.querySelectorAll('main input[type=number]').forEach(input => estimate(input.closest('.not-prose')));
  document.querySelectorAll('form').forEach(quote);
})();
