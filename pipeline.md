# Flujo de trabajo para terminar el proyecto

Este documento ordena las etapas para responder P1, P2 y P3. Cada etapa tiene su script, sus entradas, sus salidas y lo que se debe decidir o reportar con ellas. El EDA (`eda.ipynb`) documenta los problemas de los datos que motivan varias de estas etapas.

## Reglas generales

- **Semilla.** Todos los scripts y notebooks usan `blade_runner = 2049`, definida en `representaciones.py` (en los scripts se cambia con `--blade_runner`). El EDA la define por su cuenta para no cargar el diccionario de usuario de jieba. Hasta v2 la semilla era 43 y en v3 fue 2029 (ver [Uso de test](#uso-de-test)).
- **Métrica principal.** F1 macro. Las clases están casi balanceadas (47 % censurado), pero el F1 macro castiga igual los errores de ambas clases.
- **Uso de las particiones.**
  - `train`: ajustar vectorizadores, vectores y modelos.
  - `val`: elegir representación, modelo e hiperparámetros.
  - `train + val`: controles de robustez con validación cruzada (etapa 8).
  - `test`: solo en la etapa 9 y en `analisis_final.ipynb`. Ya se usó cuatro veces; ver [Uso de test](#uso-de-test).
- **Sin fuga.** Todo lo que aprende de los datos (vocabulario, IDF, Word2Vec, escalado, modelos de lenguaje) se ajusta solo con los datos de entrenamiento de cada etapa.
- **Resultados.** Todos los CSV de salida van a `resultados/`. Las evaluaciones anteriores quedaron archivadas en `resultados/v1/`, `resultados/v2/` y `resultados/v3/`.

## Diagrama

```mermaid
flowchart TD
    A[data_nlp4if_2018/*.csv] -->|consolidacion.py| B[corpus_zh.csv]
    B -->|particion.py| C[particiones/train, val, test]
    C -->|fuga.py| C
    C -->|clasicos.py| D[clasicos_val.csv]
    C -->|vectores.py| E[vectores_val.csv]
    C -->|lenguaje.py| L[lenguaje_val.csv]
    C -->|rasgos.py| F[rasgos_*.csv]
    D --> R
    E --> R
    L --> R
    R[robustez.py] --> S[robustez_*.csv]
    D --> G
    E --> G
    L --> G
    G[evaluacion.py] --> H[test_*.csv]
    H -->|analisis_final.ipynb| J[matrices, curvas y errores]
    F --> I[Reporte final]
    S --> I
    H --> I
    J --> I
```

## Etapas

| Etapa | Script | Pregunta |
|---|---|---|
| Consolidación del corpus | `consolidacion.py` | |
| Partición estratificada | `particion.py` | |
| Revisión de casi duplicados | `fuga.py` | |
| Modelos clásicos | `clasicos.py` | P1 |
| Modelo de lenguaje por clase | `lenguaje.py` | P1 |
| Vectores de palabras | `vectores.py` | P2 |
| Rasgos discriminativos | `rasgos.py` | P3 |
| Controles de robustez | `robustez.py` | P1, P2 |
| Evaluación final en test | `evaluacion.py` | P1, P2 |
| Matrices, curvas y análisis de errores | `analisis_final.ipynb` | P1, P2 |

`representaciones.py` no es una etapa: lo importan los demás scripts. Tiene la carga de particiones y las funciones que convierten el texto en tokens (palabras con jieba, caracteres, sílabas y bigramas de sílabas).

### 0 y 1. Corpus y partición (hechos)

```bash
python consolidacion.py
python particion.py corpus_zh.csv --salida particiones
```

Resultado: 1491 / 320 / 320 publicaciones con la semilla `blade_runner` (2049), estratificadas por clase y tema. Después de `fuga.py --excluir` quedan 1491 / 316 / 316 (2123 en total).

### 2. Casi duplicados entre particiones

`particion.py` solo elimina los duplicados exactos. Un retuit con un carácter distinto puede quedar en train y en test, y así inflar las métricas.

```bash
python fuga.py --umbral 0.9            # solo reporta
python fuga.py --umbral 0.9 --excluir  # quita los casi duplicados de val y test
```

- **Salida:** `resultados/casi_duplicados.csv`.
- **Hecho (30/11/2026, semilla 2049):** los 8 pares (4 en val y 4 en test, con similitud de 0.91 a 1.00) eran la misma publicación reenviada con un prefijo o una firma distinta (参考阅读, 【历史上的今天】, 【新民谣】…), así que se excluyeron. Val y test quedaron en 316. Tres pares (2 en val y 1 en test) tenían la etiqueta contraria a su copia en train.
- **Con otras semillas:** con 43 (v1 y v2) fueron 7 pares y quedaron 316 en val y 317 en test; con 2029 (v3), 6 pares y quedaron 318 y 316.
- Si se regeneran las particiones con `particion.py`, hay que volver a correr `fuga.py --excluir`.

### 3. Traducción al inglés (descartada)

No se hace. Una revisión manual de 30 traducciones con `opus-mt-zh-en` mostró errores justo en los términos de censura, los nombres propios y los eufemismos (五毛, 薄熙来, 地沟油), así que todo el análisis es sobre el chino. La revisión se menciona en el README como motivo de esa decisión. La traducción al español de la propuesta original tampoco se hace.

### 4. Modelos clásicos (P1)

```bash
python clasicos.py
```

- **Representaciones:** palabras (jieba), caracteres, sílabas sin tono y bigramas de sílabas, con varios rangos de n-gramas.
  - Las palabras incluyen las de un carácter (党, 霾, 被…), que son el 38.6 % de los tokens.
  - Se usa un diccionario de usuario con 13 nombres de persona que jieba partía (赵/红霞, 谷/开来, 袁/腾飞…).
- **Modelos:** Naive Bayes multinomial (conteos), regresión logística y SVM lineal (TF-IDF sublineal), con una rejilla pequeña de hiperparámetros.
- **Líneas base:** clase mayoritaria y regresión logística con solo log(longitud).
- **Salida:** `resultados/clasicos_val.csv`.
- **Qué revisar:** si el mejor valor de un hiperparámetro queda en el borde de la rejilla, ampliar `REJILLA` y volver a correr. En v3 (semilla 2029), SVM sobre sílabas elegía C = 10, el borde superior, y se amplió la rejilla de SVM a C = 100. Con la semilla 2049, las configuraciones elegidas para test quedan dentro de la rejilla; LR sobre palabras sigue en el borde (C = 1000), pero no es la mejor de su modelo.
- **Resultado (val):**

| Modelo | Mejor representación | F1 macro en val |
|---|---|---|
| LR | sílabas sin tono 1-3 (C = 10) | 0.8343 |
| SVM | sílabas sin tono 1-3 (C = 1) | 0.8341 |
| NB | sílabas sin tono 1-3 (alpha = 0.5) | 0.815 |
| Solo longitud | - | 0.582 |

Los tres modelos eligen sílabas sin tono con n-gramas de 1 a 3. Superan a los caracteres (LR 0.825, SVM 0.821, NB 0.814) y a las palabras (NB 0.790, LR 0.770). Con la semilla 2029 también ganaban las sílabas en LR y SVM; con la 43 ganaban los caracteres. Las diferencias entre las mejores representaciones son pequeñas, del orden de la variación entre particiones (ver [Uso de test](#uso-de-test)).

### 5. Modelo de lenguaje por clase (P1)

```bash
python lenguaje.py
```

- **Qué hace:** un modelo de n-gramas de caracteres por clase, con suavizado add-k. Cada publicación va a la clase con mayor log P(c) + log P(texto | c). Con unigramas equivale a Naive Bayes sobre caracteres.
- **Rejilla:** n de 1 a 3; k de 0.01 a 5.
- **Salida:** `resultados/lenguaje_val.csv`.
- **Resultado (val):** el mejor es n = 1, k = 0.5 (0.7585), que equivale a Naive Bayes sobre caracteres. Los bigramas llegan a 0.737 y los trigramas van de 0.679 a 0.737: con 1491 publicaciones hay demasiados contextos sin observar y add-k no alcanza. Con las semillas 43 y 2029 ganaban los bigramas.

### 6. Vectores de palabras (P2)

```bash
python vectores.py
python vectores.py --tipos word2vec fasttext   # sin el preentrenado
```

- **Tipos:**
  - `preentrenado`: FastText de Common Crawl (`cc.zh.300.vec`), con respaldo por caracteres para las palabras fuera del vocabulario.
  - `word2vec` y `fasttext`: entrenados solo con train.
- **Representaciones:** palabras, caracteres y sílabas sin tono. En sílabas, dos homófonos comparten vector.
- **Clasificador:** promedio de vectores, escalado y regresión logística. Un promedio ponderado por TF-IDF o un promedio con máximo no mejoran (se probó en la revisión).
- **Salida:** `resultados/vectores_val.csv`. La primera corrida crea `cc.zh.300.kv` (unos 600 MB, ya está en `.gitignore`).
- **Rejilla de C:** de 0.001 a 100. En v3 (semilla 2029), FastText entrenado elegía el borde superior y se amplió hasta C = 100. Con la semilla 2049, Word2Vec sobre sílabas elige C = 100, el borde, pero empata exactamente con C = 10 (0.7324): la curva ya está en una meseta y ampliar la rejilla no cambiaría la elección.
- **Resultado (val):**
  - El preentrenado sobre palabras llega a 0.774; sobre caracteres, a 0.747.
  - Word2Vec sobre sílabas, a 0.732; sobre palabras, a 0.722.
  - FastText entrenado sobre sílabas, a 0.729; sobre palabras, a 0.707.
- **Para P2:** el corpus es muy pequeño para entrenar vectores propios: FastText entrenado cambia hasta 0.05 de F1 con solo cambiar la semilla. Además, el 7.4 % de los tokens de palabras de val no está en el vocabulario del preentrenado, y son justo los términos del tema (五毛, 地沟油, 红黄蓝, 毒奶粉).

### 7. Rasgos discriminativos (P3)

```bash
python rasgos.py --top 20 --permutaciones 50
```

Es descriptivo y usa el corpus completo (las tres particiones, 2123 publicaciones).

- **Razón de Naive Bayes:** λ(w) = log P(w | censurado) − log P(w | no censurado), con suavizado de Laplace, sobre palabras y bigramas de sílabas, global y por categoría. Reemplaza al log-odds, que no se vio en el curso.
- **Términos consistentes:** los que apuntan a la misma clase en todas las categorías donde aparecen (al menos 3).
  - Censurado: 特色, 共产党, 主席, 中共, 毛, 公民, 文革, 依法治国, 体制, 权力, 贪腐, 人民, 民众, 百姓.
  - No censurado: 这件, 真的, 道德, 行为, 伤害, 幼儿园, 底线, 生活, 市场, 怎么.
- **Jaccard contra azar:** el solapamiento de las listas entre categorías es pequeño (0.017 a 0.028), pero mayor que el percentil 95 del azar (0.009 a 0.017). Los términos son sobre todo propios de cada tema, con un núcleo común pequeño.
- **Del tema al sistema:** las publicaciones con términos sistémicos tienen más probabilidad de estar censuradas dentro de cada categoría (CMH, OR = 3.36, p < 0.001), con un efecto distinto por categoría (p de homogeneidad < 0.001). La lista se fijó después de ver los datos; es exploratorio.
- **Colocaciones:** información mutua de bigramas (mínimo 10 apariciones) y colocativos de 五毛 y 政府. 五毛 aparece junto a 走狗, 狗, 自由派 y 公知 en las censuradas, y junto a 党, 水军 y 编辑 en las no censuradas.
- **POS:** proporción por clase, chi cuadrado y V de Cramér. La V global es de 0.03 (efecto muy pequeño); la más alta es la de Bo Xilai (0.11).
- **Salidas:** `rasgos_lambda.csv`, `rasgos_consistentes.csv`, `rasgos_jaccard.csv`, `rasgos_sistema.csv`, `rasgos_colocaciones.csv`, `rasgos_pos.csv`, `rasgos_pos_pruebas.csv`.
- **Tarea manual:** revisar las listas y marcar eufemismos o variantes de evasión, para ampliar `EUFEMISMOS` en `evaluacion.py`.

### 8. Controles de robustez (P1 y P2)

```bash
python robustez.py --repeticiones 3
```

Usa solo train + val y las mismas configuraciones que `evaluacion.py` lleva a test.

- **Validación cruzada repetida** (5 pliegues × 3 repeticiones) del mejor modelo de cada familia:

| Modelo | F1 macro |
|---|---|
| LR de sílabas | 0.795 ± 0.017 |
| FastText preentrenado (palabras) | 0.743 ± 0.021 |
| Modelo de lenguaje | 0.743 ± 0.019 |
| Solo longitud | 0.557 ± 0.020 |

- **Sesgos de captura:**
  - La bandera U+200B sola llega a 0.775.
  - Los caracteres sobre el texto crudo (con U+200B) llegan a 0.849, frente a 0.812 sin él.
  - Borrar los términos de plataforma no cambia el mejor modelo (0.794 en ambos casos).
- **Regla de palabras políticas:** 0.508, por debajo de la longitud sola.
- **Dejar un tema fuera:** los tres modelos bajan a 0.44-0.51 en boxilai, a 0.53-0.58 en kindergarten, a 0.54-0.58 en fifty-cent y a 0.56-0.62 en smog. Buena parte de lo que aprenden son pistas propias de cada tema. Ningún modelo es siempre el más robusto: el preentrenado cae menos en smog (0.616) y boxilai (0.509); LR, en fifty-cent (0.577) y kindergarten (0.584).
- **Salidas:** `robustez_cv.csv`, `robustez_controles.csv`, `robustez_temas.csv`.

### 9. Evaluación final en test (P1 y P2)

```bash
python evaluacion.py --bootstrap 1000
```

1. Elige la mejor configuración en val de cada modelo (NB, LR, SVM, modelo de lenguaje, preentrenado, Word2Vec, FastText y las dos líneas base).
2. Reentrena con train + val.
3. Evalúa en test:
   - F1 macro con intervalo bootstrap del 95 %, exactitud, precisión y exhaustividad de la clase censurada.
   - Matriz de confusión de cada modelo.
   - F1 macro por tema y por tercil de longitud.
   - F1 macro con y sin eufemismos de la lista.
   - McNemar entre el mejor modelo disperso y el mejor denso (elegidos por val), para P2. El 30/11/2026 se corrigió un error: la elección usaba el F1 de val redondeado a 3 decimales, y dos modelos casi empatados se desempataban de forma arbitraria. Ahora usa la tabla de val sin ese redondeo.
- **Salidas:** `test_metricas.csv`, `test_confusion.csv`, `test_por_tema.csv`, `test_por_longitud.csv`, `test_eufemismos.csv`, `test_mcnemar.csv`, `test_predicciones.csv`.
- **Resultado (test, v4):**

| Modelo | F1 macro | IC 95 % |
|---|---|---|
| SVM, sílabas | 0.806 | 0.758-0.848 |
| LR, sílabas | 0.793 | 0.742-0.837 |
| NB, sílabas | 0.745 | 0.696-0.788 |
| FastText preentrenado, palabras | 0.732 | 0.680-0.776 |
| Modelo de lenguaje | 0.730 | 0.679-0.777 |
| Word2Vec, sílabas | 0.694 | 0.645-0.745 |
| FastText entrenado, sílabas | 0.647 | 0.594-0.698 |
| Solo longitud | 0.577 | 0.521-0.629 |
| Clase mayoritaria | 0.347 | 0.325-0.372 |

  - McNemar entre LR de sílabas (el mejor disperso en val: 0.8343 frente a 0.8341 de SVM) y el preentrenado de palabras: p = 0.032 (45 publicaciones que solo acierta LR frente a 26 que solo acierta el preentrenado). La diferencia es significativa al 5 %.
- **Cuidado:**
  - Solo 12 publicaciones de test tienen un eufemismo de la lista (9 censuradas); ese desglose no permite concluir nada.
  - Los temas melamine y poisonous-milk-powder tienen unas 10 publicaciones en test; su F1 por tema es muy inestable.

### 10. Reporte y README

- **P1:**
  - Tabla de `test_metricas.csv` con intervalos, frente a las líneas base y la regla de palabras políticas.
  - Desglose por tema y por longitud, y matriz de confusión.
  - La tabla de "dejar un tema fuera" de `robustez_temas.csv`, junto al F1 de la partición aleatoria.
- **P2:**
  - Mejor disperso frente a mejor denso con el p-valor de McNemar.
  - Sílabas frente a caracteres en vectores.
  - Cobertura del vocabulario preentrenado y tamaño del corpus como limitaciones.
  - Para eufemismos y homófonos, solo análisis cualitativo (EDA): hay muy pocos casos.
- **P3:**
  - Términos consistentes por categoría y λ global.
  - Jaccard contra azar.
  - Del tema al sistema (exploratorio).
  - Colocaciones de 五毛 y V de Cramér de POS.
- **Validez:**
  - El control del U+200B y de los términos de plataforma.
  - Los casi duplicados con etiqueta contraria.
  - La comparación con Ng et al. (2018): exactitudes de hasta 0.72 por subcorpus con rasgos lingüísticos y sin rasgos de tema (validación cruzada); línea base humana de 63.5 %, medida solo en Bo Xilai, donde la clase mayoritaria da 0.63.
- **Matrices y curvas (`analisis_final.ipynb`, parte 1):** una matriz de confusión por modelo, curvas ROC y de precisión-exhaustividad de todos los modelos y la tabla de F1 macro, AUC y AP. SVM de sílabas tiene AUC de 0.875 y LR de 0.873; el mejor denso, 0.821.
- **Análisis de errores (`analisis_final.ipynb`, parte 2):** del mejor modelo en val (LR de sílabas), no del mejor en test. 65 errores de 316 (29 FP y 36 FN). El término de cada tema funciona como intercepto: boxilai queda casi todo arriba del umbral y kindergarten casi todo abajo. Ditch-oil tiene el AUC más bajo dentro del tema (0.659), y 22 de los 65 errores los cometen los 7 modelos. Las sílabas confunden homófonos (专治 suma como 专制).
- **README:** actualizado (30/11/2026): origen 2012-2017, temas y categorías de Ng et al., partición con semilla `blade_runner` (2049) y `fuga.py --excluir`, traducción descartada y uso de test.

## Uso de test

Test se evaluó cuatro veces. Hay que decirlo en el reporte.

| Versión | Fecha | Motivo | Archivos |
|---|---|---|---|
| v1 | 29/11/2026 | Primera evaluación. | `resultados/v1/` |
| v2 | 29/11/2026 | Se corrigió un error de preprocesamiento (el filtro de palabras de 2 o más caracteres perdía el 38.6 % de los tokens), se agregó el diccionario de usuario de jieba y se agregó el modelo de lenguaje por clase. | `resultados/v2/` |
| v3 | 30/11/2026 | Se cambió la semilla de 43 a 2029 (`blade_runner`) por un malentendido: la semilla acordada era 2049. Genera otra partición y otro test. Se ampliaron las rejillas de SVM y de los vectores porque dos configuraciones quedaban en el borde. | `resultados/v3/` |
| v4 | 30/11/2026 | Semilla 2049, la acordada. Otra partición y otro test. Se corrigió la elección de modelos para McNemar (usaba el F1 de val redondeado). | `resultados/` |

Lo que cambió de v1 a v2:
- **Modelos de caracteres:** no cambian, porque no usan jieba (LR 0.800, SVM 0.797).
- **Naive Bayes:** ahora elige palabras en lugar de caracteres. En val sube un poco (0.778 frente a 0.775), pero en test baja (0.775 frente a 0.787). Es un ejemplo de que elegir por diferencias pequeñas en val no garantiza mejorar en test.
- **Vectores:** el preentrenado sube de 0.713 a 0.737 y Word2Vec de 0.662 a 0.711.
- **McNemar:** el p-valor pasa de 0.002 a 0.023.

Los cambios de v2 se decidieron por un error encontrado en el EDA, no por los resultados de test. Aun así, test ya no es una muestra que nunca se haya visto.

Lo que cambió de v2 a v3:
- **Partición:** con la semilla 2029, train, val y test son otros. Solo 52 de las 316 publicaciones del test nuevo estaban en el test anterior; las otras 264 se usaron antes para entrenar o elegir modelos con la semilla 43.
- **Mejor representación:** en val, LR y SVM eligen sílabas sin tono (1 a 3) en lugar de caracteres. En test, LR baja de 0.800 a 0.789 y SVM de 0.797 a 0.780.
- **NB:** vuelve a elegir caracteres y sube de 0.775 a 0.782.
- **Modelo de lenguaje:** baja de 0.793 a 0.746; en v2 su resultado en test era alto para lo que daba en val.
- **Vectores:** el preentrenado elige caracteres y sube de 0.737 a 0.742; Word2Vec baja de 0.711 a 0.681 y FastText entrenado de 0.710 a 0.656.
- **McNemar:** el p-valor pasa de 0.023 a 0.058; la ventaja del mejor disperso sobre el mejor denso ya no es significativa al 5 % con un solo umbral.

Lo que cambió de v3 a v4:
- **Partición:** con la semilla 2049, train, val y test vuelven a ser otros. De las 316 publicaciones del test nuevo, 35 estaban en el test de v2 y 45 en el de v3; el resto se usó antes para entrenar o elegir modelos.
- **Mejor representación:** LR y SVM siguen eligiendo sílabas sin tono; NB también pasa a sílabas. En test, SVM sube de 0.780 a 0.806 y LR de 0.789 a 0.793; NB baja de 0.782 a 0.745.
- **Modelo de lenguaje:** elige unigramas (n = 1) y baja de 0.746 a 0.730.
- **Vectores:** el preentrenado vuelve a elegir palabras (0.732); Word2Vec y FastText entrenado eligen sílabas (0.694 y 0.647).
- **McNemar:** con la elección corregida compara LR de sílabas con el preentrenado de palabras: p = 0.032. La ventaja del mejor disperso sobre el mejor denso vuelve a ser significativa al 5 %. En v3, LR y SVM empataban exactamente en val (0.8041), así que la elección no cambia con la corrección; en v2, SVM era claramente el mejor en val.

Los cambios de semilla se decidieron después de ver los resultados de v2. Las conclusiones de P1 y P2 no cambian entre v2, v3 y v4: los modelos dispersos siguen arriba y los vectores no los superan. Lo que sí depende de la partición son los números de un solo test y el p-valor de McNemar (0.023, 0.058 y 0.032). Entre las tres particiones, el F1 macro en test de un mismo modelo varía:

| Modelo | v2 (43) | v3 (2029) | v4 (2049) | Rango |
|---|---|---|---|---|
| LR | 0.800 | 0.789 | 0.793 | 0.011 |
| SVM | 0.797 | 0.780 | 0.806 | 0.026 |
| NB | 0.775 | 0.782 | 0.745 | 0.037 |
| Modelo de lenguaje | 0.793 | 0.746 | 0.730 | 0.063 |
| FastText preentrenado | 0.737 | 0.742 | 0.732 | 0.010 |
| Word2Vec | 0.711 | 0.681 | 0.694 | 0.030 |
| FastText entrenado | 0.710 | 0.656 | 0.647 | 0.063 |

LR y el preentrenado son los más estables; el modelo de lenguaje y FastText entrenado, los que más dependen de la partición.

## Estructura final esperada

```
consolidacion.py      corpus depurado
particion.py          train / val / test
representaciones.py   carga y tokenización (módulo común)
fuga.py               casi duplicados entre particiones
clasicos.py           P1, selección en val
lenguaje.py           P1, modelo de lenguaje por clase, selección en val
vectores.py           P2, selección en val
rasgos.py             P3, análisis descriptivo
robustez.py           controles con validación cruzada en train + val
evaluacion.py         P1 y P2, evaluación final en test
eda.ipynb             análisis exploratorio
analisis_final.ipynb  matrices de confusión, curvas ROC y PR, y análisis de errores en test
figuras.py            guarda en img/ las figuras de los dos notebooks
img/                  figuras en PNG para el reporte y la presentación
particiones/          train.csv, val.csv, test.csv
resultados/           CSV de cada etapa (v1/, v2/ y v3/: evaluaciones anteriores en test)
```

## Orden de ejecución completo

```bash
python consolidacion.py
python particion.py corpus_zh.csv
python fuga.py --umbral 0.9 # revisar y, si procede, --excluir
python clasicos.py
python lenguaje.py
python vectores.py
python rasgos.py
python robustez.py
python evaluacion.py
jupyter execute --inplace eda.ipynb
jupyter execute --inplace analisis_final.ipynb
python figuras.py                          # figuras a img/ (dpi = 200)
```
