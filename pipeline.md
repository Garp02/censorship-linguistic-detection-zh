# Flujo de trabajo para terminar el proyecto

Este documento ordena las etapas para responder P1, P2 y P3. Cada etapa tiene su script, sus entradas, sus salidas y lo que se debe decidir o reportar con ellas. El EDA (`eda.ipynb`) documenta los problemas de los datos que motivan varias de estas etapas.

## Reglas generales

- **Semilla.** Todos los scripts usan 43 por defecto (`--seed`).
- **Métrica principal.** F1 macro. Las clases están casi balanceadas (47 % censurado), pero el F1 macro castiga igual los errores de ambas clases.
- **Uso de las particiones.**
  - `train`: ajustar vectorizadores, vectores y modelos.
  - `val`: elegir representación, modelo e hiperparámetros.
  - `train + val`: controles de robustez con validación cruzada (etapa 8).
  - `test`: solo en la etapa 9. Ya se usó dos veces; ver [Uso de test](#uso-de-test).
- **Sin fuga.** Todo lo que aprende de los datos (vocabulario, IDF, Word2Vec, escalado, modelos de lenguaje) se ajusta solo con los datos de entrenamiento de cada etapa.
- **Resultados.** Todos los CSV de salida van a `resultados/`. La primera evaluación quedó archivada en `resultados/v1/`.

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
    F --> I[Reporte final]
    S --> I
    H --> I
```

## Etapas

| # | Etapa | Script | Pregunta | Estado | Tiempo aprox. |
|---|---|---|---|---|---|
| 0 | Consolidación del corpus | `consolidacion.py` | - | Hecho | segundos |
| 1 | Partición estratificada | `particion.py` | - | Hecho | segundos |
| 2 | Revisión de casi duplicados | `fuga.py` | - | Hecho | segundos |
| 3 | Traducción (control) | - | - | Descartada | - |
| 4 | Modelos clásicos | `clasicos.py` | P1 | Hecho | 30 s |
| 5 | Modelo de lenguaje por clase | `lenguaje.py` | P1 | Hecho | 20 s |
| 6 | Vectores de palabras | `vectores.py` | P2 | Hecho | 1-3 min (más la primera carga de FastText) |
| 7 | Rasgos discriminativos | `rasgos.py` | P3 | Hecho | 15 s |
| 8 | Controles de robustez | `robustez.py` | P1, P2 | Hecho | 1 min |
| 9 | Evaluación final en test | `evaluacion.py` | P1, P2 | Hecho | 1 min |
| 10 | Reporte y README | - | Todas | Pendiente | - |

`representaciones.py` no es una etapa: lo importan los demás scripts. Tiene la carga de particiones y las funciones que convierten el texto en tokens (palabras con jieba, caracteres, sílabas y bigramas de sílabas).

### 0 y 1. Corpus y partición (hechos)

```bash
python consolidacion.py
python particion.py corpus_zh.csv --salida particiones --seed 43
```

Resultado: 1491 / 320 / 320 publicaciones, estratificadas por clase y tema.

### 2. Casi duplicados entre particiones

`particion.py` solo elimina los duplicados exactos. Un retuit con un carácter distinto puede quedar en train y en test, y así inflar las métricas.

```bash
python fuga.py --umbral 0.9            # solo reporta
python fuga.py --umbral 0.9 --excluir  # quita los casi duplicados de val y test
```

- **Salida:** `resultados/casi_duplicados.csv`.
- **Hecho (29/11/2026):** los 7 pares (4 en val y 3 en test) eran la misma publicación reenviada con un prefijo o firma distinta, así que se excluyeron. Val quedó en 316 y test en 317. Uno de los pares de val tenía la etiqueta contraria a su copia en train.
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
- **Qué revisar:** si el mejor valor de un hiperparámetro queda en el borde de la rejilla, ampliar `REJILLA` y volver a correr. Las configuraciones elegidas para test quedan dentro de la rejilla; LR sobre palabras sigue en el borde (C = 1000), pero no es la mejor de su modelo.
- **Resultado (val):**

| Modelo | Mejor representación | F1 macro en val |
|---|---|---|
| SVM | caracteres 1-3 | 0.789 |
| LR | caracteres 1-3 | 0.782 |
| NB | palabras 1-2 | 0.778 |
| Solo longitud | - | 0.552 |

Con las palabras de un carácter, NB sobre palabras sube de 0.746 a 0.778 y pasa a ser su mejor representación.

### 5. Modelo de lenguaje por clase (P1)

```bash
python lenguaje.py
```

- **Qué hace:** un modelo de n-gramas de caracteres por clase, con suavizado add-k. Cada publicación va a la clase con mayor log P(c) + log P(texto | c). Con unigramas equivale a Naive Bayes sobre caracteres.
- **Rejilla:** n de 1 a 3; k de 0.01 a 5.
- **Salida:** `resultados/lenguaje_val.csv`.
- **Resultado (val):** el mejor es n = 2, k = 1 (0.751). Los trigramas empeoran (≤ 0.69): con 1491 publicaciones hay demasiados contextos sin observar y add-k no alcanza.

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
- **Resultado (val):**
  - El preentrenado sobre palabras llega a 0.749.
  - FastText entrenado sobre palabras, a 0.711.
  - Word2Vec, a 0.684.
  - Sobre sílabas, a 0.65.
- **Para P2:** el corpus es muy pequeño para entrenar vectores propios. Además, el 12 % de los tokens no está en el vocabulario del preentrenado, justo los términos del tema (五毛, 地沟油, 红黄蓝).

### 7. Rasgos discriminativos (P3)

```bash
python rasgos.py --top 20 --permutaciones 50
```

Es descriptivo y usa el corpus completo (las tres particiones, 2124 publicaciones).

- **Razón de Naive Bayes:** λ(w) = log P(w | censurado) − log P(w | no censurado), con suavizado de Laplace, sobre palabras y bigramas de sílabas, global y por categoría. Reemplaza al log-odds, que no se vio en el curso.
- **Términos consistentes:** los que apuntan a la misma clase en todas las categorías donde aparecen (al menos 3).
  - Censurado: 特色, 主席, 毛, 公民, 文革, 体制, 权力, 贪腐, 人民.
  - No censurado: 这件, 真的, 道德, 伤害, 生活, 怎么.
- **Jaccard contra azar:** el solapamiento de las listas entre categorías es pequeño (0.017 a 0.030), pero mayor que el percentil 95 del azar (0.009 a 0.016). Los términos son sobre todo propios de cada tema, con un núcleo común pequeño.
- **Del tema al sistema:** las publicaciones con términos sistémicos tienen más probabilidad de estar censuradas dentro de cada categoría (CMH, OR = 3.34, p < 0.001), con un efecto distinto por categoría (p de homogeneidad < 0.001). La lista se fijó después de ver los datos; es exploratorio.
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
| SVM de caracteres | 0.801 ± 0.022 |
| Modelo de lenguaje | 0.761 ± 0.023 |
| FastText preentrenado | 0.750 ± 0.024 |
| Solo longitud | 0.568 |

- **Sesgos de captura:**
  - La bandera U+200B sola llega a 0.773.
  - Los caracteres sobre el texto crudo (con U+200B) llegan a 0.850, frente a 0.813 sin él.
  - Borrar los términos de plataforma baja el mejor modelo de 0.804 a 0.791.
- **Regla de palabras políticas:** 0.517, por debajo de la longitud sola.
- **Dejar un tema fuera:** los tres modelos bajan a 0.44-0.49 en boxilai y a 0.50-0.67 en smog y fifty-cent. Buena parte de lo que aprenden son pistas propias de cada tema. El modelo de lenguaje es el que menos cae en smog (0.667) y fifty-cent (0.615).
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
   - McNemar entre el mejor modelo disperso y el mejor denso (elegidos por val), para P2.
- **Salidas:** `test_metricas.csv`, `test_confusion.csv`, `test_por_tema.csv`, `test_por_longitud.csv`, `test_eufemismos.csv`, `test_mcnemar.csv`, `test_predicciones.csv`.
- **Resultado (test, v2):**

| Modelo | F1 macro | IC 95 % |
|---|---|---|
| LR, caracteres | 0.800 | 0.754-0.845 |
| SVM, caracteres | 0.797 | 0.752-0.842 |
| Modelo de lenguaje | 0.793 | 0.747-0.834 |
| NB, palabras | 0.775 | 0.729-0.819 |
| FastText preentrenado | 0.737 | 0.689-0.786 |
| FastText entrenado | 0.710 | - |
| Word2Vec | 0.711 | - |
| Solo longitud | 0.560 | - |
| Clase mayoritaria | 0.346 | - |

  - McNemar entre SVM y preentrenado: p = 0.023.
- **Cuidado:**
  - Solo 7 publicaciones de test tienen un eufemismo de la lista; ese desglose no permite concluir nada.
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
  - La comparación con Ng et al.: 0.64 de exactitud sin rasgos de tema, línea base humana de 63.5 %.
- **Análisis de errores:** leer en `test_predicciones.csv` una muestra de falsos positivos y falsos negativos del mejor modelo; kindergarten es el tema con más errores.
- **README:** actualizado (30/11/2026): origen 2012-2017, temas y categorías de Ng et al., partición con semilla 43 y `fuga.py --excluir`, y traducción descartada.

## Uso de test

Test se evaluó dos veces. Hay que decirlo en el reporte.

| Versión | Fecha | Motivo | Archivos |
|---|---|---|---|
| v1 | 29/11/2026 | Primera evaluación. | `resultados/v1/` |
| v2 | 29/11/2026 | Se corrigió un error de preprocesamiento (el filtro de palabras de 2 o más caracteres perdía el 38.6 % de los tokens), se agregó el diccionario de usuario de jieba y se agregó el modelo de lenguaje por clase. | `resultados/` |

Lo que cambió de v1 a v2:
- **Modelos de caracteres:** no cambian, porque no usan jieba (LR 0.800, SVM 0.797).
- **Naive Bayes:** ahora elige palabras en lugar de caracteres. En val sube un poco (0.778 frente a 0.775), pero en test baja (0.775 frente a 0.787). Es un ejemplo de que elegir por diferencias pequeñas en val no garantiza mejorar en test.
- **Vectores:** el preentrenado sube de 0.713 a 0.737 y Word2Vec de 0.662 a 0.711.
- **McNemar:** el p-valor pasa de 0.002 a 0.023.

Los cambios de v2 se decidieron por un error encontrado en el EDA, no por los resultados de test. Aun así, test ya no es una muestra que nunca se haya visto.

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
particiones/          train.csv, val.csv, test.csv
resultados/           CSV de cada etapa (v1/: primera evaluación en test)
```

## Orden de ejecución completo

```bash
python fuga.py --umbral 0.9                # revisar y, si procede, --excluir
python clasicos.py
python lenguaje.py
python vectores.py
python rasgos.py
python robustez.py
python evaluacion.py
```
