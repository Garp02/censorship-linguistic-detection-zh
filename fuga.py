"""
Busca casi duplicados entre particiones (fuga de información).

particion.py elimina solo los duplicados exactos de texto_zh. Un retuit con un
emoji de más o una firma distinta sobrevive y puede quedar en train y en test.
Este script compara cada publicación de val y test con todas las de train
mediante similitud coseno sobre TF-IDF de n-gramas de caracteres (2 a 3).

Salida: resultados/casi_duplicados.csv con cada par por encima del umbral.
Con --excluir, quita esas publicaciones de val.csv y test.csv (train no cambia).

Uso:
    python fuga.py --umbral 0.9
    python fuga.py --umbral 0.9 --excluir
"""
# %% Bibliotecas
import argparse
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from representaciones import carpeta, resultados, cargar_particiones

# %% Funciones
def casi_duplicados(train: pd.DataFrame, otra: pd.DataFrame, umbral: float) -> pd.DataFrame:
    """Pares (otra, train) con similitud coseno mayor o igual al umbral."""
    vec = TfidfVectorizer(analyzer = 'char', ngram_range = (2, 3)).fit(train['texto_zh'])
    S = vec.transform(otra['texto_zh']) @ vec.transform(train['texto_zh']).T
    S = S.toarray()

    j = S.argmax(axis = 1) # vecino más parecido en train
    sim = S[np.arange(len(otra)), j]
    m = sim >= umbral

    return pd.DataFrame({
        'fila': np.where(m)[0],
        'similitud': sim[m].round(3),
        'texto': otra['texto_zh'].values[m],
        'censured': otra['censured'].values[m],
        'texto_train': train['texto_zh'].values[j[m]],
        'censured_train': train['censured'].values[j[m]]})

# %% Main
if __name__ == '__main__':

    ap = argparse.ArgumentParser(description = __doc__,
                                 formatter_class = argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--umbral', type = float, default = 0.9, help = 'Similitud mínima')
    ap.add_argument('--excluir', action = 'store_true', help = 'Quita los casi duplicados de val y test')
    args = ap.parse_args()

    p = cargar_particiones()
    resultados.mkdir(exist_ok = True)

    pares = []

    for nombre in ['val', 'test']:

        d = casi_duplicados(p['train'], p[nombre], args.umbral).assign(particion = nombre)
        pares.append(d)
        distinta = (d['censured'] != d['censured_train']).sum()
        print(f'{nombre}: {len(d)} de {len(p[nombre])} con similitud >= {args.umbral}'
              f' ({distinta} con etiqueta distinta a su par en train)')

    pares = pd.concat(pares, ignore_index = True)
    pares.to_csv(resultados / 'casi_duplicados.csv', index = False, encoding = 'utf-8')
    print(f'Pares guardados en: {(resultados / "casi_duplicados.csv").resolve()}')

    if args.excluir:

        for nombre in ['val', 'test']:

            filas = pares.loc[pares['particion'] == nombre, 'fila']
            limpio = p[nombre].drop(index = filas).reset_index(drop = True)
            limpio.to_csv(carpeta / f'{nombre}.csv', index = False, encoding = 'utf-8')
            print(f'{nombre}: {len(p[nombre])} -> {len(limpio)} filas')
