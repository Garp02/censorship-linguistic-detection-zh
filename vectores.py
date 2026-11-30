"""
P2: representaciones densas con vectores de palabras.

Cada publicación se representa como el promedio de los vectores de sus tokens
y se clasifica con regresión logística. Se ajusta con train y se evalúa en val.

- preentrenado: FastText de Common Crawl en chino (cc.zh.300.vec). Si una
  palabra no está en el vocabulario, se usa el promedio de sus caracteres.
- word2vec: Word2Vec (skip-gram) entrenado solo con train.
- fasttext: FastText entrenado solo con train. Sus n-gramas de caracteres dan
  vector a palabras nuevas, lo que puede ayudar con variantes y eufemismos.

Los modelos entrenados también se prueban sobre sílabas sin tono: dos
homófonos comparten sílabas, así que comparten vector.

El archivo cc.zh.300.vec pesa 4.5 GB. La primera vez se leen sus LIMITE palabras
más frecuentes y se guarda una copia en cc.zh.300.kv para cargar más rápido.

Salida: resultados/vectores_val.csv, con las mismas columnas que clasicos_val.csv.

Uso:
    python vectores.py
    python vectores.py --tipos word2vec fasttext
"""
# %% Bibliotecas
import json
import argparse
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.metrics import f1_score
from gensim.models import KeyedVectors
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from gensim.models import Word2Vec, FastText
from sklearn.linear_model import LogisticRegression
from sklearn.base import BaseEstimator, TransformerMixin
from representaciones import blade_runner, resultados, cargar_particiones, tokens

ARCHIVO = Path('cc.zh.300.vec')
CACHE = Path('cc.zh.300.kv')
LIMITE = 500000 # palabras más frecuentes a cargar, para ahorrar memoria

# Tipo de vector -> representaciones con las que se prueba
COMBINACIONES = {
    'preentrenado': ['palabras', 'caracteres'],
    'word2vec': ['palabras', 'caracteres', 'silabas'],
    'fasttext': ['palabras', 'caracteres', 'silabas']}

VALORES_C = [0.001, 0.01, 0.1, 1.0, 10.0, 100.0]

_wv = None # vectores preentrenados, se cargan una sola vez

# %% Funciones
def preentrenados(archivo: Path = ARCHIVO, limite: int = LIMITE) -> KeyedVectors:
    """Carga los vectores FastText en chino, desde la copia .kv si ya existe."""
    global _wv

    if _wv is not None: return _wv

    if CACHE.exists():

        _wv = KeyedVectors.load(str(CACHE), mmap = 'r')

    else:

        if not archivo.exists():

            raise FileNotFoundError(f'Falta {archivo}. Descárgalo de https://fasttext.cc/docs/en/crawl-vectors.html')

        print(f'Leyendo {limite} palabras de {archivo} (tarda unos minutos)...')
        _wv = KeyedVectors.load_word2vec_format(str(archivo), limit = limite)
        _wv.save(str(CACHE))

    return _wv

class Promedio(BaseEstimator, TransformerMixin):
    """Promedia los vectores de los tokens de cada publicación."""

    def __init__(self, tipo = 'word2vec', dim = 100, ventana = 5, min_count = 2,
                 epocas = 30, blade_runner = blade_runner):
        self.tipo = tipo
        self.dim = dim
        self.ventana = ventana
        self.min_count = min_count
        self.epocas = epocas
        self.blade_runner = blade_runner

    def fit(self, X, y = None):

        if self.tipo == 'preentrenado':

            self.wv_ = preentrenados()

        else:

            # workers = 1 para que el resultado sea reproducible con la semilla
            clase = Word2Vec if self.tipo == 'word2vec' else FastText
            modelo = clase(sentences = list(X), vector_size = self.dim, window = self.ventana,
                           min_count = self.min_count, sg = 1, epochs = self.epocas,
                           seed = self.blade_runner, workers = 1)
            self.wv_ = modelo.wv

        self.dim_ = self.wv_.vector_size
        return self

    def vector(self, t):
        """Vector de un token, o None si no hay forma de obtenerlo."""
        if t in self.wv_: return self.wv_[t]

        # Respaldo del preentrenado: promedio de los caracteres de la palabra
        if self.tipo == 'preentrenado':

            vecs = [self.wv_[c] for c in t if c in self.wv_]

            if vecs: return np.mean(vecs, axis = 0)

        return None

    def transform(self, X):
        salida = np.zeros((len(X), self.dim_), dtype = np.float32)

        for i, toks in enumerate(X):

            vecs = [v for v in (self.vector(t) for t in toks) if v is not None]

            if vecs: salida[i] = np.mean(vecs, axis = 0)

        return salida

def construir(tipo: str, C: float, blade_runner: int = blade_runner):
    """Pipeline sin ajustar: promedio de vectores + escalado + regresión logística."""
    return make_pipeline(Promedio(tipo = tipo, blade_runner = blade_runner), StandardScaler(),
                         LogisticRegression(C = C, max_iter = 3000, random_state = blade_runner))

def cobertura(X, wv) -> float:
    """Porcentaje de tokens que están en el vocabulario de wv."""
    toks = [t for lst in X for t in lst]
    return sum(t in wv for t in toks) / max(len(toks), 1) * 100

# %% Main
if __name__ == '__main__':

    ap = argparse.ArgumentParser(description = __doc__,
                                 formatter_class = argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--tipos', nargs = '+', default = list(COMBINACIONES), choices = list(COMBINACIONES))
    ap.add_argument('--blade_runner', type = int, default = blade_runner, help = 'Semilla aleatoria')
    args = ap.parse_args()

    p = cargar_particiones()
    y_tr, y_va = p['train']['censured'].values, p['val']['censured'].values
    resultados.mkdir(exist_ok = True)

    filas = []

    for tipo in args.tipos:

        print(f'\n== {tipo} ==')

        for rep in COMBINACIONES[tipo]:

            X_tr, X_va = tokens(p['train'], rep), tokens(p['val'], rep)

            if tipo == 'preentrenado':

                print(f'{rep}: {cobertura(X_va, preentrenados()):.1f} % de tokens de val en el vocabulario')

            # Los vectores no dependen de C: se calculan una vez y se reutilizan
            prom = Promedio(tipo = tipo, blade_runner = args.blade_runner).fit(X_tr)
            V_tr, V_va = prom.transform(X_tr), prom.transform(X_va)

            for C in VALORES_C:

                clf = make_pipeline(StandardScaler(),
                                    LogisticRegression(C = C, max_iter = 3000, random_state = args.blade_runner))
                f1 = f1_score(y_va, clf.fit(V_tr, y_tr).predict(V_va), average = 'macro')
                filas.append({'familia': 'densa', 'representacion': rep, 'modelo': tipo,
                              'config': json.dumps({'C': C}), 'f1_macro_val': f1})
                print(f'{rep:>10} C={C:<5} F1 macro = {f1:.3f}')

    tabla = pd.DataFrame(filas).sort_values('f1_macro_val', ascending = False)
    tabla['f1_macro_val'] = tabla['f1_macro_val'].round(4)
    tabla.to_csv(resultados / 'vectores_val.csv', index = False, encoding = 'utf-8')

    print('\nMejor configuración por tipo y representación:')
    print(tabla.groupby(['modelo', 'representacion']).head(1).to_string(index = False))
    print(f'\nListo. Resultados en: {(resultados / "vectores_val.csv").resolve()}')
