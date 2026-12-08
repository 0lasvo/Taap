// Aplica el tema (claro / oscuro / automático) antes de pintar la página para evitar parpadeos.
(() => {
  let pref = 'auto';
  try { pref = localStorage.getItem('theme') || 'auto'; } catch (e) { /* sin almacenamiento */ }
  const dark = pref === 'dark' || (pref === 'auto' && matchMedia('(prefers-color-scheme: dark)').matches);
  document.documentElement.setAttribute('data-bs-theme', dark ? 'dark' : 'light');
  document.documentElement.dataset.themePref = pref;
})();
