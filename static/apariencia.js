// Selector de paleta: se aplica al instante y se guarda en la base (también la usa la ventana flotante).
(() => {
  const box = document.getElementById('apariencia');
  if (!box) return;
  const csrf = document.querySelector('meta[name="csrf"]').content;
  const estilo = document.getElementById('paleta-css');
  box.querySelectorAll('[data-paleta]').forEach(b => b.addEventListener('click', async () => {
    const anterior = estilo.textContent;
    estilo.textContent = `:root, [data-bs-theme] { ${b.dataset.css} }`;
    box.querySelectorAll('[data-paleta]').forEach(x => {
      x.classList.toggle('sel', x === b); x.setAttribute('aria-checked', x === b ? 'true' : 'false');
    });
    try {
      const r = await fetch(box.dataset.api, { method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf }, body: JSON.stringify({ paleta: b.dataset.paleta }) });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || 'Error');
      estilo.textContent = `:root, [data-bs-theme] { ${d.css} }`;
      document.documentElement.dataset.paleta = d.paleta;
    } catch (e) {
      estilo.textContent = anterior;
      alert('No se pudo guardar la paleta: ' + e.message);
    }
  }));
})();
