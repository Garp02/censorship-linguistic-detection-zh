"""
Calcula las curvas ROC en test y las guarda en presentacion/data/roc.json.

resultados/test_predicciones.csv solo guarda la clase predicha, así que este
script hace lo mismo que analisis_final.ipynb: reentrena cada modelo con
train + val (misma configuración de resultados/test_metricas.csv y semilla
blade_runner) y obtiene su puntaje continuo de censura en test.

Cada modelo se incluye solo si pasa dos comprobaciones:
  1. el puntaje, cortado en su umbral, reproduce el 100 % de las predicciones
     de resultados/test_predicciones.csv;
  2. su AUC, redondeado a 3 decimales, coincide con el del reporte.
Si un modelo no se puede reentrenar en este equipo (falta jieba, gensim o el
vector cc.zh.300.vec) o no pasa las comprobaciones, queda como PENDIENTE.

Requiere numpy, pandas y scikit-learn. jieba solo hace falta para el modelo
preentrenado sobre palabras; si no está instalado se usa un sustituto que
impide segmentar palabras, pero permite importar representaciones.py.

El modelo preentrenado necesita los vectores FastText de Common Crawl. Por
defecto se buscan donde los espera vectores.py (cc.zh.300.kv o cc.zh.300.vec
en la raíz del proyecto); con --vectores se puede indicar otro archivo .vec.
vectores.py solo lee las primeras 500 000 palabras (LIMITE), así que basta con
esas líneas del archivo; la copia .kv se guarda junto al .vec indicado.

Uso (desde la raíz del proyecto o desde cualquier carpeta):
    python presentacion/calcular_puntajes.py
    python presentacion/calcular_puntajes.py --vectores ~/.cache/fasttext/cc.zh.300.500k.vec
"""
import os
import sys
import json
import types
import argparse
import importlib.util

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = Path(__file__).resolve().parent / 'data' / 'roc.json'

_args = argparse.ArgumentParser(description='Curvas ROC en test para la presentación.')
_args.add_argument('--vectores', type=Path, default=None,
                   help='archivo .vec de FastText (por defecto, cc.zh.300.kv/.vec en la raíz del proyecto)')
ARGS = _args.parse_args()
VECTORES = ARGS.vectores.expanduser().resolve() if ARGS.vectores else None

# AUC de referencia (analisis_final.ipynb y reporte)
AUC_REPORTE = {
    'dispersa:svm:silabas': 0.875, 'dispersa:lr:silabas': 0.873, 'dispersa:nb:silabas': 0.818,
    'densa:preentrenado:palabras': 0.821, 'lenguaje:lm:caracteres': 0.800,
    'densa:word2vec:silabas': 0.741, 'densa:fasttext:silabas': 0.729, 'base:lr:longitud': 0.602}

# Sustituto de jieba: permite importar representaciones.py sin segmentar palabras
JIEBA_REAL = importlib.util.find_spec('jieba') is not None
if not JIEBA_REAL:
    sustituto = types.ModuleType('jieba')
    sustituto.setLogLevel = lambda *a, **k: None
    sustituto.add_word = lambda *a, **k: None

    def _lcut(*a, **k):
        raise RuntimeError('jieba no está instalado')
    sustituto.lcut = _lcut
    sys.modules['jieba'] = sustituto

GENSIM = importlib.util.find_spec('gensim') is not None

os.chdir(RAIZ)            # los scripts del proyecto usan rutas relativas a la raíz
sys.path.insert(0, str(RAIZ))

import numpy as np                                       # noqa: E402
import pandas as pd                                      # noqa: E402
from sklearn.pipeline import make_pipeline               # noqa: E402
from sklearn.preprocessing import StandardScaler         # noqa: E402
from sklearn.linear_model import LogisticRegression      # noqa: E402
from sklearn.metrics import roc_curve, roc_auc_score     # noqa: E402

import clasicos                                          # noqa: E402
import lenguaje                                          # noqa: E402
from representaciones import blade_runner, resultados, cargar_particiones, tokens  # noqa: E402


def falta(nombre: str):
    """Motivo por el que un modelo no se puede reentrenar aquí, o None."""
    familia, tipo, rep = nombre.split(':')
    if familia == 'densa' and not GENSIM:
        return 'falta gensim'
    if rep == 'palabras' and not JIEBA_REAL:
        return 'falta jieba'
    if tipo == 'preentrenado':
        if VECTORES is not None and not VECTORES.exists():
            return f'no existe {VECTORES}'
        if VECTORES is None and not (RAIZ / 'cc.zh.300.vec').exists() and not (RAIZ / 'cc.zh.300.kv').exists():
            return 'falta el vector cc.zh.300.vec'
    return None


def cargar_preentrenados():
    """Si se indicó --vectores, carga ese archivo en vectores.py (y guarda su copia .kv al lado)."""
    import vectores
    from gensim.models import KeyedVectors
    if VECTORES is None or vectores._wv is not None:
        return
    cache = VECTORES.with_suffix('.kv')
    if cache.exists():
        vectores._wv = KeyedVectors.load(str(cache), mmap='r')
    else:
        print(f'Leyendo {vectores.LIMITE} palabras de {VECTORES} (tarda unos minutos)...')
        vectores._wv = KeyedVectors.load_word2vec_format(str(VECTORES), limit=vectores.LIMITE)
        vectores._wv.save(str(cache))


def puntaje(nombre, cfg, tv, df):
    """Igual que analisis_final.ipynb: reentrena con train + val y devuelve (puntaje, umbral) en test."""
    familia, tipo, rep = nombre.split(':')
    y_tv = tv['censured'].values

    if familia == 'base':
        pipe = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        pipe.fit(np.log1p(tv[['longitud']].values), y_tv)
        return pipe.predict_proba(np.log1p(df[['longitud']].values))[:, 1], 0.5

    if familia == 'lenguaje':
        lm = lenguaje.construir(cfg['n'], cfg['k']).fit(tv['texto_zh'].values, y_tv)
        return np.array([(lm.prior_[1] + lm.log_prob(t, 1)) - (lm.prior_[0] + lm.log_prob(t, 0))
                         for t in df['texto_zh']]), 0.0

    if familia == 'densa':
        import vectores
        if tipo == 'preentrenado':
            cargar_preentrenados()
        pipe = vectores.construir(tipo, cfg['C'], blade_runner)
    else:
        pipe = clasicos.construir(tipo, cfg['ngramas'], cfg[clasicos.REJILLA[tipo][0]], blade_runner)

    pipe.fit(tokens(tv, rep), y_tv)
    X_p = tokens(df, rep)
    if tipo == 'svm':
        return pipe.decision_function(X_p), 0.0
    return pipe.predict_proba(X_p)[:, 1], 0.5


def main():
    p = cargar_particiones()
    tv = pd.concat([p['train'], p['val']], ignore_index=True)
    test = p['test']
    pred = pd.read_csv(resultados / 'test_predicciones.csv', encoding='utf-8')
    assert (pred['texto_zh'] == test['texto_zh']).all(), 'test_predicciones.csv no está alineado con test.csv'
    metricas = pd.read_csv(resultados / 'test_metricas.csv')
    y = test['censured'].values

    salida = {'n_test': int(len(y)), 'positivos': int(y.sum()), 'modelos': {}, 'pendientes': {}}

    for _, fila in metricas.iterrows():
        nombre = fila['modelo']
        if nombre == 'base:mayoritaria:-':
            continue            # puntaje constante: no tiene curva
        motivo = falta(nombre)
        if motivo:
            salida['pendientes'][nombre] = motivo
            print(f'{nombre:<30} PENDIENTE ({motivo})')
            continue

        s, umbral = puntaje(nombre, json.loads(fila['config']), tv, test)
        coincide = float(((s > umbral).astype(int) == pred[nombre].values).mean())
        auc = float(roc_auc_score(y, s))
        ok = coincide == 1.0 and round(auc, 3) == AUC_REPORTE[nombre]
        print(f'{nombre:<30} reproduce {coincide * 100:.1f} % | AUC {auc:.4f} (reporte {AUC_REPORTE[nombre]})'
              f' -> {"OK" if ok else "NO COINCIDE"}')
        if not ok:
            salida['pendientes'][nombre] = (f'no coincide: reproduce {coincide * 100:.1f} % de las predicciones, '
                                            f'AUC {auc:.4f} frente a {AUC_REPORTE[nombre]}')
            continue

        fpr, tpr, _ = roc_curve(y, s)
        pred_u = (s > umbral).astype(int)
        tp = int(((pred_u == 1) & (y == 1)).sum())
        fp = int(((pred_u == 1) & (y == 0)).sum())
        salida['modelos'][nombre] = {
            'auc': auc, 'umbral': umbral,
            'fpr': [float(v) for v in fpr], 'tpr': [float(v) for v in tpr],
            'punto_umbral': {'fpr': fp / int((y == 0).sum()), 'tpr': tp / int((y == 1).sum())},
            'reproduce_predicciones': coincide}

    with open(SALIDA, 'w', encoding='utf-8') as f:
        json.dump(salida, f, ensure_ascii=False)
    print(f'Escrito {SALIDA.relative_to(RAIZ)}')


if __name__ == '__main__':
    main()
