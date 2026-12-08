// Selector de avatar: presets, iniciales o foto (recortada a un cuadrado de 160 px y comprimida en el navegador).
(() => {
  document.querySelectorAll('[data-avatar-picker]').forEach(picker => {
    const input = picker.querySelector('[data-avatar-input]');
    const foto = picker.querySelector('[data-foto-input]');
    const file = picker.querySelector('[data-foto-file]');
    const prev = picker.querySelector('[data-foto-preview]');
    const ph = picker.querySelector('[data-foto-preview-ph]');
    const msg = picker.querySelector('[data-foto-msg]');
    const marcar = el => picker.querySelectorAll('.avatar-op').forEach(b => b.classList.toggle('sel', b === el));

    picker.querySelectorAll('button[data-avatar]').forEach(b => b.addEventListener('click', () => {
      input.value = b.dataset.avatar; marcar(b);
    }));
    file.addEventListener('change', () => {
      const f = file.files[0];
      if (!f) return;
      if (!f.type.startsWith('image/')) { msg.textContent = 'Ese archivo no es una imagen.'; return; }
      const img = new Image();
      img.onload = () => {
        const lado = Math.min(img.width, img.height), T = 160;
        const c = document.createElement('canvas'); c.width = c.height = T;
        c.getContext('2d').drawImage(img, (img.width - lado) / 2, (img.height - lado) / 2, lado, lado, 0, 0, T, T);
        let url = c.toDataURL('image/jpeg', 0.82);
        if (url.length > 85000) url = c.toDataURL('image/jpeg', 0.6);
        URL.revokeObjectURL(img.src);
        foto.value = url; input.value = 'foto';
        prev.src = url; prev.hidden = false; if (ph) ph.hidden = true;
        marcar(file.closest('.avatar-op'));
        msg.textContent = 'Foto lista. Guarda para aplicarla.';
      };
      img.onerror = () => { msg.textContent = 'No se pudo leer la imagen.'; };
      img.src = URL.createObjectURL(f);
    });
    // Las iniciales se actualizan mientras escribes el nombre
    const nombre = document.querySelector('input[name="nombre"]');
    const ini = picker.querySelector('[data-iniciales]');
    if (nombre && ini) nombre.addEventListener('input', () => {
      ini.textContent = nombre.value.trim().split(/\s+/).slice(0, 2).map(p => p[0] || '').join('').toUpperCase() || 'AB';
    });
  });
})();
