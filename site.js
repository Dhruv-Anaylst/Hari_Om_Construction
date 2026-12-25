(() => {
  const menu = document.querySelector('.menu-toggle');
  const nav = document.querySelector('.primary');
  const company = document.querySelector('.company-menu');
  const trigger = company.querySelector('summary');
  const header = document.querySelector('.header');
  const compact = window.matchMedia('(max-width: 1150px)');
  const year = document.querySelector('[data-year]');
  year.textContent = new Date().getFullYear();

  function setMenu(open, restore = false) {
    nav.classList.toggle('open', open);
    menu.setAttribute('aria-expanded', String(open));
    menu.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    if (!open) company.open = false;
    if (restore) menu.focus();
  }
  menu.addEventListener('click', () => {
    const opening = !nav.classList.contains('open');
    setMenu(opening);
    if (opening) nav.querySelector('a').focus();
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    if (company.open) {
      company.open = false;
      trigger.focus();
    } else if (nav.classList.contains('open')) setMenu(false, true);
  });
  function dismiss(event) {
    if (!header.contains(event.target)) setMenu(false);
    else if (!company.contains(event.target)) company.open = false;
  }
  document.addEventListener('click', dismiss);
  document.addEventListener('focusin', dismiss);
  nav.addEventListener('click', event => {
    if (event.target.closest('a')) setMenu(false);
  });
  compact.addEventListener('change', () => setMenu(false));

  // Manual rotation only. The adjacent caption links to the photo credit.
  const slides = Array.from(document.querySelectorAll('.slide'));
  if (slides.length) {
    const caption = document.querySelector('.photo-caption');
    const photos = [
      ['inspection', 'Pipeline inspection'],
      ['trench', 'Trench work'],
      ['welding', 'Pipeline welding']
    ];
    let current = 0;
    function change(step) {
      current = (current + step + slides.length) % slides.length;
      slides.forEach((slide, i) => slide.setAttribute('aria-hidden', String(i !== current)));
      caption.href = 'gallery.html#' + photos[current][0];
      caption.querySelector('span').textContent = photos[current][1];
      document.querySelector('.photo-count b').textContent = String(current + 1).padStart(2, '0');
      document.querySelector('.track').style.setProperty('--position', current);
    }
    document.querySelectorAll('[data-step]').forEach(b => b.addEventListener('click', () => change(Number(b.dataset.step))));
    document.querySelector('.photo-controls').addEventListener('keydown', e => {
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault();
        change(e.key === 'ArrowLeft' ? -1 : 1);
      }
    });
    const surface = document.querySelector('.hero');
    let start;
    surface.addEventListener('touchstart', e => { start = e.touches.length === 1 ? e.touches[0] : null; }, {passive:true});
    surface.addEventListener('touchend', e => {
      if (!start) return;
      const dx = e.changedTouches[0].clientX - start.clientX;
      const dy = e.changedTouches[0].clientY - start.clientY;
      if (Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy) * 1.6) change(dx < 0 ? 1 : -1);
      start = null;
    }, {passive:true});
  }

  const form = document.querySelector('form[data-enquiry], form[data-careers]');
  if (!form) return;
  const fields = form.elements;
  const business = form.hasAttribute('data-enquiry');
  const status = form.querySelector('.status');
  const manual = form.querySelector('.manual-copy');
  const fieldLabels = {
    name: 'Name', phone: 'Phone', company: 'Company', email: 'Email', service: 'Service',
    location: 'Site location', start: 'Preferred start', size: 'Approximate team size',
    scope: 'Scope', deadline: 'Submission deadline', tender: 'Tender reference',
    role: 'Role', experience: 'Experience'
  };
  if (business) {
    const params = new URLSearchParams(location.search);
    const request = params.get('request');
    if (params.get('type') === 'tender') fields.type.value = 'tender';
    const service = params.get('service');
    if (service && Array.from(fields.service.options).some(o => o.value === service)) fields.service.value = service;
    if (request === 'documents' || request === 'references') {
      fields.service.value = 'documents';
      fields.scope.value = request === 'references'
        ? 'Please confirm what project references are available for the Kaithal gas network.'
        : 'Please confirm which vendor registration documents are available for our tender.';
    }
    function showFields() {
      const bid = fields.type.value === 'tender';
      form.querySelectorAll('[data-tender]').forEach(row => {
        row.hidden = !bid;
        row.querySelector('input').disabled = !bid;
      });
      form.querySelector('[data-scope]').textContent = bid ? 'Bid requirements or documents *' : 'Scope of work *';
      fields.scope.placeholder = bid ? 'Package scope, qualification requirements and documents' : 'Work required, approximate quantities and timeline';
    }
    fields.type.forEach(radio => radio.addEventListener('change', showFields));
    showFields();
    window.addEventListener('pageshow',showFields);
  }
  form.addEventListener('input', e => {
    e.target.setCustomValidity('');
    status.textContent = '';
    if (manual) manual.hidden = true;
  });
  form.addEventListener('submit', async e => {
    e.preventDefault();
    for (const field of form.querySelectorAll('input[required],textarea[required]')) {
      if (!field.value.trim()) field.setCustomValidity('Please fill in this field.');
    }
    const phone = fields.phone.value.trim();
    if (!/^\+?[\d\s().-]+$/.test(phone) || !/^\d{7,15}$/.test(phone.replace(/\D/g,''))) {
      fields.phone.setCustomValidity('Enter a valid phone number with 7 to 15 digits.');
    }
    if (!form.reportValidity()) return;
    const kind = business ? (fields.type.value === 'tender' ? 'Tender enquiry' : 'Project enquiry') : 'Career enquiry';
    const subject = kind + ' - ' + (business ? fields.service.selectedOptions[0].text : fields.role.value);
    const lines = ['Hari Om Construction | ' + kind, ''];
    for (const [key,value] of new FormData(form)) {
      if (!fieldLabels[key] || !value.trim()) continue;
      let text = value.trim();
      if (key === 'service') text = fields.service.selectedOptions[0].text;
      if (key === 'deadline' || key === 'start') text = text.split('-').reverse().join('/');
      lines.push(fieldLabels[key] + ': ' + text);
    }
    const body = lines.join('\n');
    const method = e.submitter?.value || 'whatsapp';
    if (method === 'copy') {
      try {
        await navigator.clipboard.writeText(body);
        status.textContent = 'Brief copied. Paste it into your preferred app.';
      } catch {
        manual.hidden = false;
        manual.value = body;
        manual.focus();
        manual.select();
        status.textContent = 'Copy the selected text below.';
      }
    } else if (method === 'email') {
      const recipient = 'work.hariomconstructions@gmail.com';
      status.textContent = 'If your email app does not open, write to ' + recipient + '.';
      location.href = 'mailto:' + recipient + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
    } else {
      const url = 'https://wa.me/919717022779?text=' + encodeURIComponent(body);
      const fallback = document.createElement('a');
      fallback.href = url;
      fallback.target = '_blank';
      fallback.rel = 'noopener noreferrer';
      fallback.textContent = 'Open the WhatsApp draft';
      status.replaceChildren('If a new window didn’t open, use this link. ', fallback);
      window.open(url, '_blank', 'noopener,noreferrer');
    }
  });
})();
