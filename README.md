# Censura en redes sociales chinas

Autor(es):

- Esteva Gallegos Carlos Fabián
- Munive Ramírez Ibrahim

## Descripción

Detección y análisis lingüístico de publicaciones censuradas en redes sociales chinas (Sina Weibo). Se trata de un problema de clasificación binaria (censurado / no censurado) acompañado de un análisis de los rasgos léxicos y gramaticales más discriminativos.

Todo el análisis se hace directamente sobre el texto chino. Se descartó trabajar con una traducción automática: en una revisión manual de 30 publicaciones traducidas con `Helsinki-NLP/opus-mt-zh-en`, los términos de censura (五毛 se tradujo como "gulls" o "five-moys"), los nombres propios (薄熙来 como "Bo Xi") y los eufemismos (地沟油 como "gullible oils") salieron mal traducidos, y son justo los rasgos que interesa estudiar.

## Objetivos

- Evaluar qué tan bien distinguen los modelos clásicos (conteos, TF-IDF, n-gramas, Naive Bayes, regresión logística, SVM lineal y un modelo de lenguaje de n-gramas por clase) frente a representaciones basadas en vectores de palabras (Word2Vec y FastText).
- Identificar los términos, n-gramas y categorías gramaticales (POS) asociados a cada clase, incluidos los eufemismos y las variantes de evasión.
- Discutir la validez de la etiqueta "censurado" y las limitaciones del enfoque.

## Preguntas de investigación

- **P1.** ¿Qué desempeño alcanzan los modelos clásicos en la detección de contenido censurado?
- **P2.** ¿Mejoran los vectores de palabras los resultados frente a las representaciones léxicas dispersas, sobre todo ante eufemismos y homófonos?
- **P3.** ¿Qué términos y categorías gramaticales distinguen a cada clase, y difieren entre subdominios?

## Datos

| Fuente | Contenido |
|---|---|
| Corpus de Ng et al. (2018) | 16 CSV: 8 temas, cada uno en versión censurada y no censurada |

**Origen.** Las publicaciones son de 2012 a 2017 y se recuperaron por búsqueda de palabra clave sobre ocho escándalos. Las no censuradas vienen de Sina Weibo y las censuradas de FreeWeibo y WeiboScope, que registran las publicaciones eliminadas por Weibo.

**Etiqueta de censura.** La etiqueta viene de la fuente (FreeWeibo o WeiboScope), no de anotación propia. Es un indicador indirecto y no una confirmación oficial de censura.

**Temas y categorías.** El tema sale del nombre de cada archivo (`<tema>-<etiqueta>.csv`) y se agrupa en las cuatro categorías de Ng et al. (2018):

| Categoría | Temas | Publicaciones | Censuradas |
|---|---|---|---|
| Censura y propaganda en internet | censored, fifty-cent | 951 | 446 |
| Contaminación e inocuidad alimentaria | smog, ditch-oil, melamine, poisonous-milk-powder | 834 | 375 |
| Bo Xilai | boxilai | 200 | 125 |
| Abuso en guarderías | kindergarten | 146 | 53 |

**Limpieza.** `consolidacion.py` une los 16 CSV, quita el espacio de ancho cero (U+200B) y los espacios de los extremos, elimina textos vacíos, elimina los textos con etiquetas contradictorias y conserva una sola copia de cada duplicado. El corpus consolidado tiene 2,131 publicaciones (46.9 % censuradas). El U+200B aparece en el 60.4 % de las no censuradas y en el 2.2 % de las censuradas, así que se quita del texto y solo se usa como control.

**Partición.** Aleatoria estratificada por clase y tema (70/15/15). `fuga.py --excluir` quitó de val y test 8 casi duplicados de publicaciones de train. Quedan 1,491 / 316 / 316 publicaciones en train / val / test.

**Semilla.** Todo lo aleatorio (partición, modelos, validación cruzada, bootstrap y permutaciones) usa la semilla `blade_runner = 2049`, definida en `representaciones.py`. Las evaluaciones v1 y v2 usaron la semilla 43 y la v3, la 2029.

## Estructura

```
consolidacion.py      corpus depurado (corpus_zh.csv)
particion.py          train / val / test
representaciones.py   carga y tokenización (módulo común)
fuga.py               casi duplicados entre particiones
clasicos.py           P1, modelos dispersos, selección en val
lenguaje.py           P1, modelo de lenguaje por clase, selección en val
vectores.py           P2, vectores de palabras, selección en val
rasgos.py             P3, análisis descriptivo
robustez.py           controles con validación cruzada en train + val
evaluacion.py         P1 y P2, evaluación final en test
eda.ipynb             análisis exploratorio
analisis_final.ipynb  matrices de confusión, curvas ROC y PR, y análisis de errores en test
figuras.py            guarda en img/ las figuras de los dos notebooks
img/                  figuras en PNG de los notebooks (el reporte usa algunas)
particiones/          train.csv, val.csv, test.csv
resultados/           CSV de cada etapa (v1/, v2/ y v3/: evaluaciones anteriores en test)
reporte/              reporte en formato ACL (reporte.tex, referencias.bib y reporte.pdf)
presentacion/         presentación interactiva (reveal.js); dibuja sus gráficas desde presentacion/data/, no usa img/
```

Las dependencias, con las versiones usadas en la evaluación v4 (Python 3.10), se instalan con `pip install -r requirements.txt`.

El orden de ejecución, las decisiones de cada etapa y los resultados están en `pipeline.md`. El vector preentrenado `cc.zh.300.vec` (FastText de Common Crawl) se descarga aparte y no está en el repositorio.

## Limitaciones y consideraciones éticas

- La etiqueta de censura es una señal de la fuente; una publicación puede desaparecer por spam, decisión del autor o moderación.
- Las clases vienen de fuentes distintas, por lo que hay diferencias de captura que no dependen del contenido (el U+200B, términos de plataforma). Se controlan en `robustez.py`.
- En el tema fifty-cent (543 de 2 131 publicaciones), las clases se separan casi por una variante del término de búsqueda: el 94.5 % de las no censuradas contiene 五毛党 y el 96.0 % de las censuradas contiene 五毛 sin 党 (porcentajes calculados directamente sobre `corpus_zh.csv`; ningún script los guarda). Es probable que cada fuente se recuperara con una consulta distinta, de modo que el rasgo más fuerte del modelo (*wu mao dang*) refleja la recolección y no un rasgo lingüístico, y las métricas de ese tema pueden estar infladas. Este artefacto no se controló ni se midió: el control de término de búsqueda de `eda.ipynb` usa 五毛, que coincide con ambas variantes, así que no lo detecta. La lectura de 五毛 frente a 五毛党 como insulto frente a término descriptivo en `analisis_final.ipynb` debe tomarse con reserva.
- La partición es aleatoria porque los CSV no traen fecha; puede haber fuga temporal.
- Los datos de 2012 a 2017 podrían no reflejar los criterios de censura actuales.
- El conjunto de test se evaluó cuatro veces; las dos últimas, con otras particiones por los cambios de semilla (ver «Uso de test» en `pipeline.md`). Entre particiones, el F1 macro en test de un mismo modelo cambia hasta 0.06, y el p-valor de McNemar entre el mejor modelo disperso y el mejor denso, entre 0.023 y 0.058.
- Los resultados no se extienden a otros temas ni a otras plataformas: al dejar un tema fuera del entrenamiento, el desempeño cae mucho.
- Los textos pertenecen a personas reales: los usuarios se anonimizan y no se publican identificadores.
- El sistema es un instrumento de análisis; no se propone como herramienta de filtrado o vigilancia.

## Referencias

- Bamman, D., O'Connor, B., & Smith, N. A. (2012). Censorship and deletion practices in Chinese social media. *First Monday*, 17(3).
- Fu, K., Chan, C. H., & Chau, M. (2013). Assessing censorship on microblogs in China. *IEEE Internet Computing*, 17(3), 42–50.
- King, G., Pan, J., & Roberts, M. E. (2013). How censorship in China allows government criticism but silences collective expression. *American Political Science Review*, 107(2), 326–343.
- Ng, K. Y., Feldman, A., Peng, J., & Leberknight, C. (2018). Linguistic characteristics of censorable language on SinaWeibo. *Proceedings of the First Workshop on NLP for Internet Freedom*.
- Arefi, M. N., et al. (2019). Assessing post deletion in Sina Weibo: Multi-modal classification of hot topics. *Proceedings of the Workshop on NLP for Internet Freedom*.
