/* Carga los datos, inicializa reveal.js y dibuja cada gráfica al llegar a su diapositiva. */
(function () {
'use strict';

const ARCHIVOS = ['modelos', 'corpus', 'metricas', 'representacion', 'mcnemar', 'estabilidad', 'robustez', 'temas',
                  'errores', 'ejemplos', 'rasgos', 'colocaciones', 'eufemismos', 'roc', 'esperado_reporte'];
const { GRAFICAS, COMPONENTES } = window.PRESENTACION;
const IMPRESION = /print-pdf/gi.test(window.location.search);
const SIN_MOVIMIENTO = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
if (IMPRESION) document.documentElement.classList.add('print-pdf');

function cargar() {
  return Promise.all(ARCHIVOS.map(a => fetch(`data/${a}.json`).then(r => {
    if (!r.ok) throw new Error(`No se pudo leer data/${a}.json (${r.status})`);
    return r.json();
  }))).then(lista => {
    const D = Object.fromEntries(ARCHIVOS.map((a, i) => [a, lista[i]]));
    D.esperado = D.esperado_reporte;
    return D;
  });
}

function errorCarga(e) {
  document.querySelector('.reveal .slides').insertAdjacentHTML('afterbegin',
    `<section><div class="contenido"><h2>No se pudieron cargar los datos</h2>
     <p>${e.message}</p><p>Abre la presentación con un servidor local: <code>python -m http.server</code> desde la carpeta
     <code>presentacion/</code> y visita <code>http://localhost:8000</code>. Con doble clic (file://) el navegador bloquea fetch().</p></div></section>`);
}

function montarComponentes(D) {
  document.querySelectorAll('[data-componente]').forEach(el => {
    const f = COMPONENTES[el.dataset.componente];
    if (f) f(el, D);
  });
  // botón «ver tabla»
  document.querySelectorAll('.marco .ver-tabla').forEach(b => {
    b.addEventListener('click', () => {
      const t = b.closest('.marco').querySelector('.tabla-datos');
      t.hidden = !t.hidden;
      b.textContent = t.hidden ? 'ver tabla' : 'ver gráfica';
    });
  });
  // trazo de tinta bajo cada título de sección
  document.querySelectorAll('.encabezado h2').forEach(h => {
    h.insertAdjacentHTML('beforeend',
      '<svg class="trazo" viewBox="0 0 380 18" aria-hidden="true"><path d="M3 11 C 70 4, 150 15, 230 8 S 340 6, 376 10"/></svg>');
  });
}

function dibujarMarco(marco, D) {
  const f = GRAFICAS[marco.dataset.grafica];
  if (!f) return;
  try { f(marco, D); marco.dataset.dibujada = '1'; }
  catch (e) { console.error(`Gráfica ${marco.dataset.grafica}:`, e); }
}

function dibujarEn(slide, D) {
  if (!slide) return;
  slide.querySelectorAll('[data-grafica]').forEach(m => { if (!m.dataset.dibujada) dibujarMarco(m, D); });
}

function redibujarTodo(D) {
  document.querySelectorAll('[data-grafica][data-dibujada]').forEach(m => dibujarMarco(m, D));
}

cargar().then(D => {
  window.DATOS = D;  // para depurar desde la consola
  montarComponentes(D);
  Reveal.initialize({
    hash: true, width: 1920, height: 1080, margin: 0.02, minScale: 0.2, maxScale: 2,
    center: false, controls: true, progress: true, slideNumber: 'c/t',
    transition: SIN_MOVIMIENTO ? 'none' : 'fade', backgroundTransition: 'none', transitionSpeed: 'default',
    pdfSeparateFragments: false, pdfMaxPagesPerSlide: 1,
  }).then(() => {
    if (IMPRESION) {
      document.querySelectorAll('.reveal .fragment').forEach(f => f.classList.add('visible'));
      document.querySelectorAll('[data-grafica]').forEach(m => dibujarMarco(m, D));
    } else {
      dibujarEn(Reveal.getCurrentSlide(), D);
    }
  });
  Reveal.on('slidechanged', e => dibujarEn(e.currentSlide, D));
  Reveal.on('pdf-ready', () => document.querySelectorAll('[data-grafica]').forEach(m => dibujarMarco(m, D)));

  const alternar = () => {
    const oscuro = document.documentElement.classList.toggle('oscuro');
    localStorage.setItem('tema', oscuro ? 'oscuro' : 'claro');
    redibujarTodo(D);
    document.querySelectorAll('[data-componente="rasgos-notas"], [data-componente="conclusiones"]').forEach(el => COMPONENTES[el.dataset.componente](el, D));
  };
  document.querySelector('.alternar-tema').addEventListener('click', alternar);
  Reveal.addKeyBinding({ keyCode: 84, key: 'T', description: 'Cambiar papel / tinta' }, alternar);
}).catch(errorCarga);
})();
