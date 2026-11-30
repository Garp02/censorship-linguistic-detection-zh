"""
Evaluación final en test (P1 y P2). Cada corrida usa test otra vez; ya se usó
dos veces (ver «Uso de test» en pipeline.md).

1. Lee los resultados de validación (clasicos_val.csv, vectores_val.csv y
   lenguaje_val.csv) y elige la mejor configuración de cada modelo por F1
   macro en val.
2. Reentrena cada modelo elegido con train + val.
3. Evalúa en test:
   - F1 macro, exactitud, precisión y exhaustividad de la clase censurada,
     con intervalo bootstrap del 95 % para el F1 macro.
   - F1 macro por tema.
   - F1 macro por tercil de longitud (control del sesgo de longitud).
   - F1 macro en publicaciones con y sin términos de la lista de eufemismos.
   - Matriz de confusión de cada modelo.
   - Prueba de McNemar entre el mejor modelo disperso y el mejor denso.

Salida en resultados/: test_metricas.csv, test_por_tema.csv,
test_por_longitud.csv, test_eufemismos.csv, test_confusion.csv,
test_mcnemar.csv y test_predicciones.csv.

Uso:
    python evaluacion.py
    python evaluacion.py --bootstrap 2000
"""
# %% Bibliotecas
import json
import argparse
import numpy as np
import pandas as pd
import lenguaje
import clasicos
import vectores

from sklearn.pipeline import make_pipeline
from sklearn.dummy import DummyClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from statsmodels.stats.contingency_tables import mcnemar
from sklearn.metrics import f1_score, accuracy_score, precision_score, recall_score, confusion_matrix
from representaciones import blade_runner, resultados, cargar_particiones, tokens

# Lista inicial de eufemismos y variantes de evasión conocidos en Weibo.
# Es una lista de partida: hay que revisarla a mano y ampliarla con lo que
# salga de rasgos.py antes de reportar. No incluye 五毛, que define el tema
# fifty-cent, ni 和谐 y 屏蔽, que casi siempre aparecen en sentido literal.
EUFEMISMOS = ['河蟹', '翻墙', '天朝', '兲朝', '赵家', '屁民', '被自杀', '喝茶', '敏感词',
              '草泥马', '维稳', '跨省', '被消失', '你懂的', '西朝鲜', '土共', '墙国', '小黑屋']

# %% Funciones
def elegir(tabla: pd.DataFrame) -> pd.DataFrame:
    """Mejor configuración en val de cada (familia, modelo)."""
    tabla = tabla.sort_values('f1_macro_val', ascending = False)
    return tabla.groupby(['familia', 'modelo']).head(1)

def ajustar_y_predecir(fila, entrenamiento: pd.DataFrame, prueba: pd.DataFrame, blade_runner: int) -> np.ndarray:
    """Reentrena la configuración de la fila con entrenamiento y predice prueba."""
    y = entrenamiento['censured'].values
    cfg = json.loads(fila['config'])

    if fila['familia'] == 'base':

        if fila['modelo'] == 'mayoritaria':

            dummy = DummyClassifier(strategy = 'most_frequent').fit(np.zeros((len(y), 1)), y)
            return dummy.predict(np.zeros((len(prueba), 1)))

        pipe = make_pipeline(StandardScaler(), LogisticRegression(max_iter = 1000))
        pipe.fit(np.log1p(entrenamiento[['longitud']].values), y)
        return pipe.predict(np.log1p(prueba[['longitud']].values))

    if fila['familia'] == 'lenguaje':

        pipe = lenguaje.construir(cfg['n'], cfg['k'])
        return pipe.fit(entrenamiento['texto_zh'].values, y).predict(prueba['texto_zh'].values)

    X_e, X_p = tokens(entrenamiento, fila['representacion']), tokens(prueba, fila['representacion'])

    if fila['familia'] == 'densa':

        pipe = vectores.construir(fila['modelo'], cfg['C'], blade_runner)

    else:

        param = clasicos.REJILLA[fila['modelo']][0]
        pipe = clasicos.construir(fila['modelo'], cfg['ngramas'], cfg[param], blade_runner)

    return pipe.fit(X_e, y).predict(X_p)

def f1m(y, pred) -> float:
    """F1 macro."""
    return f1_score(y, pred, average = 'macro')

def bootstrap(y, pred, n: int, blade_runner: int) -> tuple:
    """Intervalo del 95 % del F1 macro remuestreando las publicaciones de test."""
    rng = np.random.default_rng(blade_runner)
    idx = rng.integers(0, len(y), size = (n, len(y)))
    vals = [f1m(y[i], pred[i]) for i in idx]

    return np.percentile(vals, 2.5), np.percentile(vals, 97.5)

def por_grupo(y, preds: dict, grupo: pd.Series) -> pd.DataFrame:
    """F1 macro de cada modelo dentro de cada grupo, con el tamaño del grupo."""
    filas = []

    for g in grupo.unique():

        m = (grupo == g).values
        fila = {'grupo': g, 'n': m.sum(), 'censurados': y[m].sum()}

        for nombre, pred in preds.items():

            # Con una sola clase en el grupo, el F1 macro no es interpretable
            fila[nombre] = f1m(y[m], pred[m]) if len(set(y[m])) > 1 else np.nan

        filas.append(fila)

    return pd.DataFrame(filas).sort_values('grupo').round(3)

# %% Main
if __name__ == '__main__':

    ap = argparse.ArgumentParser(description = __doc__,
                                 formatter_class = argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--bootstrap', type = int, default = 1000, help = 'Remuestreos para el intervalo')
    ap.add_argument('--blade_runner', type = int, default = blade_runner, help = 'Semilla aleatoria')
    args = ap.parse_args()

    tablas = []

    for nombre in ['clasicos_val.csv', 'vectores_val.csv', 'lenguaje_val.csv']:

        ruta = resultados / nombre

        if not ruta.exists():

            raise FileNotFoundError(f'Falta {ruta}. Corre antes clasicos.py, vectores.py y lenguaje.py')

        tablas.append(pd.read_csv(ruta))

    elegidos = elegir(pd.concat(tablas, ignore_index = True))
    print('Configuraciones elegidas en val:')
    print(elegidos.to_string(index = False))

    p = cargar_particiones()
    entrenamiento = pd.concat([p['train'], p['val']], ignore_index = True)
    test = p['test']
    y = test['censured'].values

    preds, metricas, confusion = {}, [], []

    for _, fila in elegidos.iterrows():

        nombre = f"{fila['familia']}:{fila['modelo']}:{fila['representacion']}"
        print(f'\nEntrenando {nombre}...')
        pred = ajustar_y_predecir(fila, entrenamiento, test, args.blade_runner)
        preds[nombre] = pred
        bajo, alto = bootstrap(y, pred, args.bootstrap, args.blade_runner)
        metricas.append({'modelo': nombre, 'config': fila['config'],
                         'f1_macro_val': fila['f1_macro_val'],
                         'f1_macro_test': f1m(y, pred), 'ic95_bajo': bajo, 'ic95_alto': alto,
                         'exactitud': accuracy_score(y, pred),
                         'precision_censurado': precision_score(y, pred, zero_division = 0),
                         'exhaustividad_censurado': recall_score(y, pred, zero_division = 0)})
        (vn, fp), (fn, vp) = confusion_matrix(y, pred, labels = [0, 1])
        confusion.append({'modelo': nombre, 'verdaderos_no_censurados': vn, 'falsos_censurados': fp,
                          'falsos_no_censurados': fn, 'verdaderos_censurados': vp})

    metricas = pd.DataFrame(metricas).sort_values('f1_macro_test', ascending = False).round(3)
    print('\n== Métricas en test ==')
    print(metricas.drop(columns = 'config').to_string(index = False))

    # Desgloses
    terciles = pd.qcut(test['longitud'], 3, labels = ['corta', 'media', 'larga'])
    tiene_euf = test['texto_zh'].apply(lambda s: any(e in s for e in EUFEMISMOS))
    tiene_euf = tiene_euf.map({True: 'con eufemismo', False: 'sin eufemismo'})

    por_tema = por_grupo(y, preds, test['tema'])
    por_longitud = por_grupo(y, preds, terciles.astype(str))
    eufemismos = por_grupo(y, preds, tiene_euf)

    print('\n== F1 macro por tema ==')
    print(por_tema.to_string(index = False))
    print('\n== F1 macro por tercil de longitud ==')
    print(por_longitud.to_string(index = False))
    print('\n== F1 macro con y sin eufemismos ==')
    print(eufemismos.to_string(index = False))

    # McNemar: mejor disperso contra mejor denso (P2), elegidos por F1 en val, no en test.
    # Se usa la tabla de val sin el redondeo a 3 decimales de metricas: con el redondeo,
    # dos modelos casi empatados en val se desempataban de forma arbitraria.
    por_val = elegidos.sort_values('f1_macro_val', ascending = False, kind = 'mergesort')
    por_val = por_val.assign(modelo = por_val['familia'] + ':' + por_val['modelo'] + ':' + por_val['representacion'])
    mejor = {f: por_val[por_val['familia'] == f].iloc[0]['modelo']
             for f in ['dispersa', 'densa'] if (por_val['familia'] == f).any()}
    pruebas = []

    if len(mejor) == 2:

        a, b = preds[mejor['dispersa']] == y, preds[mejor['densa']] == y
        tabla = [[(a & b).sum(), (a & ~b).sum()], [(~a & b).sum(), (~a & ~b).sum()]]
        r = mcnemar(tabla, exact = True)
        pruebas.append({'modelo_a': mejor['dispersa'], 'modelo_b': mejor['densa'],
                        'solo_a_acierta': tabla[0][1], 'solo_b_acierta': tabla[1][0],
                        'p_valor': round(r.pvalue, 4)})
        print(f"\nMcNemar {mejor['dispersa']} vs {mejor['densa']}: p = {r.pvalue:.4f}")

    # Guardado
    resultados.mkdir(exist_ok = True)
    metricas.to_csv(resultados / 'test_metricas.csv', index = False, encoding = 'utf-8')
    por_tema.to_csv(resultados / 'test_por_tema.csv', index = False, encoding = 'utf-8')
    por_longitud.to_csv(resultados / 'test_por_longitud.csv', index = False, encoding = 'utf-8')
    eufemismos.to_csv(resultados / 'test_eufemismos.csv', index = False, encoding = 'utf-8')
    pd.DataFrame(confusion).to_csv(resultados / 'test_confusion.csv', index = False, encoding = 'utf-8')
    pd.DataFrame(pruebas).to_csv(resultados / 'test_mcnemar.csv', index = False, encoding = 'utf-8')

    salida = test[['texto_zh', 'tema', 'longitud', 'censured']].copy()

    for nombre, pred in preds.items(): salida[nombre] = pred

    salida.to_csv(resultados / 'test_predicciones.csv', index = False, encoding = 'utf-8')
    print(f'\nListo. Archivos en: {resultados.resolve()}')
