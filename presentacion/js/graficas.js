/* =====================================================================
   Gráficas y componentes de la presentación.
   Todo se dibuja a partir de los JSON de data/ (generados por
   exportar_datos.py y calcular_puntajes.py). Ningún valor numérico de
   resultados está escrito a mano en este archivo.
   ===================================================================== */
(function () {
'use strict';

// ---------------------------------------------------------------- paleta
function paleta() {
  const s = getComputedStyle(document.documentElement);
  const v = n => s.getPropertyValue(n).trim();
  const oscuro = document.documentElement.classList.contains('oscuro');
  return {
    oscuro,
    papel: v('--papel'), papel2: v('--papel-2'), tinta: v('--tinta'), tintaSuave: v('--tinta-suave'),
    tenue: v('--tenue'), linea: v('--linea'), bermellon: v('--bermellon'), indigo: v('--indigo'), ocre: v('--ocre'),
    banda: v('--banda'),
  };
}

// Orden único de los modelos (por familia y, dentro de cada familia, por F1 en test)
const ORDEN = ['dispersa:svm:silabas', 'dispersa:lr:silabas', 'dispersa:nb:silabas', 'lenguaje:lm:caracteres',
               'densa:preentrenado:palabras', 'densa:word2vec:silabas', 'densa:fasttext:silabas',
               'base:lr:longitud', 'base:mayoritaria:-'];
const TIPO_A_MODELO = { svm: 'dispersa:svm:silabas', lr: 'dispersa:lr:silabas', nb: 'dispersa:nb:silabas',
  lm: 'lenguaje:lm:caracteres', preentrenado: 'densa:preentrenado:palabras', word2vec: 'densa:word2vec:silabas',
  fasttext: 'densa:fasttext:silabas' };
const FAMILIA = { disperso: 'Dispersos', lenguaje: 'Modelo de lenguaje', denso: 'Densos', base: 'Líneas base' };

// Tonos de tinta (dispersos y modelo de lenguaje), ocre (densos), gris discontinuo (líneas base)
function estiloModelo(clave) {
  const p = paleta();
  const claro = {
    'dispersa:svm:silabas': '#1B1A17', 'dispersa:lr:silabas': '#4D473F', 'dispersa:nb:silabas': '#8C8377',
    'lenguaje:lm:caracteres': '#6E5A4A',
    'densa:preentrenado:palabras': '#8A5F14', 'densa:word2vec:silabas': '#B58B3A', 'densa:fasttext:silabas': '#D4AE62',
    'base:lr:longitud': '#8E897F', 'base:mayoritaria:-': '#B3AEA3' };
  const oscuro = {
    'dispersa:svm:silabas': '#F2ECDF', 'dispersa:lr:silabas': '#CFC6B4', 'dispersa:nb:silabas': '#A39A89',
    'lenguaje:lm:caracteres': '#C9A98E',
    'densa:preentrenado:palabras': '#E6C47A', 'densa:word2vec:silabas': '#C2953F', 'densa:fasttext:silabas': '#94702D',
    'base:lr:longitud': '#8E897F', 'base:mayoritaria:-': '#6E6A62' };
  const simbolos = {
    'dispersa:svm:silabas': 'circle', 'dispersa:lr:silabas': 'square', 'dispersa:nb:silabas': 'diamond',
    'lenguaje:lm:caracteres': 'triangle-up', 'densa:preentrenado:palabras': 'circle', 'densa:word2vec:silabas': 'square',
    'densa:fasttext:silabas': 'diamond', 'base:lr:longitud': 'line-ew', 'base:mayoritaria:-': 'line-ew' };
  return { color: (p.oscuro ? oscuro : claro)[clave], simbolo: simbolos[clave],
           guion: clave.startsWith('base') ? 'dash' : 'solid' };
}

// ---------------------------------------------------------------- formatos
const f3 = v => Number(v).toFixed(3);
const f4 = v => Number(v).toFixed(4);
const pct1 = v => Number(v).toFixed(1).replace('.', '.') + ' %';
const miles = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const zh = s => `<span lang="zh-Hans">${esc(s)}</span>`;
const nombreModelo = (D, clave) => D.modelos.modelos[clave].nombre;
function fmtConfig(cfg) {
  const partes = [];
  for (const [k, v] of Object.entries(cfg || {})) {
    if (k === 'ngramas') partes.push(`n-gramas ${v[0]}–${v[1]}`);
    else if (k === 'alpha') partes.push(`α = ${v}`);
    else partes.push(`${k} = ${v}`);
  }
  return partes.length ? partes.join(', ') : 'sin hiperparámetros';
}

// ---------------------------------------------------------------- ayudantes
function layoutBase(p, el, extra) {
  const eje = {
    showgrid: false, zeroline: false, showline: true, linecolor: p.tintaSuave, linewidth: 1,
    ticks: 'outside', tickcolor: p.tintaSuave, ticklen: 5, tickfont: { size: 19, color: p.tintaSuave },
    title: { font: { size: 20, color: p.tintaSuave }, standoff: 12 },
  };
  const base = {
    width: el.clientWidth, height: el.clientHeight,
    paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
    font: { family: "'Noto Sans SC', 'Noto Sans CJK SC', sans-serif", size: 20, color: p.tinta },
    margin: { l: 90, r: 30, t: 20, b: 70 },
    hoverlabel: { bgcolor: p.papel, bordercolor: p.tintaSuave,
                  font: { family: "'Noto Sans SC', 'Noto Sans CJK SC', sans-serif", size: 19, color: p.tinta }, align: 'left' },
    showlegend: false, dragmode: false,
    xaxis: JSON.parse(JSON.stringify(eje)), yaxis: JSON.parse(JSON.stringify(eje)),
  };
  return combinar(base, extra || {});
}
function combinar(a, b) {
  for (const k of Object.keys(b)) {
    if (b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]) && a[k] && typeof a[k] === 'object') combinar(a[k], b[k]);
    else a[k] = b[k];
  }
  return a;
}
const CONFIG = { displayModeBar: false, responsive: false, scrollZoom: false, doubleClick: false };
function dibujar(el, trazas, layout) { return Plotly.react(el, trazas, layout, CONFIG); }

// Relleno de barra por clase: censurada = bermellón sólido; no censurada = índigo rayado
function barraClase(p, censurada) {
  return censurada
    ? { color: p.bermellon, line: { color: p.bermellon, width: 1.5 } }
    : { color: p.indigo, line: { color: p.indigo, width: 1.5 },
        pattern: { shape: '/', fgcolor: p.indigo, bgcolor: p.papel, size: 10, solidity: 0.32, fillmode: 'replace' } };
}

function tabla(marco, encabezados, filas, fuente) {
  const t = marco.querySelector('.tabla-datos');
  t.innerHTML = `<table><thead><tr>${encabezados.map(h => `<th>${h}</th>`).join('')}</tr></thead><tbody>` +
    filas.map(f => `<tr>${f.map(c => `<td>${c}</td>`).join('')}</tr>`).join('') +
    `</tbody></table>${fuente ? `<p class="fuente">Fuente: ${fuente}</p>` : ''}`;
}

function botones(cont, opciones, activo, alCambiar) {
  cont.innerHTML = '';
  for (const o of opciones) {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'boton'; b.textContent = o.etiqueta;
    b.setAttribute('aria-pressed', String(o.id === activo));
    if (o.desactivado) { b.disabled = true; b.title = o.titulo || ''; }
    b.addEventListener('click', () => {
      cont.querySelectorAll('.boton').forEach(x => x.setAttribute('aria-pressed', 'false'));
      b.setAttribute('aria-pressed', 'true');
      alCambiar(o.id);
    });
    cont.appendChild(b);
  }
}

// Tooltip propio para elementos SVG/HTML
function tooltip() { return document.querySelector('.tooltip-propio'); }
function mostrarTooltip(ev, html) {
  const t = tooltip(); t.innerHTML = html; t.hidden = false;
  const x = Math.min(ev.clientX + 16, window.innerWidth - t.offsetWidth - 10);
  const y = Math.min(ev.clientY + 16, window.innerHeight - t.offsetHeight - 10);
  t.style.left = x + 'px'; t.style.top = y + 'px';
}
function ocultarTooltip() { tooltip().hidden = true; }

// Glosas propias (solo para mostrar en tooltips)
const GLOSA = {
  '特色': 'característica («con características chinas»)', '共产党': 'Partido Comunista', '主席': 'presidente',
  '中共': 'PCCh', '毛': 'Mao', '公民': 'ciudadano', '文革': 'Revolución Cultural', '依法治国': 'gobernar según la ley',
  '体制': 'sistema (político)', '权力': 'poder', '贪腐': 'corrupción', '人民': 'pueblo', '民众': 'la población',
  '百姓': 'la gente común', '这件': 'este asunto', '真的': 'de verdad', '道德': 'moral', '行为': 'conducta',
  '伤害': 'daño', '幼儿园': 'jardín de niños', '底线': 'límite moral', '生活': 'vida', '市场': 'mercado', '怎么': 'cómo',
  '朝鲜': 'Corea del Norte', '强拆': 'demolición forzosa', '宪政': 'constitucionalismo', '天朝': '«el Imperio Celestial» (irónico)',
  '走狗': 'lacayo', '狗': 'perro', '自由派': 'liberales', '公知': '«intelectual público» (despectivo)', '党': 'partido',
  '水军': '«ejército de agua»: comentaristas pagados', '编辑': 'editor', '党们': 'partido (plural, irónico)',
  '培训': 'capacitación', '白': 'blanco', '粉红': 'rosa («pequeños rosas»: nacionalistas jóvenes)', '一批': 'un lote',
  '评员': 'comentarista (de 网评员)', '左': 'izquierda', '方便面': 'fideos instantáneos', '著名': 'famoso',
  '奴才': 'servil', '自干': 'voluntario (de 自干五)', '变成': 'convertirse', '支持': 'apoyar', '反对': 'oponerse',
  '五毛': '«cincuenta centavos»: comentaristas pagados', '五毛党': '«partido de los cincuenta centavos»',
};

// =====================================================================
// GRÁFICAS
// =====================================================================
const G = {};

// 1. Corpus por tema ------------------------------------------------------
G['corpus-temas'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const temas = D.corpus.temas;
  const categorias = [...new Set(temas.map(t => t.categoria))];
  const estado = marco._estado || (marco._estado = { cat: 'todas' });

  function pintar() {
    const ts = estado.cat === 'todas' ? temas : temas.filter(t => t.categoria === estado.cat);
    const x = ts.map(t => t.tema.replace('poisonous-milk-powder', 'poisonous-<br>milk-powder'));
    const hov = (t, c) => {
      const n = c ? t.censuradas : t.no_censuradas; const tot = t.censuradas + t.no_censuradas;
      return `<b>${t.tema}</b> · ${t.categoria}<br>${c ? 'Censuradas' : 'No censuradas'}: ${n} de ${tot} (${pct1(100 * n / tot)})`;
    };
    const trazas = [
      { type: 'bar', name: 'Censuradas', x, y: ts.map(t => t.censuradas), marker: barraClase(p, true),
        text: ts.map(t => t.censuradas), textposition: 'outside', textfont: { size: 18, color: p.tintaSuave },
        hovertext: ts.map(t => hov(t, true)), hoverinfo: 'text', cliponaxis: false },
      { type: 'bar', name: 'No censuradas', x, y: ts.map(t => t.no_censuradas), marker: barraClase(p, false),
        text: ts.map(t => t.no_censuradas), textposition: 'outside', textfont: { size: 18, color: p.tintaSuave },
        hovertext: ts.map(t => hov(t, false)), hoverinfo: 'text', cliponaxis: false },
    ];
    dibujar(el, trazas, layoutBase(p, el, {
      barmode: 'group', bargap: 0.28, bargroupgap: 0.06, showlegend: true,
      legend: { orientation: 'h', x: 1, xanchor: 'right', y: 1.08, font: { size: 19 } },
      margin: { l: 80, r: 10, t: 40, b: 70 },
      yaxis: { title: { text: 'publicaciones' }, rangemode: 'tozero' },
      xaxis: { tickfont: { size: 17 }, tickangle: 0 },
    }));
  }
  botones(marco.querySelector('.controles'),
    [{ id: 'todas', etiqueta: 'Todas' }, ...categorias.map(c => ({ id: c, etiqueta: c }))],
    estado.cat, c => { estado.cat = c; pintar(); });
  pintar();
  tabla(marco, ['Tema', 'Categoría', 'Censuradas', 'No censuradas', 'Total', '% censuradas'],
    temas.map(t => [t.tema, t.categoria, t.censuradas, t.no_censuradas, t.censuradas + t.no_censuradas,
      pct1(100 * t.censuradas / (t.censuradas + t.no_censuradas))]),
    'corpus_zh.csv (conteo por tema y etiqueta)');
};

// 2. U+200B ----------------------------------------------------------------
G['u200b'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const u = D.corpus.u200b;
  const filas = [{ c: false, d: u['0'], n: 'No censuradas' }, { c: true, d: u['1'], n: 'Censuradas' }];
  const trazas = filas.map(f => ({
    type: 'bar', x: [f.n], y: [f.d.pct], marker: barraClase(p, f.c), width: 0.55,
    text: [pct1(f.d.pct)], textposition: 'outside', textfont: { size: 30, color: p.tinta, family: "'Noto Serif SC', serif" },
    hovertext: [`<b>${f.n}</b><br>${f.d.con} de ${miles(f.d.total)} contienen U+200B<br>${f.d.pct.toFixed(3)} %`],
    hoverinfo: 'text', cliponaxis: false }));
  dibujar(el, trazas, layoutBase(p, el, {
    margin: { l: 80, r: 20, t: 40, b: 60 },
    yaxis: { title: { text: '% de publicaciones de la clase' }, range: [0, 100], ticksuffix: ' %' },
    xaxis: { tickfont: { size: 22, color: p.tinta } },
  }));
  tabla(marco, ['Clase', 'Con U+200B', 'Total', '%'],
    filas.map(f => [f.n, f.d.con, miles(f.d.total), f.d.pct.toFixed(3)]), 'corpus_zh.csv, columna texto_original');
};

// 3. fifty-cent -------------------------------------------------------------
G['fifty'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const fc = D.corpus.fifty_cent;
  const x = ['五毛党', '五毛 sin 党'];
  const fila = (k, c, nombre) => {
    const d = fc[k];
    const ys = [d.pct_wumaodang, d.pct_wumao_sin_dang];
    const ns = [d.wumaodang, d.wumao_sin_dang];
    return { type: 'bar', name: nombre, x, y: ys, marker: barraClase(p, c),
      text: ys.map(pct1), textposition: 'outside', textfont: { size: 26, color: p.tinta, family: "'Noto Serif SC', serif" },
      hovertext: ys.map((y, i) => `<b>${nombre}</b> que contienen ${x[i]}<br>${ns[i]} de ${d.total} (${y.toFixed(3)} %)`),
      hoverinfo: 'text', cliponaxis: false };
  };
  dibujar(el, [fila('no_censuradas', false, 'No censuradas'), fila('censuradas', true, 'Censuradas')],
    layoutBase(p, el, {
      barmode: 'group', bargap: 0.3, bargroupgap: 0.08, showlegend: true,
      legend: { orientation: 'h', x: 1, xanchor: 'right', y: 1.1, font: { size: 19 } },
      margin: { l: 80, r: 20, t: 50, b: 70 },
      yaxis: { title: { text: '% de publicaciones de la clase' }, range: [0, 100], ticksuffix: ' %' },
      xaxis: { tickfont: { size: 38, color: p.tinta, family: "'Noto Sans SC', sans-serif" } },
    }));
  tabla(marco, ['Clase', 'Total', 'Con 五毛党', 'Con 五毛 sin 党', 'Ninguna', '% 五毛党', '% 五毛 sin 党'],
    [['No censuradas', 'no_censuradas'], ['Censuradas', 'censuradas']].map(([n, k]) => {
      const d = fc[k];
      return [n, d.total, d.wumaodang, d.wumao_sin_dang, d.otras, d.pct_wumaodang.toFixed(3), d.pct_wumao_sin_dang.toFixed(3)];
    }), `corpus_zh.csv, tema fifty-cent (${fc.n_tema} publicaciones), columna texto_zh`);
};

// 4. F1 en test con IC --------------------------------------------------------
const METRICAS = [
  { id: 'f1_macro_test', etiqueta: 'F1 macro · test', ic: true },
  { id: 'f1_macro_val', etiqueta: 'F1 macro · val' },
  { id: 'exactitud', etiqueta: 'Exactitud · test' },
  { id: 'precision_censurado', etiqueta: 'Precisión (censurada) · test' },
  { id: 'exhaustividad_censurado', etiqueta: 'Exhaustividad (censurada) · test' },
];
G['f1'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const filas = Object.fromEntries(D.metricas.filas.map(r => [r.modelo, r]));
  const modelos = ORDEN.filter(m => !m.startsWith('base'));
  const estado = marco._estado || (marco._estado = { m: 'f1_macro_test' });
  const nota = marco.querySelector('.pie .nota');
  const notaBase = nota.dataset.base || (nota.dataset.base = nota.innerHTML);

  function pintar() {
    const met = METRICAS.find(m => m.id === estado.m);
    const x = modelos.map(m => nombreModelo(D, m).replace(' · ', '<br>'));
    const trazas = modelos.map((m, i) => {
      const r = filas[m]; const e = estiloModelo(m); const y = r[met.id];
      const t = { type: 'scatter', mode: 'markers+text', x: [x[i]], y: [y],
        marker: { color: e.color, symbol: e.simbolo, size: 22, line: { color: p.papel, width: 1.5 } },
        text: [f3(y)], textposition: 'middle right', textfont: { size: 20, color: p.tinta },
        hovertext: [`<b>${nombreModelo(D, m)}</b><br>${met.etiqueta}: ${f3(y)}` +
          (met.ic ? `<br>IC 95 %: ${f3(r.ic95_bajo)}–${f3(r.ic95_alto)}` : '') +
          `<br>Configuración: ${fmtConfig(r.config)}`],
        hoverinfo: 'text', cliponaxis: false };
      if (met.ic) t.error_y = { type: 'data', symmetric: false, array: [r.ic95_alto - y], arrayminus: [y - r.ic95_bajo],
                                color: e.color, thickness: 2.5, width: 12 };
      return t;
    });
    const base = ['base:lr:longitud', 'base:mayoritaria:-'].map(b => ({ b, y: filas[b][met.id] }));
    const minimo = Math.min(...base.map(b => b.y), ...modelos.map(m => filas[m][met.id]));
    const desde0 = minimo < 0.3;
    const rango = desde0 ? [-0.02, 1] : [0.3, 0.9];
    nota.innerHTML = notaBase.replace('Eje recortado: empieza en 0.30.', desde0 ? 'Eje desde 0.' : 'Eje recortado: empieza en 0.30.') +
      (met.ic ? '' : ' <b>Esta métrica no tiene IC.</b>');
    const shapes = [
      // separadores de familia
      ...[2.5, 3.5].map(xx => ({ type: 'line', xref: 'x', yref: 'paper', x0: xx, x1: xx, y0: 0, y1: 1,
        line: { color: p.tenue, width: 1, dash: 'dot' } })),
      ...base.map(({ b, y }) => ({ type: 'line', xref: 'paper', yref: 'y', x0: 0, x1: 1, y0: y, y1: y,
        line: { color: estiloModelo(b).color, width: 2.5, dash: 'dash' } })),
    ];
    const annotations = [
      ...[[1, 'Dispersos'], [3, 'Modelo de lenguaje'], [5, 'Densos']].map(([xx, t]) => ({
        x: xx, xref: 'x', y: 1.0, yref: 'paper', yanchor: 'bottom', text: t, showarrow: false,
        font: { size: 20, color: p.tenue } })),
      ...base.map(({ b, y }) => ({ x: 0.005, xref: 'paper', xanchor: 'left', y, yref: 'y', yanchor: 'bottom',
        text: `${nombreModelo(D, b)}: ${f3(y)}`, showarrow: false, font: { size: 18, color: p.tenue } })),
    ];
    // líneas base como trazas invisibles para tener tooltip
    trazas.push(...base.map(({ b, y }) => ({ type: 'scatter', mode: 'lines', x: [x[0], x[x.length - 1]], y: [y, y],
      line: { width: 14, color: 'rgba(0,0,0,0)' },
      hovertext: `<b>${nombreModelo(D, b)}</b> (línea base)<br>${met.etiqueta}: ${f3(y)}` +
        (met.ic ? `<br>IC 95 %: ${f3(filas[b].ic95_bajo)}–${f3(filas[b].ic95_alto)}` : ''), hoverinfo: 'text' })));
    dibujar(el, trazas, layoutBase(p, el, {
      margin: { l: 90, r: 30, t: 44, b: 80 }, shapes, annotations,
      yaxis: { title: { text: met.etiqueta }, range: rango, dtick: 0.1 },
      xaxis: { tickfont: { size: 19, color: p.tinta } },
    }));
  }
  botones(marco.querySelector('.controles'), METRICAS.map(m => ({ id: m.id, etiqueta: m.etiqueta })), estado.m,
    m => { estado.m = m; pintar(); });
  pintar();
  tabla(marco, ['Modelo', 'F1 val', 'F1 test', 'IC 95 %', 'Exactitud', 'Precisión (cens.)', 'Exhaustividad (cens.)'],
    ORDEN.map(m => { const r = filas[m]; return [nombreModelo(D, m), f3(r.f1_macro_val), f3(r.f1_macro_test),
      `${f3(r.ic95_bajo)}–${f3(r.ic95_alto)}`, f3(r.exactitud), f3(r.precision_censurado), f3(r.exhaustividad_censurado)]; }),
    'resultados/test_metricas.csv (evaluación final, v4)');
};

// 5. Mapa de calor de representación ----------------------------------------
G['representacion'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const R = D.representacion;
  const filas = ['svm', 'lr', 'nb', 'lm', 'preentrenado', 'word2vec', 'fasttext'];
  const cols = R.columnas;
  const y = filas.map(f => R.nombres_filas[f]);
  const x = cols.map(c => R.nombres_columnas[c]);
  const z = filas.map(f => cols.map(c => (R.valores[f][c] ? R.valores[f][c].f1 : null)));
  const vacias = filas.map(f => cols.map(c => (R.valores[f][c] ? null : 1)));
  const todos = z.flat().filter(v => v !== null);
  const zmin = Math.floor(Math.min(...todos) * 100) / 100, zmax = Math.ceil(Math.max(...todos) * 100) / 100;
  const escala = p.oscuro ? [[0, '#2A2721'], [1, '#EDE6D6']] : [[0, '#EFE8D9'], [1, '#1B1A17']];
  const hover = filas.map((f, i) => cols.map((c, j) => {
    const v = R.valores[f][c];
    return v ? `<b>${y[i]}</b> · ${x[j]}<br>F1 macro val: ${f4(v.f1)}<br>Configuración: ${fmtConfig(v.config)}`
             : `<b>${y[i]}</b> · ${x[j]}<br>No evaluada`;
  }));
  const trazas = [
    { type: 'heatmap', x, y, z: vacias, colorscale: [[0, p.linea], [1, p.linea]], showscale: false,
      hoverinfo: 'text', text: hover, xgap: 4, ygap: 4 },
    { type: 'heatmap', x, y, z, zmin, zmax, colorscale: escala, hoverinfo: 'text', text: hover, xgap: 4, ygap: 4,
      colorbar: { title: { text: 'F1 val', side: 'right', font: { size: 18 } }, thickness: 16, len: 0.8,
                  tickfont: { size: 16, color: p.tintaSuave }, outlinewidth: 0 } },
  ];
  const annotations = [];
  filas.forEach((f, i) => {
    const valores = cols.map(c => (R.valores[f][c] ? R.valores[f][c].f1 : -1));
    const mejor = Math.max(...valores);
    cols.forEach((c, j) => {
      const v = R.valores[f][c];
      const t = v ? (v.f1 - zmin) / (zmax - zmin) : 0;
      const claroSobreOscuro = p.oscuro ? t < 0.55 : t > 0.5;
      annotations.push({ x: x[j], y: y[i], xref: 'x', yref: 'y', showarrow: false,
        text: v ? (v.f1 === mejor ? `<b>${f4(v.f1)}</b>` : f4(v.f1)) : '—',
        font: { size: 22, color: v ? (claroSobreOscuro ? (p.oscuro ? '#EDE6D6' : '#F4EFE4') : (p.oscuro ? '#14130F' : '#1B1A17')) : p.tenue } });
    });
  });
  dibujar(el, trazas, layoutBase(p, el, {
    margin: { l: 250, r: 20, t: 10, b: 60 }, annotations,
    xaxis: { side: 'bottom', showline: false, ticks: '', tickfont: { size: 20, color: p.tinta } },
    yaxis: { autorange: 'reversed', showline: false, ticks: '', tickfont: { size: 20, color: p.tinta } },
  }));
  tabla(marco, ['Modelo', ...x], filas.map((f, i) => [y[i], ...cols.map(c => (R.valores[f][c] ? f4(R.valores[f][c].f1) : '—'))]),
    'resultados/clasicos_val.csv, vectores_val.csv y lenguaje_val.csv (máximo por modelo y unidad)');
};

// 6. ROC --------------------------------------------------------------------
G['roc'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const roc = D.roc;
  const disponibles = ORDEN.filter(m => roc.modelos[m]);
  const pendientes = ORDEN.filter(m => roc.pendientes && roc.pendientes[m]);
  const estado = marco._estado || (marco._estado = { foco: null });

  function pintar() {
    const lado = Math.min(el.clientHeight, el.clientWidth);
    const trazas = [{ type: 'scatter', mode: 'lines', x: [0, 1], y: [0, 1], name: 'Azar (AUC = 0.5)',
      line: { color: p.tenue, width: 1.5, dash: 'dot' }, hoverinfo: 'skip' }];
    for (const m of disponibles) {
      const r = roc.modelos[m]; const e = estiloModelo(m);
      const op = estado.foco && estado.foco !== m ? 0.12 : 1;
      trazas.push({ type: 'scatter', mode: 'lines', x: r.fpr, y: r.tpr, name: `${nombreModelo(D, m)} (AUC = ${f3(r.auc)})`,
        line: { color: e.color, width: estado.foco === m ? 5 : 3, dash: e.guion, shape: 'hv' }, opacity: op,
        hovertemplate: `<b>${nombreModelo(D, m)}</b><br>FPR %{x:.3f} · TPR %{y:.3f}<br>AUC ${f4(r.auc)}<extra></extra>` });
      trazas.push({ type: 'scatter', mode: 'markers', x: [r.punto_umbral.fpr], y: [r.punto_umbral.tpr], showlegend: false,
        marker: { color: e.color, size: 15, symbol: e.simbolo === 'line-ew' ? 'circle' : e.simbolo, line: { color: p.papel, width: 2 } },
        opacity: op,
        hovertemplate: `<b>${nombreModelo(D, m)}</b> · umbral ${r.umbral}<br>FPR %{x:.3f} · TPR %{y:.3f}<extra></extra>` });
    }
    dibujar(el, trazas, layoutBase(p, el, {
      width: el.clientWidth, height: el.clientHeight,
      showlegend: true,
      legend: { x: 1.02, xanchor: 'left', y: 0.5, yanchor: 'middle', font: { size: 20 }, itemclick: false, itemdoubleclick: false },
      margin: { l: 90, r: Math.max(30, el.clientWidth - lado - 20), t: 10, b: 70 },
      xaxis: { title: { text: 'tasa de falsos positivos' }, range: [-0.01, 1.01], dtick: 0.2, constrain: 'domain' },
      yaxis: { title: { text: 'tasa de verdaderos positivos (exhaustividad)' }, range: [-0.01, 1.01], dtick: 0.2,
               scaleanchor: 'x', scaleratio: 1 },
    }));
  }
  const nota = document.querySelector('[data-componente="roc-nota"]');
  nota.innerHTML = `Curvas recalculadas con <code>calcular_puntajes.py</code>: cada modelo reproduce el 100 % de sus predicciones de test y el AUC del reporte. ` +
    `Punto: umbral de cada modelo. Clic en un modelo para resaltarlo.` +
    (pendientes.length ? ` <span class="pendiente">PENDIENTE</span> ${pendientes.map(m => `${nombreModelo(D, m)} (${esc(roc.pendientes[m])})`).join('; ')}.` : '');
  const ops = [{ id: null, etiqueta: 'Todos' }, ...disponibles.map(m => ({ id: m, etiqueta: nombreModelo(D, m) })),
    ...pendientes.map(m => ({ id: 'p:' + m, etiqueta: 'Preentrenado · PENDIENTE', desactivado: true,
                              titulo: roc.pendientes[m] }))];
  botones(marco.querySelector('.controles'), ops, estado.foco, id => { estado.foco = id; pintar(); });
  pintar();
  if (!el._eventos) {
    el._eventos = true;
    el.on('plotly_legendclick', ev => {
      const t = ev.data[ev.curveNumber];
      const m = disponibles.find(mm => t.name && t.name.startsWith(nombreModelo(D, mm)));
      estado.foco = estado.foco === m ? null : (m || null);
      marco.querySelectorAll('.controles .boton').forEach((b, i) => b.setAttribute('aria-pressed',
        String(ops[i] && ops[i].id === estado.foco)));
      pintar(); return false;
    });
  }
  tabla(marco, ['Modelo', 'AUC (recalculado)', 'Umbral', 'FPR en el umbral', 'TPR en el umbral', 'Reproduce predicciones'],
    [...disponibles.map(m => { const r = roc.modelos[m];
      return [nombreModelo(D, m), f4(r.auc), r.umbral, f3(r.punto_umbral.fpr), f3(r.punto_umbral.tpr), (100 * r.reproduce_predicciones).toFixed(1) + ' %']; }),
     ...pendientes.map(m => [nombreModelo(D, m), '<span class="pendiente">PENDIENTE</span>', '', '', '', esc(roc.pendientes[m])])],
    'data/roc.json (calcular_puntajes.py, mismo procedimiento que analisis_final.ipynb)');
};

// 7. McNemar ------------------------------------------------------------------
function nombreClave(D, clave) {
  if (D.modelos.modelos[clave]) return nombreModelo(D, clave);
  const [, tipo, rep] = clave.split(':');
  const n = { svm: 'SVM', lr: 'LR', nb: 'NB', lm: 'Modelo de lenguaje', preentrenado: 'FastText preentrenado',
    word2vec: 'Word2Vec propio', fasttext: 'FastText propio' }[tipo] || tipo;
  const r = { silabas: 'sílabas', caracteres: 'caracteres', palabras: 'palabras' }[rep] || rep;
  return `${n} · ${r}`;
}
G['mcnemar'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const v4 = D.mcnemar.v4;
  document.querySelector('[data-componente="mcnemar-conclusion"]').innerHTML =
    `${nombreClave(D, v4.modelo_a)} acierta sola en <b>${v4.solo_a_acierta}</b> publicaciones y ${nombreClave(D, v4.modelo_b)} en <b>${v4.solo_b_acierta}</b>: diferencia significativa al 5 % (p = ${v4.p_valor}).`;
  const v2 = D.mcnemar.v2, v3 = D.mcnemar.v3;
  document.querySelector('[data-componente="mcnemar-nota"]').innerHTML =
    `Mejor disperso contra mejor denso, ambos elegidos en val (v4). Con otras particiones: p = ${v2.p_valor} (v2) y p = ${v3.p_valor} (v3): <b>en el límite del 5 %</b>.`;
  const y = [`Solo ${nombreClave(D, v4.modelo_a).replace(' · ', '<br>')}`, `Solo ${nombreClave(D, v4.modelo_b).replace(' · ', '<br>')}`];
  const xs = [v4.solo_a_acierta, v4.solo_b_acierta];
  const claves = [v4.modelo_a, v4.modelo_b];
  const trazas = [{ type: 'bar', orientation: 'h', y, x: xs, width: 0.55,
    marker: { color: claves.map(k => estiloModelo(k).color) },
    text: xs.map(String), textposition: 'outside', textfont: { size: 34, color: p.tinta, family: "'Noto Serif SC', serif" },
    hovertext: claves.map((k, i) => `<b>${nombreClave(D, k)}</b><br>acierta en ${xs[i]} publicaciones de test que el otro modelo falla`),
    hoverinfo: 'text', cliponaxis: false }];
  dibujar(el, trazas, layoutBase(p, el, {
    margin: { l: 320, r: 70, t: 60, b: 70 },
    xaxis: { title: { text: 'publicaciones de test que solo ese modelo acierta' }, rangemode: 'tozero' },
    yaxis: { autorange: 'reversed', tickfont: { size: 20, color: p.tinta } },
    annotations: [{ x: 1, xref: 'paper', xanchor: 'right', y: 1.02, yref: 'paper', yanchor: 'bottom', showarrow: false,
      text: `McNemar · p = ${v4.p_valor}`, font: { size: 30, color: p.tinta, family: "'Noto Serif SC', serif" } }],
  }));
  tabla(marco, ['Versión', 'Modelo A', 'Modelo B', 'Solo A acierta', 'Solo B acierta', 'p'],
    ['v2', 'v3', 'v4'].map(v => { const r = D.mcnemar[v];
      return [v, nombreClave(D, r.modelo_a), nombreClave(D, r.modelo_b), r.solo_a_acierta, r.solo_b_acierta, r.p_valor]; }),
    'resultados/test_mcnemar.csv, resultados/v2/ y resultados/v3/');
};

// 8. Estabilidad entre particiones -------------------------------------------
G['estabilidad'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const E = D.estabilidad;
  const filas = ['svm', 'lr', 'nb', 'lm', 'preentrenado', 'word2vec', 'fasttext'].map(t => E.filas.find(f => f.tipo === t));
  const y = filas.map(f => f.nombre);
  const trazas = [];
  const versiones = [['v2', 'circle-open'], ['v3', 'square-open'], ['v4', 'circle']];
  filas.forEach((f, i) => {
    const e = estiloModelo(TIPO_A_MODELO[f.tipo]);
    const vals = versiones.map(([v]) => f.versiones[v].f1);
    trazas.push({ type: 'scatter', mode: 'lines', x: [Math.min(...vals), Math.max(...vals)], y: [y[i], y[i]],
      line: { color: e.color, width: 4 }, opacity: 0.45, hoverinfo: 'skip', showlegend: false });
  });
  versiones.forEach(([v, s]) => {
    trazas.push({ type: 'scatter', mode: 'markers', name: `${v} (semilla ${E.semillas[v]})`, x: filas.map(f => f.versiones[v].f1), y,
      marker: { symbol: s, size: v === 'v4' ? 20 : 17, color: filas.map(f => estiloModelo(TIPO_A_MODELO[f.tipo]).color),
                line: { width: 3, color: filas.map(f => estiloModelo(TIPO_A_MODELO[f.tipo]).color) } },
      hovertext: filas.map(f => `<b>${f.nombre}</b> · ${v} (semilla ${E.semillas[v]})<br>F1 test: ${f3(f.versiones[v].f1)}<br>Representación: ${f.versiones[v].representacion}`),
      hoverinfo: 'text', showlegend: true });
  });
  const xmax = Math.max(...filas.flatMap(f => Object.values(f.versiones).map(v => v.f1)));
  const annotations = filas.map((f, i) => ({ x: xmax + 0.012, y: y[i], xref: 'x', yref: 'y', xanchor: 'left', showarrow: false,
    text: `rango ${f3(f.rango)}`, font: { size: 18, color: p.tenue } }));
  dibujar(el, trazas, layoutBase(p, el, {
    showlegend: true, legend: { orientation: 'h', x: 0, y: 1.02, yanchor: 'bottom', font: { size: 18 }, itemclick: false, itemdoubleclick: false },
    margin: { l: 230, r: 20, t: 50, b: 70 }, annotations,
    xaxis: { title: { text: 'F1 macro en test (eje recortado)' }, range: [0.62, xmax + 0.07], dtick: 0.05 },
    yaxis: { autorange: 'reversed', tickfont: { size: 19, color: p.tinta } },
  }));
  tabla(marco, ['Modelo', 'v2 (43)', 'v3 (2029)', 'v4 (2049)', 'Rango'],
    filas.map(f => [f.nombre, ...['v2', 'v3', 'v4'].map(v => `${f3(f.versiones[v].f1)} <small>${f.versiones[v].representacion}</small>`), f3(f.rango)]),
    'resultados/v2/, resultados/v3/ y resultados/test_metricas.csv');
};

// 9. Robustez y atajos de captura -------------------------------------------
G['robustez'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const cv = Object.fromEntries(D.robustez.cv.map(r => [r.modelo, r]));
  const ctl = Object.fromEntries(D.robustez.controles.map(r => [r.control, r]));
  const filas = [
    { n: 'Caracteres sobre el texto crudo (con U+200B)', r: ctl['caracteres sobre texto_original (con U+200B)'], tipo: 'control' },
    { n: 'Caracteres sobre el texto limpio (sin U+200B)', r: ctl['caracteres sobre texto_zh (sin U+200B)'], tipo: 'control' },
    { n: 'LR · sílabas', r: cv['dispersa:lr:silabas'], tipo: 'modelo', m: 'dispersa:lr:silabas' },
    { n: 'Mejor disperso (control)', r: ctl['mejor disperso'], tipo: 'control' },
    { n: 'Mejor disperso sin términos de plataforma', r: ctl['mejor disperso sin términos de plataforma'], tipo: 'control' },
    { n: 'Solo la bandera U+200B', r: ctl['solo bandera U+200B'], tipo: 'atajo' },
    { n: 'FastText preentrenado · palabras', r: cv['densa:preentrenado:palabras'], tipo: 'modelo', m: 'densa:preentrenado:palabras' },
    { n: 'Modelo de lenguaje · caracteres', r: cv['lenguaje:lm:caracteres'], tipo: 'modelo', m: 'lenguaje:lm:caracteres' },
    { n: 'Regla de palabras políticas', r: ctl['regla de palabras políticas'], tipo: 'regla' },
  ];
  const y = filas.map(f => (f.tipo === 'atajo' ? `<b>${f.n}</b>` : f.n));
  const color = f => (f.m ? estiloModelo(f.m).color : p.tinta);
  const simbolo = f => ({ modelo: f.m ? estiloModelo(f.m).simbolo : 'circle', control: 'diamond-open', atajo: 'x', regla: 'circle-open' }[f.tipo]);
  const trazas = filas.map((f, i) => ({ type: 'scatter', mode: 'markers', x: [f.r.f1_media], y: [y[i]],
    error_x: { type: 'data', array: [f.r.f1_desv], color: color(f), thickness: 2.5, width: 8 },
    marker: { color: color(f), symbol: simbolo(f), size: f.tipo === 'atajo' ? 22 : 19, line: { width: 3, color: color(f) } },
    hovertext: [`<b>${f.n}</b><br>F1 macro: ${f3(f.r.f1_media)} ± ${f3(f.r.f1_desv)}`], hoverinfo: 'text', cliponaxis: false }));
  const etiquetas = filas.map((f, i) => ({ x: f.r.f1_media + f.r.f1_desv + 0.006, y: y[i], xref: 'x', yref: 'y', xanchor: 'left',
    showarrow: false, text: f3(f.r.f1_media), font: { size: 19, color: p.tinta } }));
  const lon = cv['base:lr:longitud'], may = cv['base:mayoritaria:-'];
  const base = [[lon, 'Solo longitud', 'base:lr:longitud'], [may, 'Clase mayoritaria', 'base:mayoritaria:-']];
  const shapes = base.map(([r, , k]) => ({ type: 'line', xref: 'x', yref: 'paper', x0: r.f1_media, x1: r.f1_media, y0: 0, y1: 1,
    line: { color: estiloModelo(k).color, width: 2.5, dash: 'dash' } }));
  shapes.push({ type: 'rect', xref: 'x', yref: 'paper', x0: lon.f1_media - lon.f1_desv, x1: lon.f1_media + lon.f1_desv, y0: 0, y1: 1,
    fillcolor: estiloModelo('base:lr:longitud').color, opacity: 0.1, line: { width: 0 } });
  const annotations = base.map(([r, n]) => ({ x: r.f1_media, xref: 'x', y: 1, yref: 'paper', yanchor: 'bottom', showarrow: false,
    text: `${n} (CV): ${f3(r.f1_media)}`, font: { size: 18, color: p.tenue } }));
  dibujar(el, trazas, layoutBase(p, el, {
    margin: { l: 520, r: 40, t: 40, b: 70 }, shapes, annotations: [...annotations, ...etiquetas],
    xaxis: { title: { text: 'F1 macro (validación cruzada, train + val)' }, range: [0.3, 0.9], dtick: 0.1 },
    yaxis: { autorange: 'reversed', tickfont: { size: 20, color: p.tinta } },
  }));
  tabla(marco, ['Fila', 'Tipo', 'F1 media', 'Desv. estándar'],
    [...filas.map(f => [f.n, f.tipo, f3(f.r.f1_media), f3(f.r.f1_desv)]),
     ...base.map(([r, n]) => [n + ' (CV)', 'línea base', f3(r.f1_media), f3(r.f1_desv)])],
    'resultados/robustez_cv.csv y resultados/robustez_controles.csv');
};

// 10. Dejar un tema fuera ------------------------------------------------------
G['tema-fuera'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const T = D.temas;
  const estado = marco._estado || (marco._estado = { m: 'dispersa:lr:silabas' });

  function pintar() {
    const m = estado.m; const e = estiloModelo(m);
    const y = T.filas.map(f => `${f.tema} <span style="font-size:15px">(n = ${f.n_test})</span>`);
    const opac = T.filas.map(f => (f.n_test <= 10 ? 0.32 : 1));
    const trazas = [];
    T.filas.forEach((f, i) => {
      trazas.push({ type: 'scatter', mode: 'lines', x: [f.test[m], f.fuera[m].f1], y: [y[i], y[i]],
        line: { color: e.color, width: 4 }, opacity: 0.45 * opac[i], hoverinfo: 'skip', showlegend: false });
    });
    trazas.push({ type: 'scatter', mode: 'markers', name: 'Test (partición aleatoria)', x: T.filas.map(f => f.test[m]), y,
      marker: { symbol: 'circle-open', size: 20, color: e.color, line: { width: 3, color: e.color }, opacity: opac },
      hovertext: T.filas.map(f => `<b>${f.tema}</b> · ${nombreModelo(D, m)}<br>F1 en test (partición aleatoria): ${f3(f.test[m])}<br>${f.n_test} publicaciones de test (${f.censurados_test} censuradas)`),
      hoverinfo: 'text' });
    trazas.push({ type: 'scatter', mode: 'markers+text', name: 'Tema fuera del entrenamiento', x: T.filas.map(f => f.fuera[m].f1), y,
      marker: { symbol: 'circle', size: 20, color: e.color, opacity: opac },
      text: T.filas.map(f => f3(f.fuera[m].f1)), textposition: 'bottom center', textfont: { size: 16, color: p.tenue },
      hovertext: T.filas.map(f => `<b>${f.tema}</b> · ${nombreModelo(D, m)}<br>F1 con el tema fuera: ${f3(f.fuera[m].f1)}<br>${f.fuera[m].publicaciones} publicaciones del tema evaluadas`),
      hoverinfo: 'text' });
    const ref = T.referencia_longitud_cv;
    dibujar(el, trazas, layoutBase(p, el, {
      showlegend: true, legend: { orientation: 'h', x: 1, xanchor: 'right', y: 1.02, yanchor: 'bottom', font: { size: 18 }, itemclick: false, itemdoubleclick: false },
      margin: { l: 330, r: 30, t: 50, b: 70 },
      shapes: [{ type: 'line', xref: 'x', yref: 'paper', x0: ref.f1_media, x1: ref.f1_media, y0: 0, y1: 1,
                 line: { color: estiloModelo('base:lr:longitud').color, width: 2.5, dash: 'dash' } }],
      annotations: [{ x: ref.f1_media, xref: 'x', y: 1, yref: 'paper', yanchor: 'bottom', xanchor: 'right', showarrow: false,
                      text: `solo longitud (CV): ${f3(ref.f1_media)} `, font: { size: 17, color: p.tenue } }],
      xaxis: { title: { text: 'F1 macro' }, range: [0.3, 1.03], dtick: 0.1 },
      yaxis: { autorange: 'reversed', tickfont: { size: 20, color: p.tinta } },
    }));
  }
  botones(marco.querySelector('.controles'), T.modelos.map(m => ({ id: m, etiqueta: nombreModelo(D, m) })), estado.m,
    m => { estado.m = m; pintar(); });
  pintar();
  tabla(marco, ['Tema', 'n test', ...T.modelos.flatMap(m => [`${nombreModelo(D, m)} · test`, `${nombreModelo(D, m)} · fuera`])],
    T.filas.map(f => [f.tema, f.n_test, ...T.modelos.flatMap(m => [f3(f.test[m]), f3(f.fuera[m].f1)])]),
    'resultados/test_por_tema.csv y resultados/robustez_temas.csv; línea de referencia: robustez_cv.csv');
};

// 11. Aciertos y errores por tema --------------------------------------------
G['errores-tema'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const E = D.errores;
  const y = E.por_tema.map(t => t.tema);
  const celdas = [
    { k: 'VN', n: 'VN · no censurada, acierto', marker: barraClase(p, false) },
    { k: 'FP', n: 'FP · no censurada predicha censurada', marker: { color: p.banda, line: { color: p.banda, width: 1.5 },
        pattern: { shape: '/', fgcolor: p.banda, bgcolor: p.papel, size: 10, solidity: 0.45, fillmode: 'replace' } } },
    { k: 'FN', n: 'FN · censurada predicha no censurada', marker: { color: p.banda, line: { color: p.banda, width: 1.5 } } },
    { k: 'VP', n: 'VP · censurada, acierto', marker: barraClase(p, true) },
  ];
  const trazas = celdas.map(c => ({ type: 'bar', orientation: 'h', name: c.n, y, x: E.por_tema.map(t => 100 * t[c.k] / t.n),
    marker: c.marker,
    hovertext: E.por_tema.map(t => `<b>${t.tema}</b><br>${c.n}: ${t[c.k]} de ${t.n} (${pct1(100 * t[c.k] / t.n)})`),
    hoverinfo: 'text' }));
  dibujar(el, trazas, layoutBase(p, el, {
    barmode: 'stack', bargap: 0.3, showlegend: true,
    legend: { orientation: 'h', x: 0, y: -0.14, font: { size: 18 }, traceorder: 'normal', itemclick: false, itemdoubleclick: false },
    margin: { l: 250, r: 20, t: 10, b: 110 },
    xaxis: { title: { text: '% de las publicaciones del tema en test' }, range: [0, 100], ticksuffix: ' %' },
    yaxis: { autorange: 'reversed', tickfont: { size: 20, color: p.tinta } },
  }));
  tabla(marco, ['Tema', 'n', 'VN', 'FP', 'FN', 'VP'], E.por_tema.map(t => [t.tema, t.n, t.VN, t.FP, t.FN, t.VP]),
    'resultados/test_predicciones.csv (LR · sílabas)');
};

// 12. Rasgos P3 -----------------------------------------------------------------
G['rasgos'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const R = D.rasgos;
  const esperado = D.esperado.rasgos;
  const estado = marco._estado || (marco._estado = { vista: 'citados' });
  const subdominios = Object.keys(R.lambda_palabras);
  const N = 14;

  function listas() {
    const cons = R.consistentes;
    if (estado.vista === 'citados') {
      const sel = (lista, clase) => cons.filter(r => r.clase === clase && lista.includes(r.termino))
        .map(r => ({ termino: r.termino, lambda: r.lambda_media, extra: `${r.categorias} categorías` }));
      return { c: sel(esperado.consistentes_censurado, 'censurado'), n: sel(esperado.consistentes_no_censurado, 'no censurado'),
               titulo: `Selección citada en el reporte de los términos consistentes (hay ${cons.filter(r => r.clase === 'censurado').length} hacia censurada y ${cons.filter(r => r.clase === 'no censurado').length} hacia no censurada; λ media entre categorías)` };
    }
    if (estado.vista === 'consistentes') {
      const sel = clase => cons.filter(r => r.clase === clase).slice(0, N)
        .map(r => ({ termino: r.termino, lambda: r.lambda_media, extra: `${r.categorias} categorías` }));
      return { c: sel('censurado'), n: sel('no censurado'), titulo: `Todos los consistentes: los ${N} de mayor |λ| media por clase` };
    }
    const L = R.lambda_palabras[estado.vista];
    const sel = clase => L[clase].slice(0, N).map(r => ({ termino: r.termino, lambda: r.lambda, extra: '' }));
    return { c: sel('censurado'), n: sel('no censurado'),
             titulo: `${estado.vista === 'todas' ? 'Todo el corpus' : estado.vista}: los ${N} de mayor |λ| por clase` };
  }

  function pintar() {
    const L = listas();
    marco.querySelector('[data-componente="rasgos-conclusion"]').innerHTML = `<b>${L.titulo}.</b> Pasa el cursor para ver la glosa.`;
    const orden = arr => [...arr].sort((a, b) => Math.abs(b.lambda) - Math.abs(a.lambda));
    const c = orden(L.c), n = orden(L.n);
    const hov = (r, clase) => `<b>${esc(r.termino)}</b>${GLOSA[r.termino] ? ' · ' + GLOSA[r.termino] : ''}<br>λ = ${r.lambda}${r.extra ? '<br>' + r.extra : ''}<br>apunta a: ${clase}`;
    const trazas = [
      { type: 'bar', orientation: 'h', x: c.map(r => r.lambda), y: c.map(r => r.termino), xaxis: 'x', yaxis: 'y',
        marker: barraClase(p, true), hovertext: c.map(r => hov(r, 'censurada')), hoverinfo: 'text' },
      { type: 'bar', orientation: 'h', x: n.map(r => -r.lambda), y: n.map(r => r.termino), xaxis: 'x2', yaxis: 'y2',
        marker: barraClase(p, false), hovertext: n.map(r => hov(r, 'no censurada')), hoverinfo: 'text' },
    ];
    const maxL = Math.max(...c.map(r => r.lambda), ...n.map(r => -r.lambda)) * 1.05;
    const ejeY = { autorange: 'reversed', tickfont: { size: 28, color: p.tinta, family: "'Noto Sans SC', sans-serif" },
                   showline: false, ticks: '', tickmode: 'array' };
    const plantilla = layoutBase(p, el);
    const lay = layoutBase(p, el, {
      margin: { l: 130, r: 20, t: 50, b: 70 }, bargap: 0.28,
      xaxis: { domain: [0, 0.42], range: [0, maxL], title: { text: 'λ (hacia censurada)' } },
      xaxis2: combinar(JSON.parse(JSON.stringify(plantilla.xaxis)),
        { domain: [0.58, 1], range: [0, maxL], anchor: 'y2', title: { text: '−λ (hacia no censurada)' } }),
      yaxis: Object.assign({}, ejeY, { anchor: 'x', tickvals: c.map(r => r.termino), ticktext: c.map(r => r.termino) }),
      yaxis2: combinar(JSON.parse(JSON.stringify(plantilla.yaxis)), Object.assign({}, ejeY, { anchor: 'x2', tickvals: n.map(r => r.termino), ticktext: n.map(r => r.termino) })),
      annotations: [
        { x: 0, xref: 'paper', y: 1.02, yref: 'paper', yanchor: 'bottom', xanchor: 'left', showarrow: false, text: '<b>Censurada</b>', font: { size: 22, color: p.bermellon } },
        { x: 0.58, xref: 'paper', y: 1.02, yref: 'paper', yanchor: 'bottom', xanchor: 'left', showarrow: false, text: '<b>No censurada</b>', font: { size: 22, color: p.indigo } },
      ],
    });
    dibujar(el, trazas, lay);
    tabla(marco, ['Clase', 'Término', 'λ', 'Detalle'],
      [...c.map(r => ['censurada', zh(r.termino), r.lambda, r.extra]), ...n.map(r => ['no censurada', zh(r.termino), r.lambda, r.extra])],
      estado.vista === 'citados' || estado.vista === 'consistentes' ? 'resultados/rasgos_consistentes.csv' : 'resultados/rasgos_lambda.csv (palabras)');
  }
  botones(marco.querySelector('.controles'),
    [{ id: 'citados', etiqueta: 'Citados en el reporte' }, { id: 'consistentes', etiqueta: 'Todos los consistentes' },
     ...subdominios.map(s => ({ id: s, etiqueta: s === 'todas' ? 'Todo el corpus' : s }))],
    estado.vista, v => { estado.vista = v; pintar(); });
  pintar();
};

// 13. Colocaciones (red SVG) -------------------------------------------------------
G['colocaciones'] = function (marco, D) {
  const p = paleta();
  const el = marco.querySelector('.lienzo');
  const nodo = '五毛';
  const datos = D.colocaciones[nodo];
  const citados = D.esperado.colocaciones_wumao;
  const W = el.clientWidth, H = el.clientHeight;
  const cx = W / 2, cy = H / 2;
  const lados = [['censurado', -1, p.bermellon, ''], ['no censurado', 1, p.indigo, '9 7']];
  const todosMi = [...datos.censurado, ...datos['no censurado']].map(r => r.mi);
  const miMax = Math.max(...todosMi), miMin = Math.min(...todosMi);
  const grosor = mi => 1.5 + 8 * (mi - miMin) / (miMax - miMin);
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Colocativos de 五毛 por clase">`;
  let nodos = '';
  for (const [clase, dir, color, guion] of lados) {
    const lista = datos[clase];
    const xs = cx + dir * W * 0.36;
    const paso = (H - 60) / lista.length;
    lista.forEach((r, i) => {
      const yy = 30 + paso * (i + 0.5);
      const cit = citados[clase].includes(r.termino);
      svg += `<path class="enlace" data-t="${esc(r.termino)}" d="M${cx + dir * 70} ${cy} C ${cx + dir * W * 0.2} ${cy}, ${xs - dir * W * 0.12} ${yy}, ${xs - dir * 14} ${yy}" stroke="${color}" stroke-width="${grosor(r.mi)}" stroke-dasharray="${guion}" fill="none"/>`;
      nodos += `<g class="nodo-c${cit ? ' citado' : ''}" data-t="${esc(r.termino)}" data-clase="${clase}" data-mi="${r.mi}" transform="translate(${xs} ${yy})">
        <rect x="${dir < 0 ? -150 : -10}" y="-24" width="160" height="48" fill="transparent"/>
        <text x="${dir * 4}" y="11" text-anchor="${dir < 0 ? 'end' : 'start'}" font-size="${cit ? 36 : 30}" lang="zh-Hans" fill="${cit ? color : p.tinta}">${esc(r.termino)}</text>
        <text x="${dir * 4 + (dir < 0 ? -1 : 1) * (cit ? 36 : 30) * r.termino.length + dir * 10}" y="9" text-anchor="${dir < 0 ? 'end' : 'start'}" font-size="16" fill="${p.tenue}">${r.mi}</text>
      </g>`;
    });
  }
  svg += nodos;
  svg += `<g transform="translate(${cx} ${cy})"><rect x="-66" y="-44" width="132" height="88" fill="${p.papel}" stroke="${p.tinta}" stroke-width="2"/>
    <text y="18" text-anchor="middle" font-size="50" font-weight="700" lang="zh-Hans" fill="${p.tinta}" font-family="'Noto Serif SC', serif">${nodo}</text></g>`;
  svg += `<text x="${cx - W * 0.36}" y="${H - 2}" text-anchor="middle" font-size="20" fill="${p.bermellon}" font-weight="700">en publicaciones censuradas</text>`;
  svg += `<text x="${cx + W * 0.36}" y="${H - 2}" text-anchor="middle" font-size="20" fill="${p.indigo}" font-weight="700">en no censuradas</text>`;
  svg += '</svg>';
  el.innerHTML = svg;
  el.querySelectorAll('.nodo-c').forEach(g => {
    g.addEventListener('mousemove', ev => {
      const t = g.dataset.t;
      el.querySelectorAll('.enlace, .nodo-c').forEach(x => x.classList.toggle('atenuado', x.dataset.t !== t));
      mostrarTooltip(ev, `<b lang="zh-Hans" style="font-size:22px">${esc(t)}</b>${GLOSA[t] ? ' · ' + GLOSA[t] : ''}<br>Información mutua con ${nodo}: ${g.dataset.mi}<br>Clase: ${g.dataset.clase}`);
    });
    g.addEventListener('mouseleave', () => { el.querySelectorAll('.atenuado').forEach(x => x.classList.remove('atenuado')); ocultarTooltip(); });
  });
  tabla(marco, ['Clase', 'Colocativo', 'Información mutua', 'Citado en el reporte'],
    lados.flatMap(([clase]) => datos[clase].map(r => [clase, zh(r.termino), r.mi, citados[clase].includes(r.termino) ? 'sí' : ''])),
    'resultados/rasgos_colocaciones.csv (tipo = colocativo, nodo = 五毛)');
};

// =====================================================================
// COMPONENTES (HTML)
// =====================================================================
const C = {};

C['kpis-corpus'] = function (el, D) {
  const c = D.corpus;
  el.innerHTML = [
    [miles(c.total), 'publicaciones (2012–2017)'],
    [pct1(c.pct_censuradas), `censuradas (${c.censuradas})`],
    ['8 · 4', 'temas · categorías'],
    [`${miles(c.particiones.train)} / ${c.particiones.val} / ${c.particiones.test}`, `train / val / test (se quitaron ${c.casi_duplicados.n} casi duplicados)`],
  ].map(([b, s]) => `<div class="kpi"><b>${b}</b><span>${s}</span></div>`).join('');
};

C['explorador'] = function (el, D) {
  el.innerHTML = D.ejemplos.corpus.map(e => `
    <div class="ejemplo" tabindex="0">
      <div class="meta"><span class="chip ${e.censurada ? 'cens' : 'nocens'}">${e.censurada ? 'censurada' : 'no censurada'}</span>
        <span class="chip neutro">${e.tema}</span></div>
      <div class="texto" lang="zh-Hans"><span class="censura">${esc(e.texto)}</span></div>
      <div class="trad"><span class="censura">${esc(e.traduccion)}</span></div>
    </div>`).join('');
  el.querySelectorAll('.ejemplo').forEach(x => {
    const on = () => x.querySelectorAll('.censura').forEach(s => s.classList.add('revelado'));
    const off = () => x.querySelectorAll('.censura').forEach(s => s.classList.remove('revelado'));
    x.addEventListener('mouseenter', on); x.addEventListener('mouseleave', off);
    x.addEventListener('focus', on); x.addEventListener('blur', off);
  });
};

const DETALLE_PIPELINE = {
  datos: { t: 'Corpus de Ng et al. (2018)', s: 'data_nlp4if_2018/', e: '16 CSV: 8 temas × {censurado, no censurado}', o: '—',
    d: 'Publicaciones de 2012–2017 recuperadas por palabra clave. No censuradas: Sina Weibo; censuradas: FreeWeibo y WeiboScope.' },
  consolidacion: { t: 'Consolidación', s: 'consolidacion.py', e: 'data_nlp4if_2018/*.csv', o: 'corpus_zh.csv',
    d: 'Une los 16 CSV, quita U+200B y espacios de los extremos, elimina vacíos, etiquetas contradictorias y duplicados.' },
  particion: { t: 'Partición estratificada', s: 'particion.py', e: 'corpus_zh.csv', o: 'particiones/train, val, test',
    d: 'Aleatoria, estratificada por clase y tema (70/15/15), semilla 2049.' },
  fuga: { t: 'Casi duplicados', s: 'fuga.py --excluir', e: 'particiones/', o: 'resultados/casi_duplicados.csv',
    d: 'Similitud ≥ 0.9 entre particiones: quita de val y test los reenvíos de publicaciones de train.' },
  clasicos: { t: 'Modelos clásicos', p: 'P1', s: 'clasicos.py', e: 'train (ajuste), val (elección)', o: 'resultados/clasicos_val.csv',
    d: 'Palabras, caracteres, sílabas y bigramas de sílabas. Naive Bayes (conteos), LR y SVM lineal (TF-IDF sublineal), n-gramas hasta 3, rejilla de α y C.' },
  lenguaje: { t: 'Modelo de lenguaje por clase', p: 'P1', s: 'lenguaje.py', e: 'train, val', o: 'resultados/lenguaje_val.csv',
    d: 'n-gramas de caracteres por clase con suavizado add-k (n = 1–3; k = 0.01–5). Clase = argmax log P(c) + log P(texto | c).' },
  vectores: { t: 'Vectores de palabras', p: 'P2', s: 'vectores.py', e: 'train, val (+ cc.zh.300.vec)', o: 'resultados/vectores_val.csv',
    d: 'FastText preentrenado (Common Crawl) y Word2Vec / FastText entrenados solo con train. Promedio de vectores + escalado + LR.' },
  rasgos: { t: 'Rasgos discriminativos', p: 'P3', s: 'rasgos.py', e: 'train + val + test (2 123 publicaciones)', o: 'resultados/rasgos_*.csv',
    d: 'Razón de Naive Bayes λ, términos consistentes, Jaccard contra azar, Cochran–Mantel–Haenszel, colocaciones y POS (χ², V de Cramér).' },
  robustez: { t: 'Controles de robustez', p: 'P1 · P2', s: 'robustez.py', e: 'train + val', o: 'resultados/robustez_*.csv',
    d: 'Validación cruzada 5 × 3, bandera U+200B, términos de plataforma, regla de palabras políticas y dejar un tema fuera.' },
  evaluacion: { t: 'Evaluación final en test', p: 'P1 · P2', s: 'evaluacion.py', e: 'train + val (reentrenar), test', o: 'resultados/test_*.csv',
    d: 'Mejor configuración de cada modelo en val; F1 macro con IC bootstrap (1 000), matrices, desglose por tema y longitud, McNemar.' },
  analisis: { t: 'Matrices, curvas y errores', p: 'P1 · P2', s: 'analisis_final.ipynb', e: 'resultados/test_*.csv', o: 'img/final_*.png',
    d: 'Matrices de confusión, curvas ROC y precisión-exhaustividad, análisis de errores por tema.' },
};
C['pipeline'] = function (el) {
  const N = {
    datos: [0, 20, 230], consolidacion: [290, 20, 230], particion: [580, 20, 230], fuga: [870, 20, 250],
    clasicos: [0, 205, 230], lenguaje: [290, 205, 230], vectores: [580, 205, 230], rasgos: [870, 205, 250],
    robustez: [145, 390, 230], evaluacion: [435, 390, 230], analisis: [725, 390, 300],
  };
  const h = 90;
  const centro = k => N[k][0] + N[k][2] / 2;
  let s = `<svg viewBox="-4 0 1130 490"><defs><marker id="punta" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="currentColor" style="color:var(--tenue)"/></marker></defs>`;
  const arista = d => `<path class="arista" d="${d}"/>`;
  s += arista(`M230 65H288`) + arista(`M520 65H578`) + arista(`M810 65H868`);
  s += `<path class="arista" style="marker-end:none" d="M${centro('fuga')} 110V158H${centro('clasicos')}"/>`;
  for (const k of ['clasicos', 'lenguaje', 'vectores', 'rasgos']) s += arista(`M${centro(k)} 158V203`);
  s += `<path class="arista" style="marker-end:none" d="M${centro('clasicos')} 295V345H${centro('vectores')}M${centro('lenguaje')} 295V345M${centro('vectores')} 295V345"/>`;
  s += arista(`M${centro('robustez')} 345V388`) + arista(`M${centro('evaluacion')} 345V388`);
  s += arista(`M665 435H723`);
  for (const [k, [x, y, w]] of Object.entries(N)) {
    const d = DETALLE_PIPELINE[k];
    s += `<g class="nodo" data-nodo="${k}" tabindex="0" role="button" aria-label="${d.t}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="2"/>
      <text x="${x + 14}" y="${y + 38}">${d.t.length > 20 ? d.t.slice(0, d.t.lastIndexOf(' ', 20)) : d.t}</text>
      ${d.t.length > 20 ? `<text x="${x + 14}" y="${y + 62}" style="font-size:19px">${d.t.slice(d.t.lastIndexOf(' ', 20) + 1)}</text>` : ''}
      <text class="script" x="${x + 14}" y="${y + (d.t.length > 20 ? 82 : 66)}">${d.s}</text>
      ${d.p ? `<text class="etiqueta-p" x="${x + w - 10}" y="${y + 20}" text-anchor="end">${d.p}</text>` : ''}</g>`;
  }
  s += '</svg>';
  el.innerHTML = s;
  const panel = el.parentElement.querySelector('.detalle-nodo');
  const elegir = k => {
    const d = DETALLE_PIPELINE[k];
    el.querySelectorAll('.nodo').forEach(n => n.classList.toggle('activo', n.dataset.nodo === k));
    panel.innerHTML = `<h3>${d.t}${d.p ? ` <small style="color:var(--bermellon)">${d.p}</small>` : ''}</h3><span class="mono">${d.s}</span>
      <p style="margin-top:10px">${d.d}</p><dl><dt>Entrada</dt><dd>${d.e}</dd><dt>Salida</dt><dd><code>${d.o}</code></dd></dl>`;
  };
  el.querySelectorAll('.nodo').forEach(n => {
    n.addEventListener('click', () => elegir(n.dataset.nodo));
    n.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); elegir(n.dataset.nodo); } });
  });
  elegir('evaluacion');
};

C['unidades'] = function (el, D) {
  const u = D.ejemplos.unidades;
  const fila = (lista, max, clase) => lista.slice(0, max).map(t => `<span class="token">${esc(t)}</span>`).join('') +
    (lista.length > max ? ` <small>… (${lista.length} en total)</small>` : '');
  el.innerHTML = `
    <dt>Texto</dt><dd lang="zh-Hans" style="font-size:25px">${esc(u.texto)}</dd>
    <dt>Palabras · jieba</dt><dd>Segmentación con diccionario de usuario (13 nombres); conserva las de un carácter (38.6 % de los tokens).</dd>
    <dt>Caracteres</dt><dd class="zh" lang="zh-Hans">${fila(u.caracteres, 14)}</dd>
    <dt>Sílabas sin tono</dt><dd>${fila(u.silabas, 12)}</dd>
    <dt>Bigramas de sílabas</dt><dd>${fila(u.bigramas_silabas, 7)}</dd>`;
};

C['kpis-errores'] = function (el, D) {
  const E = D.errores;
  el.innerHTML = [
    [`${E.errores} / ${E.n_test}`, 'errores de LR · sílabas en test'],
    [E.fp, 'falsos positivos'], [E.fn, 'falsos negativos'],
    [E.comunes_siete, 'errores que cometen los siete modelos'],
  ].map(([b, s]) => `<div class="kpi"><b>${b}</b><span>${s}</span></div>`).join('');
};

C['errores-conclusion'] = function (el, D) {
  const t = Object.fromEntries(D.errores.por_tema.map(r => [r.tema, r]));
  const b = t.boxilai, k = t.kindergarten;
  el.innerHTML = `En <b>boxilai</b>, ${b.FP} de las ${b.VN + b.FP} no censuradas se predicen como censuradas: casi todo cae del lado «censurado». ` +
    `En <b>kindergarten</b> ocurre lo contrario: ${k.FP} falsos positivos y ${k.FN} falsos negativos (${k.FN} de ${k.FN + k.VP} censuradas).`;
};

C['errores-tipicos'] = function (el, D) {
  const titulos = { oficial: '(i) Medio oficial sobre Bo Xilai', corta: '(ii) Publicación muy corta', spam: '(iii) Publicidad censurada' };
  const lectura = {
    oficial: 'Texto de un medio oficial, no censurado. Contiene los nombres del tema, el rasgo más fuerte de Bo Xilai, y los modelos lo marcan como censurado.',
    corta: 'Casi no tiene rasgos: el modelo no tiene de dónde decidir.',
    spam: 'Parece publicidad: probablemente se eliminó por spam y no por su contenido político. Muestra el problema de validez de la etiqueta.',
  };
  el.innerHTML = D.ejemplos.errores.map((e, i) => `
    <div class="tarjeta greca error-tarjeta">
      <h3>${titulos[e.tipo]}</h3>
      <div class="etiquetas">
        <span class="chip ${e.censurada ? 'cens' : 'nocens'}">real: ${e.censurada ? 'censurada' : 'no censurada'}</span>
        <span class="chip neutro">LR predice: ${e.pred_lr ? 'censurada' : 'no censurada'}</span>
        <span class="chip neutro">${e.tema} · fallan ${e.fallan} de 7</span>
      </div>
      <div class="texto" lang="zh-Hans"><span class="censura fragment" data-fragment-index="${i}">${esc(e.texto.length > 90 ? e.texto.slice(0, 90) + '…' : e.texto)}</span></div>
      <div class="trad"><span class="censura fragment" data-fragment-index="${i}">${esc(e.traduccion)}</span></div>
      <p class="lectura">${lectura[e.tipo]}</p>
    </div>`).join('');
};

C['rasgos-notas'] = function (el, D) {
  const R = D.rasgos;
  const jac = R.jaccard;
  const cmh = R.sistema.find(r => r.categoria === 'CMH');
  const cats = R.sistema.filter(r => r.categoria !== 'CMH');
  const pos = Object.fromEntries(R.pos_pruebas.map(r => [r.subdominio, r]));
  const vmax = R.pos_pruebas.filter(r => r.subdominio !== 'todas').sort((a, b) => b.v_cramer - a.v_cramer)[0];
  const noSig = R.pos_pruebas.filter(r => r.p_valor >= 0.05);
  el.innerHTML = `
    <div class="tarjeta" style="font-size:21px; padding:18px 22px">
      <h3 style="font-size:24px">Núcleo común pequeño, pero no azar</h3>
      <table class="traducciones" style="font-size:20px"><tr><th>Palabras principales</th><th>Jaccard observado</th><th>p95 del azar</th></tr>
      ${jac.map(r => `<tr><td>${r.k}</td><td><b>${r.jaccard_observado}</b></td><td>${r.azar_p95}</td></tr>`).join('')}</table>
    </div>
    <div class="tarjeta" style="font-size:21px; padding:18px 22px">
      <h3 style="font-size:24px">Términos sistémicos: OR = ${cmh.or_comun}</h3>
      <p style="margin:0 0 6px">Cochran–Mantel–Haenszel, p ${cmh.p_valor === 0 ? '< 0.001' : '= ' + cmh.p_valor}; el efecto varía por categoría (homogeneidad p ${cmh.p_homogeneidad < 0.001 ? '< 0.001' : '= ' + cmh.p_homogeneidad}). Exploratorio: la lista se fijó después de ver los datos.</p>
      <table class="traducciones" style="font-size:18px"><tr><th>Categoría</th><th>% no cens.</th><th>% cens.</th></tr>
      ${cats.map(r => `<tr><td>${r.categoria}</td><td>${r['% no censurado']}</td><td>${r['% censurado']}</td></tr>`).join('')}</table>
    </div>
    <div class="tarjeta" style="font-size:21px; padding:18px 22px">
      <h3 style="font-size:24px">Categorías gramaticales: efecto muy pequeño</h3>
      <p style="margin:0">V de Cramér global ${pos.todas.v_cramer}; la más alta, ${vmax.subdominio} (${vmax.v_cramer}).
      ${noSig.length ? `No significativa en ${noSig.map(r => `${r.subdominio} (p = ${Number(r.p_valor).toFixed(2)})`).join(', ')}.` : ''}</p>
    </div>`;
};

C['conclusiones'] = function (el, D) {
  const m = Object.fromEntries(D.metricas.filas.map(r => [r.modelo, r]));
  const svm = m['dispersa:svm:silabas'], lr = m['dispersa:lr:silabas'], pre = m['densa:preentrenado:palabras'], lon = m['base:lr:longitud'];
  const mc = D.mcnemar;
  const ctl = Object.fromEntries(D.robustez.controles.map(r => [r.control, r]));
  const cuatro = ['boxilai', 'kindergarten', 'fifty-cent', 'smog'];
  const vals = D.temas.filas.filter(f => cuatro.includes(f.tema)).flatMap(f => D.temas.modelos.map(k => f.fuera[k].f1));
  const pos = D.rasgos.pos_pruebas.find(r => r.subdominio === 'todas');
  const euf = D.eufemismos;
  el.innerHTML = `
    <div class="tarjeta greca conclusion-p"><span class="sello chico">P1</span>
      <p class="respuesta">Sí, pero con atajos.</p>
      <ul><li>SVM · sílabas: <b>${f3(svm.f1_macro_test)}</b> [${f3(svm.ic95_bajo)}–${f3(svm.ic95_alto)}]; LR ${f3(lr.f1_macro_test)}; solo longitud ${f3(lon.f1_macro_test)}.</li>
      <li>La mejor unidad: sílabas de pinyin sin tono.</li>
      <li>Pero al dejar fuera boxilai, kindergarten, fifty-cent o smog cae a ${f3(Math.min(...vals))}–${f3(Math.max(...vals))}, y la bandera U+200B sola da ${f3(ctl['solo bandera U+200B'].f1_media)}.</li></ul></div>
    <div class="tarjeta greca conclusion-p"><span class="sello chico">P2</span>
      <p class="respuesta">No mejoran.</p>
      <ul><li>Mejor denso: ${nombreModelo(D, 'densa:preentrenado:palabras')}, <b>${f3(pre.f1_macro_test)}</b>.</li>
      <li>McNemar entre ${nombreClave(D, mc.v4.modelo_a)} (mejor disperso en val, no la SVM) y el preentrenado: p = ${mc.v4.p_valor} (v4); ${mc.v2.p_valor} y ${mc.v3.p_valor} con otras particiones.</li>
      <li>Corpus pequeño para vectores propios; el 7.4 % de los tokens de val no está en el vocabulario preentrenado <small>(pipeline.md)</small>.</li>
      <li>Eufemismos: solo ${euf.n} publicaciones de test (${euf.censurados} censuradas): sin conclusión.</li></ul></div>
    <div class="tarjeta greca conclusion-p"><span class="sello chico">P3</span>
      <p class="respuesta">Léxico de tema, con un núcleo político.</p>
      <ul><li>Censurada: vocabulario político e institucional (<span lang="zh-Hans">共产党, 体制, 权力</span>).</li>
      <li>No censurada: vida cotidiana y moral (<span lang="zh-Hans">道德, 生活, 底线</span>).</li>
      <li>Solapamiento entre categorías pequeño pero mayor que el azar; POS con efecto muy pequeño (V = ${pos.v_cramer}).</li></ul></div>`;
};

C['limite-fifty'] = function (el, D) {
  const fc = D.corpus.fifty_cent;
  el.innerHTML = `En fifty-cent (${fc.n_tema} de ${miles(D.corpus.total)} publicaciones), el ${pct1(fc.no_censuradas.pct_wumaodang)} de las no censuradas contiene <span lang="zh-Hans">五毛党</span> y el ${pct1(fc.censuradas.pct_wumao_sin_dang)} de las censuradas, <span lang="zh-Hans">五毛</span> sin <span lang="zh-Hans">党</span>. El rasgo más fuerte refleja la recolección; no se controló.`;
};

window.PRESENTACION = { GRAFICAS: G, COMPONENTES: C, paleta };
})();
