"""
P1: modelo de lenguaje de n-gramas de caracteres por clase.

Se entrena un modelo de lenguaje con las publicaciones censuradas y otro con las
no censuradas. Cada publicación se asigna a la clase c que maximiza

    log P(c) + log P(texto | modelo de c)

Con unigramas equivale a Naive Bayes sobre caracteres; con bigramas y trigramas
cada carácter se condiciona en los anteriores. Se usa suavizado add-k sobre un
vocabulario que incluye un símbolo para caracteres desconocidos.

Ajusta con train y evalúa en val cada combinación de n y k (F1 macro).

Salida: resultados/lenguaje_val.csv, con las mismas columnas que clasicos_val.csv.

Uso:
    python lenguaje.py
"""
# %% Bibliotecas
import re
import json
import math
import argparse
import numpy as np
import pandas as pd

from collections import Counter
from sklearn.metrics import f1_score
from sklearn.base import BaseEstimator, ClassifierMixin
from representaciones import resultados, cargar_particiones

VALORES_N = [1, 2, 3]
VALORES_K = [0.01, 0.1, 0.5, 1.0, 2.0, 5.0]

# %% Funciones
def solo_han(texto: str) -> list:
    """Caracteres chinos del texto, en orden."""
    return re.findall(r'[一-鿿]', str(texto))

class ModeloLenguaje(BaseEstimator, ClassifierMixin):
    """Un modelo de lenguaje de n-gramas de caracteres por clase, con suavizado add-k."""

    def __init__(self, n = 2, k = 1.0):
        self.n = n
        self.k = k

    def _secuencia(self, texto):
        return ['<s>'] * (self.n - 1) + solo_han(texto) + ['</s>']

    def fit(self, X, y):
        y = np.asarray(y)
        self.classes_ = np.unique(y)
        self.conteos_, vocab = {}, set()

        for c in self.classes_:

            conteos = {}

            for texto in np.asarray(X)[y == c]:

                s = self._secuencia(texto)
                vocab.update(s)

                for i in range(self.n - 1, len(s)):

                    conteos.setdefault(tuple(s[i - self.n + 1:i]), Counter())[s[i]] += 1

            # Total por contexto, para no sumarlo en cada predicción
            self.conteos_[c] = {ctx: (cnt, sum(cnt.values())) for ctx, cnt in conteos.items()}

        self.V_ = len(vocab) + 1 # +1 para caracteres desconocidos
        self.prior_ = {c: math.log((y == c).mean()) for c in self.classes_}
        return self

    def log_prob(self, texto, c) -> float:
        """log P(texto | modelo de la clase c)."""
        s = self._secuencia(texto)
        lp = 0.0

        for i in range(self.n - 1, len(s)):

            cnt, total = self.conteos_[c].get(tuple(s[i - self.n + 1:i]), (Counter(), 0))
            lp = lp + math.log((cnt[s[i]] + self.k) / (total + self.k * self.V_))

        return lp

    def predict(self, X):
        return np.array([max(self.classes_, key = lambda c: self.prior_[c] + self.log_prob(t, c)) for t in X])

def construir(n: int, k: float):
    """Modelo sin ajustar, con la misma firma que en clasicos.py y vectores.py."""
    return ModeloLenguaje(n = n, k = k)

# %% Main
if __name__ == '__main__':

    ap = argparse.ArgumentParser(description = __doc__,
                                 formatter_class = argparse.RawDescriptionHelpFormatter)
    ap.parse_args()

    p = cargar_particiones()
    X_tr, X_va = p['train']['texto_zh'].values, p['val']['texto_zh'].values
    y_tr, y_va = p['train']['censured'].values, p['val']['censured'].values
    resultados.mkdir(exist_ok = True)

    filas = []

    for n in VALORES_N:

        for k in VALORES_K:

            f1 = f1_score(y_va, construir(n, k).fit(X_tr, y_tr).predict(X_va), average = 'macro')
            filas.append({'familia': 'lenguaje', 'representacion': 'caracteres', 'modelo': 'lm',
                          'config': json.dumps({'n': n, 'k': k}), 'f1_macro_val': f1})
            print(f'n={n} k={k:<5} F1 macro = {f1:.3f}')

    tabla = pd.DataFrame(filas).sort_values('f1_macro_val', ascending = False)
    tabla['f1_macro_val'] = tabla['f1_macro_val'].round(4)
    tabla.to_csv(resultados / 'lenguaje_val.csv', index = False, encoding = 'utf-8')

    print('\nMejor configuración:')
    print(tabla.head(1).to_string(index = False))
    print(f'\nListo. Resultados en: {(resultados / "lenguaje_val.csv").resolve()}')
