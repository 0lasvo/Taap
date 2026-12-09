// Si llegas con #id-de-regla (desde una tarjeta o un reto), abre su pestaña y la resalta.
(() => {
  const id = decodeURIComponent(location.hash.slice(1));
  const el = id && document.getElementById(id);
  if (!el || !el.classList.contains('regla')) return;
  const pane = el.closest('.tab-pane');
  const btn = document.querySelector(`[data-bs-target="#${pane.id}"]`);
  if (btn) bootstrap.Tab.getOrCreateInstance(btn).show();
  const mas = el.querySelector('details'); if (mas) mas.open = true;
  setTimeout(() => { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.classList.add('destacada'); }, 200);
})();
