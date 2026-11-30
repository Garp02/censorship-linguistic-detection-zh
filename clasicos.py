"""
P1: modelos clásicos sobre representaciones dispersas (conteos y TF-IDF).

Ajusta cada combinación de representación, rango de n-gramas, modelo e
hiperparámetro con train y la evalúa en val (F1 macro). Test no se toca aquí.

- Naive Bayes multinomial sobre conteos (alpha).
- Regresión logística sobre TF-IDF (C).
- SVM lineal sobre TF-IDF (C).
- Líneas base: clase mayoritaria y regresión logística con solo log(longitud).

Salida: resultados/clasicos_val.csv, una fila por configuración, ordenada por F1 macro.

Uso:
    python clasicos.py
    python clasicos.py --representaciones palabras caracteres
"""
# %% Bibliotecas
import json
import argparse
import numpy as np
import pandas as pd

from itertools import product
from sklearn.svm import LinearSVC
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.dummy import DummyClassifier
from sklearn.naive_bayes import MultinomialNB
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from representaciones import blade_runner, resultados, identidad, cargar_particiones, tokens

# Rango de n-gramas a probar por representación. Las sílabas sueltas pierden
# mucha información (EDA), por eso se prueban solo con bigramas y trigramas.
NGRAMAS = {
    'palabras': [(1, 1), (1, 2)],
    'caracteres': [(1, 1), (1, 2), (1, 3)],
    'silabas': [(1, 2), (1, 3)],
    'bigramas_silabas': [(1, 1)]}

# Modelo -> (hiperparámetro, valores)
REJILLA = {
    'nb': ('alpha', [0.1, 0.5, 1.0, 2.0, 5.0]),
    'lr': ('C', [1.0, 10.0, 100.0, 1000.0]),
    'svm': ('C', [0.1, 1.0, 10.0, 100.0])}

# %% Funciones
def vectorizador(modelo: str, ngramas: tuple, min_df: int = 2):
    """Conteos para Naive Bayes y TF-IDF para los modelos lineales."""
    clase = CountVectorizer if modelo == 'nb' else TfidfVectorizer
    extra = {} if modelo == 'nb' else {'sublinear_tf': True}

    return clase(tokenizer = identidad, preprocessor = identidad, token_pattern = None,
                 lowercase = False, ngram_range = tuple(ngramas), min_df = min_df, **extra)

def construir(modelo: str, ngramas: tuple, valor: float, blade_runner: int = blade_runner):
    """Pipeline sin ajustar: vectorizador + clasificador."""
    if modelo == 'nb': clf = MultinomialNB(alpha = valor)
    elif modelo == 'lr': clf = LogisticRegression(C = valor, max_iter = 3000, random_state = blade_runner)
    elif modelo == 'svm': clf = LinearSVC(C = valor, random_state = blade_runner)
    else: raise ValueError(f'Modelo desconocido: {modelo}')

    return make_pipeline(vectorizador(modelo, ngramas), clf)

def lineas_base(train: pd.DataFrame, val: pd.DataFrame) -> list:
    """F1 macro en val de la clase mayoritaria y de la longitud sola."""
    y_tr, y_va = train['censured'], val['censured']

    dummy = DummyClassifier(strategy = 'most_frequent').fit(np.zeros((len(train), 1)), y_tr)
    pred_d = dummy.predict(np.zeros((len(val), 1)))

    solo_longitud = make_pipeline(StandardScaler(), LogisticRegression(max_iter = 1000))
    solo_longitud.fit(np.log1p(train[['longitud']].values), y_tr)
    pred_l = solo_longitud.predict(np.log1p(val[['longitud']].values))

    return [{'familia': 'base', 'representacion': '-', 'modelo': 'mayoritaria', 'config': '{}',
             'f1_macro_val': f1_score(y_va, pred_d, average = 'macro')},
            {'familia': 'base', 'representacion': 'longitud', 'modelo': 'lr', 'config': '{}',
             'f1_macro_val': f1_score(y_va, pred_l, average = 'macro')}]

# %% Main
if __name__ == '__main__':

    ap = argparse.ArgumentParser(description = __doc__,
                                 formatter_class = argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--representaciones', nargs = '+',
                    default = ['palabras', 'caracteres', 'silabas', 'bigramas_silabas'])
    ap.add_argument('--salida', default = 'clasicos_val.csv', help = 'Nombre del CSV en resultados/')
    ap.add_argument('--blade_runner', type = int, default = blade_runner, help = 'Semilla aleatoria')
    args = ap.parse_args()

    p = cargar_particiones()
    y_tr, y_va = p['train']['censured'].values, p['val']['censured'].values
    resultados.mkdir(exist_ok = True)

    filas = lineas_base(p['train'], p['val'])

    for rep in args.representaciones:

        X_tr, X_va = tokens(p['train'], rep), tokens(p['val'], rep)
        print(f'\n== {rep} ==')

        for modelo, ngramas in product(REJILLA, NGRAMAS[rep]):

            param, valores = REJILLA[modelo]

            for valor in valores:

                pipe = construir(modelo, ngramas, valor, args.blade_runner).fit(X_tr, y_tr)
                f1 = f1_score(y_va, pipe.predict(X_va), average = 'macro')
                config = {'ngramas': list(ngramas), param: valor}
                filas.append({'familia': 'dispersa', 'representacion': rep, 'modelo': modelo,
                              'config': json.dumps(config), 'f1_macro_val': f1})
                print(f'{modelo:>4} {str(ngramas):>7} {param}={valor:<5} F1 macro = {f1:.3f}')

    tabla = pd.DataFrame(filas).sort_values('f1_macro_val', ascending = False)
    tabla['f1_macro_val'] = tabla['f1_macro_val'].round(4)
    tabla.to_csv(resultados / args.salida, index = False, encoding = 'utf-8')

    print('\nMejor configuración por representación y modelo:')
    print(tabla.groupby(['representacion', 'modelo']).head(1).to_string(index = False))
    print(f'\nListo. Resultados en: {(resultados / args.salida).resolve()}')
