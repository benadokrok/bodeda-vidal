// Bodega Dival — main.js
// Auto-cerrar alerts
document.querySelectorAll('.alert').forEach(a => {
  setTimeout(() => a.remove(), 5000);
});

// Cerrar modales con Escape
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    document.querySelectorAll('.modal').forEach(m => m.style.display = 'none');
  }
});
