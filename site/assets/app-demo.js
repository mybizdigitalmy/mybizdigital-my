(() => {
  'use strict';
  const catalogue = window.MBD_APP_DEMOS || [];
  const config = catalogue.find((x) => x.id === document.body.dataset.appDemo);
  if (!config) return;
  const root = document.getElementById('app-root');
  const storageKey = 'mbd_app_demo_v1_' + config.id;
  const esc = (v) =>
    String(v ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', '"': '&quot;' })[c],
    );
  const currency = (v) =>
    new Intl.NumberFormat('en-MY', { style: 'currency', currency: 'MYR', maximumFractionDigits: 2 }).format(
      Number(v) || 0,
    );
  const clean = (s) =>
    String(s ?? '')
      .trim()
      .slice(0, 90);
  const nativeDate = () => new Date().toISOString().slice(0, 10);
  function initial() {
    return config.records.map((r) => ({ ...r }));
  }
  let rows = initial(),
    tab = 'overview',
    query = '',
    status = 'all',
    editing = false,
    flash = '';
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) || 'null');
    if (
      Array.isArray(saved) &&
      saved.length < 251 &&
      saved.every((r) => r && typeof r.name === 'string' && config.statuses.includes(r.status))
    ) {
      rows = saved.map((r) => ({
        id: clean(r.id),
        name: clean(r.name),
        detail: clean(r.detail),
        amount: Math.max(0, Number(r.amount) || 0),
        status: r.status,
        date: clean(r.date),
      }));
    }
  } catch {}
  function save() {
    try {
      localStorage.setItem(storageKey, JSON.stringify(rows));
    } catch {
      notify('Browser storage is unavailable; changes will reset on reload.');
    }
  }
  function notify(s) {
    flash = s;
    const el = document.getElementById('app-live');
    if (el) {
      el.textContent = s;
      el.hidden = false;
      window.clearTimeout(notify.timer);
      notify.timer = setTimeout(() => {
        el.hidden = true;
      }, 3600);
    }
  }
  const completed = (s) => /^(Completed|Collected|Checked out|Won|Paid|Shipped|Active|In stock)$/i.test(s);
  const active = (s) =>
    !/(?:Cancelled|Lost|Discontinued|Inactive|Refunded|Completed|Collected|Checked out|Won)$/i.test(s);
  const statusClass = (s) =>
    completed(s)
      ? 'positive'
      : /^(Cancelled|Lost|Discontinued|Inactive|Refunded|Reorder)$/i.test(s)
        ? 'danger'
        : 'neutral';
  const filtered = () =>
    rows.filter(
      (r) =>
        (status === 'all' || r.status === status) &&
        [r.name, r.detail, r.id, r.date].join(' ').toLowerCase().includes(query.toLowerCase()),
    );
  const cnt = (s) => rows.filter((r) => r.status === s).length;
  // Keep invoiced revenue separate from receipts.
  const isCafeSales = config.id === 'A05';
  function cafeBuckets() {
    const amountFor = (key) =>
      rows.reduce((sum, r) => sum + (r.status === key ? Number(r.amount) || 0 : 0), 0);
    return { paid: amountFor('Paid'), pending: amountFor('Pending'), refunded: amountFor('Refunded') };
  }

  function render() {
    root.style.setProperty('--app-accent', config.accent);
    root.innerHTML = `<div class="app-shell"><aside class="app-sidebar"><a class="app-brand" href="../../business-apps.html" aria-label="Return to MyBizDigital library"><img src="../../assets/brand-logo.svg" alt=""><span>MyBizDigital<span class="app-brand-small"> / DEMOS</span></span></a><p class="app-side-label">WORKSPACE</p><nav class="app-side-nav" aria-label="Demo sections"><button type="button" data-tab="overview" ${tab === 'overview' ? 'aria-current="page"' : ''}><span aria-hidden="true">◫</span> Overview</button><button type="button" data-tab="records" ${tab === 'records' ? 'aria-current="page"' : ''}><span aria-hidden="true">☷</span> ${esc(config.unit[0].toUpperCase() + config.unit.slice(1))}</button><button type="button" data-tab="insights" ${tab === 'insights' ? 'aria-current="page"' : ''}><span aria-hidden="true">▥</span> Reports</button></nav><div class="app-sidebar-foot"><span class="app-user-icon">M</span><span>Sample workspace<small>Demonstration mode</small></span></div></aside><main class="app-main"><div class="app-demo-alert" role="note"><strong>INTERACTIVE DEMO</strong><span>Fictional data · Changes saved only in this browser · No live transactions</span><a href="../../business-apps.html">Back to library ↗</a></div><header class="app-top"><div><p class="app-overline">${esc(config.industry)} <span aria-hidden="true">/</span> ${esc(config.category)}</p><h1>${esc(config.title)}</h1><p class="app-subhead">Explore a working sample of a typical ${esc(config.industry.toLowerCase())} workflow.</p></div><div class="app-top-actions"><button type="button" class="app-btn app-btn-light" id="app-reset">Reset demo</button><button type="button" class="app-btn app-btn-dark" id="app-add">+ New record</button></div></header><div class="app-view" id="app-view">${tab === 'insights' ? renderInsights() : tab === 'records' ? renderRecords() : renderOverview()}</div><p class="app-bottom-note">© MyBizDigital.my — Interactive product demonstration. All records and amounts are illustrative, not a real client's information.</p></main></div><div class="app-live" id="app-live" role="status" hidden></div><dialog class="app-modal" id="app-modal"><form id="app-record-form" novalidate><div class="app-modal-head"><div><p class="app-overline">SAMPLE WORKFLOW</p><h2>New ${esc(config.unit.replace(/s$/, ''))}</h2></div><button type="button" class="app-icon-btn" data-close aria-label="Close">×</button></div><div class="app-modal-body"><label>${esc(config.columns[0])}<input name="name" required maxlength="90" placeholder="Enter ${esc(config.columns[0].toLowerCase())}"></label><label>${esc(config.columns[1])}<input name="detail" required maxlength="90" placeholder="Enter ${esc(config.columns[1].toLowerCase())}"></label><div class="app-form-row"><label>Amount (RM)<input name="amount" type="number" min="0" step="0.01" value="0" required></label><label>Due / activity date<input name="date" type="date" required value="${nativeDate()}"></label></div><label>Status<select name="status">${config.statuses.map((s) => `<option>${esc(s)}</option>`).join('')}</select></label><p class="app-form-tip">This creates a local sample record. Nothing is sent to a server.</p><p id="app-form-error" role="alert" class="app-form-error" hidden></p></div><div class="app-modal-actions"><button type="button" class="app-btn app-btn-light" data-close>Cancel</button><button type="submit" class="app-btn app-btn-dark">Save sample record</button></div></form></dialog>`;
    bind();
  }
  function renderOverview() {
    const total = rows.length,
      working = rows.filter((r) => active(r.status)).length,
      done = rows.filter((r) => completed(r.status)).length,
      amount = rows.reduce((sum, r) => sum + Number(r.amount || 0), 0);
    if (isCafeSales) {
      const sales = cafeBuckets();
      return `<section aria-label="Café sample sales KPIs" class="app-kpis"><div class="app-kpi"><span>Transactions</span><strong>${total}</strong><small>Fictional sample records</small></div><div class="app-kpi"><span>Paid amount</span><strong>${currency(sales.paid)}</strong><small>Current Paid transactions</small></div><div class="app-kpi"><span>Pending amount</span><strong>${currency(sales.pending)}</strong><small>Not received as paid</small></div><div class="app-kpi"><span>Refunded amount</span><strong>${currency(sales.refunded)}</strong><small>Excluded from paid totals</small></div></section><div class="app-overview-grid"><section class="app-surface"><div class="app-section-head"><div><h2>Recent activity</h2><p>Illustrative café transactions and updates</p></div><button type="button" class="app-text-button" data-tab="records">View all →</button></div>${renderTable(rows.slice(0, 5), false)}</section><section class="app-surface app-activity"><div class="app-section-head"><div><h2>Transaction statuses</h2><p>Current records by status</p></div></div>${renderChart()}</section></div><section class="app-guidance"><div><span class="app-guidance-mark">✦</span><strong>Try the café sales demo</strong><p>Change a transaction's status, add an illustrative record, or reset the demo. Paid, pending and refunded amounts update from the current records.</p></div><button type="button" class="app-btn app-btn-light" data-tab="records">Open transactions ↗</button></section>`;
    }
    return `<section aria-label="Overview KPIs" class="app-kpis"><div class="app-kpi"><span>Total ${esc(config.unit)}</span><strong>${total}</strong><small>Sample records</small></div><div class="app-kpi"><span>In progress</span><strong>${working}</strong><small>Active workflow items</small></div><div class="app-kpi"><span>Completed / positive</span><strong>${done}</strong><small>Current sample data</small></div><div class="app-kpi"><span>Sample value</span><strong>${currency(amount)}</strong><small>Illustrative MYR total</small></div></section><div class="app-overview-grid"><section class="app-surface"><div class="app-section-head"><div><h2>Recent activity</h2><p>Track your latest records and updates</p></div><button type="button" class="app-text-button" data-tab="records">View all →</button></div>${renderTable(rows.slice(0, 5), false)}</section><section class="app-surface app-activity"><div class="app-section-head"><div><h2>Workflow overview</h2><p>Current records by status</p></div></div>${renderChart()}</section></div><section class="app-guidance"><div><span class="app-guidance-mark">✦</span><strong>Try it yourself</strong><p>Add a sample record, change its status or search through the ${esc(config.unit)}. You can reset the demo at any time.</p></div><button type="button" class="app-btn app-btn-light" data-tab="records">Open records ↗</button></section>`;
  }
  function renderTable(list, editable = true) {
    return `<div class="app-table-scroll"><table class="app-table"><thead><tr><th>${esc(config.columns[0])}</th><th>${esc(config.columns[1])}</th><th>Value</th><th>Date</th><th>Status</th></tr></thead><tbody>${list.length ? list.map((r) => `<tr><td><strong>${esc(r.name)}</strong><small>${esc(r.id)}</small></td><td>${esc(r.detail)}</td><td>${currency(r.amount)}</td><td>${esc(r.date)}</td><td>${editable ? `<select class="app-row-select" data-row-id="${esc(r.id)}" aria-label="Change status for ${esc(r.name)}">${config.statuses.map((s) => `<option ${r.status === s ? 'selected' : ''}>${esc(s)}</option>`).join('')}</select>` : `<span class="app-pill ${statusClass(r.status)}">${esc(r.status)}</span>`}</td></tr>`).join('') : `<tr><td colspan="5" class="app-no-records">No records match. Try resetting your filters.</td></tr>`}</tbody></table></div>`;
  }
  function renderChart() {
    const max = Math.max(1, ...config.statuses.map(cnt));
    return `<div class="app-status-chart">${config.statuses.map((s) => `<div class="app-chart-item"><div><span>${esc(s)}</span><strong>${cnt(s)}</strong></div><div class="app-track" role="img" aria-label="${esc(s)}: ${cnt(s)}"><span style="width:${Math.round((cnt(s) / max) * 100)}%"></span></div></div>`).join('')}</div>`;
  }
  function renderRecords() {
    return `<section class="app-surface app-records"><div class="app-section-head"><div><h2>${esc(config.unit[0].toUpperCase() + config.unit.slice(1))} management</h2><p>Use the filters and change statuses to try the workflow</p></div><button type="button" class="app-text-button" id="app-export">Export sample CSV ↗</button></div><div class="app-record-tools"><label class="app-search"><span aria-hidden="true">⌕</span><input id="app-search" type="search" placeholder="Search ${esc(config.unit)}..." aria-label="Search sample records" value="${esc(query)}"></label><label class="app-filter-label">Status <select id="app-status-filter"><option value="all">All statuses</option>${config.statuses.map((s) => `<option value="${esc(s)}" ${status === s ? 'selected' : ''}>${esc(s)}</option>`).join('')}</select></label><span class="app-record-counter">${filtered().length} of ${rows.length}</span></div>${renderTable(filtered())}</section>`;
  }
  function renderInsights() {
    const amount = rows.reduce((acc, r) => acc + Number(r.amount || 0), 0);
    if (isCafeSales) {
      const sales = cafeBuckets();
      return `<div class="app-insights-grid"><section class="app-surface"><div class="app-section-head"><div><h2>Transaction breakdown</h2><p>Fictional café transactions grouped by status</p></div></div>${renderChart()}</section><section class="app-surface"><div class="app-section-head"><div><h2>Café sales snapshot</h2><p>Current sample statuses — not a revenue statement</p></div></div><dl class="app-summary-list"><div><dt>Transactions</dt><dd>${rows.length}</dd></div><div><dt>Paid amount</dt><dd>${currency(sales.paid)}</dd></div><div><dt>Pending amount</dt><dd>${currency(sales.pending)}</dd></div><div><dt>Refunded amount</dt><dd>${currency(sales.refunded)}</dd></div></dl><p class="app-form-tip">Amounts reflect current fictional statuses. Historical net revenue cannot be calculated from these records.</p><button type="button" id="app-export" class="app-btn app-btn-light">Download CSV report ↗</button></section></div>`;
    }
    return `<div class="app-insights-grid"><section class="app-surface"><div class="app-section-head"><div><h2>Workflow breakdown</h2><p>Sample ${esc(config.unit)} grouped by stage</p></div></div>${renderChart()}</section><section class="app-surface"><div class="app-section-head"><div><h2>Demo snapshot</h2><p>Live totals from your browser session</p></div></div><dl class="app-summary-list"><div><dt>Total ${esc(config.unit)}</dt><dd>${rows.length}</dd></div><div><dt>Active items</dt><dd>${rows.filter((r) => active(r.status)).length}</dd></div><div><dt>Sample total value</dt><dd>${currency(amount)}</dd></div><div><dt>Industries represented</dt><dd>1</dd></div></dl><button type="button" id="app-export" class="app-btn app-btn-light">Download CSV report ↗</button></section></div>`;
  }
  function exportCSV() {
    let h = [config.columns[0], config.columns[1], 'Value (MYR)', 'Date', 'Status'];
    const csv = [h, ...filtered().map((r) => [r.name, r.detail, r.amount, r.date, r.status])]
      .map((line) =>
        line
          .map(
            (x) =>
              `"${String(x ?? '')
                .replace(/^[=+@\-\t\r]/, "'$&")
                .replace(/"/g, '""')}"`,
          )
          .join(','),
      )
      .join('\r\n');
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = config.slug + '-sample.csv';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    notify('Sample CSV generated.');
  }
  function bind() {
    root.querySelectorAll('[data-tab]').forEach((b) =>
      b.addEventListener('click', () => {
        tab = b.dataset.tab;
        render();
      }),
    );
    document.getElementById('app-reset').addEventListener('click', () => {
      if (!window.confirm('Reset this demo and restore its original sample records?')) return;
      rows = initial();
      query = '';
      status = 'all';
      tab = 'overview';
      save();
      render();
      notify('Demo reset to its original sample data.');
    });
    document
      .getElementById('app-add')
      .addEventListener('click', () => document.getElementById('app-modal').showModal());
    document
      .querySelectorAll('[data-close]')
      .forEach((b) => b.addEventListener('click', () => document.getElementById('app-modal').close()));
    document.getElementById('app-record-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const form = e.currentTarget;
      const fd = new FormData(form),
        name = clean(fd.get('name')),
        detail = clean(fd.get('detail')),
        amount = Number(fd.get('amount')),
        date = clean(fd.get('date')),
        st = clean(fd.get('status'));
      const er = form.querySelector('#app-form-error');
      if (
        !name ||
        !detail ||
        !Number.isFinite(amount) ||
        amount < 0 ||
        amount > 10000000 ||
        !/^\d{4}-\d{2}-\d{2}$/.test(date) ||
        !config.statuses.includes(st)
      ) {
        er.hidden = false;
        er.textContent = 'Complete all fields with valid sample values.';
        return;
      }
      if (rows.length >= 250) {
        er.hidden = false;
        er.textContent = 'This demo is limited to 250 records. Reset to continue.';
        return;
      }
      rows.unshift({
        id: config.id + '-U' + Date.now().toString(36),
        name,
        detail,
        amount,
        status: st,
        date,
      });
      save();
      document.getElementById('app-modal').close();
      query = '';
      status = 'all';
      tab = 'records';
      render();
      notify('Sample record added successfully.');
    });
    root.querySelectorAll('.app-row-select').forEach((el) =>
      el.addEventListener('change', () => {
        const row = rows.find((r) => r.id === el.dataset.rowId);
        if (row && config.statuses.includes(el.value)) {
          row.status = el.value;
          save();
          notify('Status updated in this browser session.');
        }
      }),
    );
    const search = document.getElementById('app-search');
    if (search)
      search.addEventListener('input', () => {
        query = search.value;
        const table = root.querySelector('.app-table-scroll');
        if (table) table.outerHTML = renderTable(filtered());
        const counter = root.querySelector('.app-record-counter');
        if (counter) counter.textContent = `${filtered().length} of ${rows.length}`;
        root.querySelectorAll('.app-row-select').forEach((el) =>
          el.addEventListener('change', () => {
            let row = rows.find((r) => r.id === el.dataset.rowId);
            if (row && config.statuses.includes(el.value)) {
              row.status = el.value;
              save();
              notify('Status updated.');
            }
          }),
        );
      });
    const filter = document.getElementById('app-status-filter');
    if (filter)
      filter.addEventListener('change', () => {
        status = filter.value;
        const table = root.querySelector('.app-table-scroll');
        if (table) table.outerHTML = renderTable(filtered());
        const counter = root.querySelector('.app-record-counter');
        if (counter) counter.textContent = `${filtered().length} of ${rows.length}`;
        root.querySelectorAll('.app-row-select').forEach((el) =>
          el.addEventListener('change', () => {
            let row = rows.find((r) => r.id === el.dataset.rowId);
            if (row && config.statuses.includes(el.value)) {
              row.status = el.value;
              save();
              notify('Status updated.');
            }
          }),
        );
      });
    document.getElementById('app-export')?.addEventListener('click', exportCSV);
  }
  render();
})();
