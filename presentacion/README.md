# Presentación interactiva

*Detección y análisis lingüístico de publicaciones censuradas en Sina Weibo: modelos clásicos frente a vectores de palabras.*
Carlos Fabián Esteva Gallegos e Ibrahim Munive Ramírez, IIMAS-UNAM.

19 diapositivas en reveal.js (17 en la secuencia principal y, al final, «Limitaciones y ética» con «Referencias» debajo), con gráficas interactivas en Plotly. Las gráficas se dibujan a partir de los JSON de `data/`, que salen de `resultados/`, del corpus y de las particiones. Funciona sin internet: reveal.js, Plotly y las fuentes están en `vendor/` y `fonts/`.

## Cómo abrirla

El navegador bloquea `fetch()` si el archivo se abre con doble clic (`file://`), así que hay que servir la carpeta:

```bash
cd presentacion
python -m http.server 8000
```

y abrir <http://localhost:8000>.

| Tecla | Acción |
|---|---|
| → / ← o espacio | avanzar / retroceder (también fragmentos) |
| ↓ | referencias (debajo de «Limitaciones y ética») |
| T o el botón «papel / tinta» | cambiar entre fondo claro y oscuro |
| Esc | vista general |
| F | pantalla completa |

En cada gráfica, el botón **ver tabla** muestra los números crudos y el tooltip da el valor exacto. Las bandas negras de redacción se retiran al pasar el cursor (explorador del corpus) o al avanzar (errores típicos).

### PDF de respaldo

Abre <http://localhost:8000/?print-pdf> en Chrome o Chromium, y elige *Imprimir → Guardar como PDF*: orientación horizontal, márgenes «Ninguno» y la opción «Gráficos de fondo» activada.

## Cómo regenerar los datos

Desde la raíz del proyecto:

```bash
python presentacion/exportar_datos.py    # resultados/*.csv + corpus -> presentacion/data/*.json (solo biblioteca estándar)
python presentacion/verificar_datos.py   # compara los JSON con los valores del reporte (data/esperado_reporte.json)
```

`verificar_datos.py` imprime una tabla con cada comparación. No corrige nada, y sale con código 1 si algún valor difiere.

### Curvas ROC

`resultados/test_predicciones.csv` solo guarda la clase predicha. `calcular_puntajes.py` hace lo mismo que `analisis_final.ipynb`: reentrena cada modelo con train + val y guarda su puntaje continuo en test (`data/roc.json`). Cada curva se incluye solo si se cumplen dos condiciones:

- el puntaje, cortado en su umbral, reproduce el 100 % de las predicciones de `test_predicciones.csv`;
- el AUC coincide con el del reporte.

Requiere numpy, pandas y scikit-learn; además gensim (Word2Vec, FastText) y, para el preentrenado sobre palabras, `jieba` y los vectores de Common Crawl. `vectores.py` solo lee las primeras 500 000 palabras del vector, así que basta con descargar esas líneas (unos 450 MB en lugar de 1.3 GB comprimidos), por ejemplo fuera del repositorio:

```bash
mkdir -p ~/.cache/fasttext
curl -sSL https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.zh.300.vec.gz \
  | gunzip -c | head -n 500001 > ~/.cache/fasttext/cc.zh.300.500k.vec
python presentacion/calcular_puntajes.py --vectores ~/.cache/fasttext/cc.zh.300.500k.vec
```

La primera corrida guarda `cc.zh.300.500k.kv` junto al `.vec` (~600 MB) para que las siguientes carguen más rápido. Sin `--vectores`, el script usa `cc.zh.300.kv` o `cc.zh.300.vec` de la raíz del proyecto, como `vectores.py`. Si falta algo, ese modelo queda **PENDIENTE** y la diapositiva lo indica.

### Fuentes

`fonts/` contiene Noto Sans SC y Noto Serif SC (licencia OFL) recortadas a los caracteres que usa la presentación. Si cambias textos en chino (por ejemplo, los ejemplos de `exportar_datos.py`), vuelve a recortarlas:

```bash
# descarga las fuentes completas (fuentes variables de Google Fonts)
curl -LO "https://github.com/google/fonts/raw/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf"
curl -LO "https://github.com/google/fonts/raw/main/ofl/notoserifsc/NotoSerifSC%5Bwght%5D.ttf"
python presentacion/fuentes.py "NotoSansSC[wght].ttf" "NotoSerifSC[wght].ttf"   # requiere fonttools
```

## Estructura

```
index.html              diapositivas
css/estilo.css          tema «tinta y sello»
js/graficas.js          gráficas (Plotly / SVG) y componentes, a partir de data/
js/app.js               carga de datos, reveal.js y dibujo al llegar a cada diapositiva
data/                   JSON generados (+ esperado_reporte.json, valores de referencia del reporte)
vendor/                 reveal.js 6.0.2 y plotly.js-cartesian 4.3.1 (MIT)
fonts/                  Noto Sans SC y Noto Serif SC recortadas (OFL)
img/                    logotipos de la UNAM y del IIMAS
exportar_datos.py       CSV -> JSON
calcular_puntajes.py    puntajes y curvas ROC
verificar_datos.py      comparación con el reporte
fuentes.py              recorte de fuentes
```

## Notas

- Los ejemplos son publicaciones reales del corpus, sin identificadores de usuario; las traducciones al español son propias.
- La presentación es un instrumento de análisis; no se propone como herramienta de filtrado ni de vigilancia.
