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
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  if (res.status === 204) return null;
  return res.json();
}

async function boot() {
  const me = await api('/api/v1/auth/me');
  document.getElementById('who').textContent = me.email;

  document.getElementById('logout').addEventListener('click', async () => {
    await api('/api/v1/auth/logout', { method: 'POST' });
    window.location.href = '/login';
  });

  document.getElementById('create-flag').addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await api('/api/v1/flags', {
      method: 'POST',
      body: JSON.stringify({
        key: fd.get('key'),
        description: fd.get('description') || null,
      }),
    });
    e.target.reset();
    await loadFlags();
  });

  await loadFlags();
}

async function loadFlags() {
  const [flags, envs] = await Promise.all([
    api('/api/v1/flags'),
    api('/api/v1/environments'),
  ]);
  const root = document.getElementById('flags');
  root.innerHTML = '';

  for (const flag of flags) {
    const el = document.createElement('div');
    el.className = 'flag';
    el.innerHTML = `<strong>${flag.key}</strong> <span class="muted">${flag.description || ''}</span>`;
    const grid = document.createElement('div');
    grid.className = 'env-grid';

    for (const env of envs) {
      const state = (flag.states || []).find((s) => s.environment_id === env.id) || {
        enabled: false,
        rollout_percentage: 0,
      };
      const box = document.createElement('div');
      box.className = 'env';
      box.innerHTML = `
        <div><code>${env.key}</code></div>
        <label class="switch">
          <input type="checkbox" ${state.enabled ? 'checked' : ''} />
          enabled
        </label>
        <label>
          rollout
          <input type="number" min="0" max="100" value="${state.rollout_percentage}" />
        </label>
      `;
      const checkbox = box.querySelector('input[type="checkbox"]');
      const rollout = box.querySelector('input[type="number"]');
      const save = async () => {
        await api(`/api/v1/flags/${encodeURIComponent(flag.key)}/environments/${encodeURIComponent(env.key)}`, {
          method: 'PATCH',
          body: JSON.stringify({
            enabled: checkbox.checked,
            rollout_percentage: Number(rollout.value),
          }),
        });
      };
      checkbox.addEventListener('change', save);
      rollout.addEventListener('change', save);
      grid.appendChild(box);
    }

    el.appendChild(grid);
    root.appendChild(el);
  }
}

boot().catch((err) => {
  if (err.message !== 'unauthorized') console.error(err);
});
