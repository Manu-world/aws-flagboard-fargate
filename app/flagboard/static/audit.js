async function api(path, options = {}) {
  const res = await fetch(path, {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (res.status === 401) {
    window.location.href = '/login';
    throw new Error('unauthorized');
  }
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

async function boot() {
  document.getElementById('logout').addEventListener('click', async () => {
    await api('/api/v1/auth/logout', { method: 'POST' });
    window.location.href = '/login';
  });

  document.getElementById('filters').addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const params = new URLSearchParams();
    for (const [k, v] of fd.entries()) {
      if (v) params.set(k, v);
    }
    await loadAudit(params);
  });

  await loadAudit();
}

async function loadAudit(params = new URLSearchParams()) {
  const page = await api(`/api/v1/audit-log?${params.toString()}`);
  const rows = page.items || [];
  const root = document.getElementById('audit');
  if (!rows.length) {
    root.innerHTML = '<p class="muted">No audit entries.</p>';
    return;
  }
  root.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>When</th>
          <th>Actor</th>
          <th>Action</th>
          <th>Flag</th>
          <th>Env</th>
          <th>Diff</th>
        </tr>
      </thead>
      <tbody>
        ${rows.map((r) => `
          <tr>
            <td>${new Date(r.created_at).toLocaleString()}</td>
            <td>${r.actor}</td>
            <td>${r.action}</td>
            <td>${r.flag_key || '—'}</td>
            <td>${r.environment_key || '—'}</td>
            <td><code>${JSON.stringify({ from: r.previous_value, to: r.new_value })}</code></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

boot().catch((err) => {
  if (err.message !== 'unauthorized') console.error(err);
});
