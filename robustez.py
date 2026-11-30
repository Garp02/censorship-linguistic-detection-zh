"""
Controles de robustez sobre train + val (test no se usa).

Usa las configuraciones elegidas en val (las mismas que evaluacion.py lleva a test).

1. Validación cruzada estratificada repetida (5 pliegues × 3 repeticiones) del
   mejor modelo de cada familia: media y desviación del F1 macro.
2. Sesgos de captura:
   - Regresión logística con solo la bandera «tiene U+200B».
   - n-gramas de caracteres (1 a 3) sobre texto_original (con U+200B) y sobre
     texto_zh (sin U+200B).
   - El mejor modelo disperso con y sin los términos de plataforma (新浪, 微博…).
3. Regla de palabras políticas: «censurado» si la publicación contiene alguna
   palabra de una lista fijada de antemano. Aproximación basada en reglas.
4. Generalización entre temas: el mejor modelo de cada familia se entrena con 7
   temas y se evalúa en el octavo.

Salida en resultados/: robustez_cv.csv, robustez_controles.csv y robustez_temas.csv.

Uso:
    python robustez.py
    python robustez.py --repeticiones 5
"""
# %% Bibliotecas
import argparse
import numpy as np
import pandas as pd

from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.feature_extraction.text import TfidfVectorizer
from evaluacion import elegir, ajustar_y_predecir
from representaciones import blade_runner, resultados, cargar_particiones

PLATAFORMA = r'新浪微博|新浪|微博|转发|分享|网页链接'

POLITICAS = ['共产党', '中共', '共党', '政府', '政治', '政权', '民主', '自由', '人权', '宪政', '独裁', '专制',
             '颠覆', '习近平', '胡锦涛', '温家宝', '江泽民', '毛泽东', '文革', '六四', '天安门', '法轮功',
             '维权', '上访', '游行', '抗议', '示威', '集会', '翻墙', '审查', '言论自由', '体制', '党']

# %% Funciones
def f1m(y, pred) -> float:
    """F1 macro."""
    return f1_score(y, pred, average = 'macro')

def validacion_cruzada(fila, df: pd.DataFrame, cv, blade_runner: int) -> list:
    """F1 macro de la configuración de la fila en cada pliegue."""
    y = df['censured'].values

    return [f1m(y[i_te], ajustar_y_predecir(fila, df.iloc[i_tr], df.iloc[i_te], blade_runner))
            for i_tr, i_te in cv.split(df, y)]

def caracteres_crudos(blade_runner: int):
    """n-gramas de caracteres (1 a 3) sobre la cadena completa, sin tokenizar."""
    return make_pipeline(TfidfVectorizer(analyzer = 'char', ngram_range = (1, 3), min_df = 2, sublinear_tf = True),
                         LogisticRegression(C = 10, max_iter = 3000, random_state = blade_runner))

# %% Main
if __name__ == '__main__':

    ap = argparse.ArgumentParser(description = __doc__,
                                 formatter_class = argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repeticiones', type = int, default = 3, help = 'Repeticiones de la validación cruzada')
    ap.add_argument('--blade_runner', type = int, default = blade_runner, help = 'Semilla aleatoria')
    args = ap.parse_args()

    tablas = [pd.read_csv(resultados / n) for n in ['clasicos_val.csv', 'vectores_val.csv', 'lenguaje_val.csv']]
    elegidos = elegir(pd.concat(tablas, ignore_index = True))
    # Un representante por familia: el mejor en val
    mejores = elegidos.sort_values('f1_macro_val', ascending = False).groupby('familia').head(1)
    mejores = mejores[mejores['familia'] != 'base']
    disperso = mejores[mejores['familia'] == 'dispersa'].iloc[0]

    p = cargar_particiones()
    tv = pd.concat([p['train'], p['val']], ignore_index = True)
    y = tv['censured'].values
    cv = RepeatedStratifiedKFold(n_splits = 5, n_repeats = args.repeticiones, random_state = args.blade_runner)
    resultados.mkdir(exist_ok = True)
    print(f'train + val: {len(tv)} publicaciones')

    # 1. Validación cruzada repetida
    filas = []

    for _, fila in pd.concat([mejores, elegidos[elegidos['familia'] == 'base']]).iterrows():

        nombre = f"{fila['familia']}:{fila['modelo']}:{fila['representacion']}"
        s = validacion_cruzada(fila, tv, cv, args.blade_runner)
        filas.append({'modelo': nombre, 'config': fila['config'], 'f1_media': np.mean(s), 'f1_desv': np.std(s), 'pliegues': len(s)})
        print(f'{nombre:<40} F1 macro = {np.mean(s):.3f} ± {np.std(s):.3f}')

    tabla_cv = pd.DataFrame(filas).round(3)

    # 2 y 3. Controles (5 pliegues, una repetición)
    cv1 = RepeatedStratifiedKFold(n_splits = 5, n_repeats = 1, random_state = args.blade_runner)
    bandera = tv['texto_original'].str.contains('​', regex = False).astype(int).values.reshape(-1, 1)
    sin_plataforma = tv.assign(texto_zh = tv['texto_zh'].str.replace(PLATAFORMA, '', regex = True))
    regla = tv['texto_zh'].apply(lambda s: int(any(w in s for w in POLITICAS))).values

    controles = {'solo bandera U+200B': [], 'caracteres sobre texto_original (con U+200B)': [],
                 'caracteres sobre texto_zh (sin U+200B)': [], 'mejor disperso': [],
                 'mejor disperso sin términos de plataforma': [], 'regla de palabras políticas': []}

    for i_tr, i_te in cv1.split(tv, y):

        controles['solo bandera U+200B'].append(f1m(y[i_te], LogisticRegression().fit(bandera[i_tr], y[i_tr]).predict(bandera[i_te])))

        for col, nombre in [('texto_original', 'caracteres sobre texto_original (con U+200B)'),
                            ('texto_zh', 'caracteres sobre texto_zh (sin U+200B)')]:

            X = tv[col].values
            controles[nombre].append(f1m(y[i_te], caracteres_crudos(args.blade_runner).fit(X[i_tr], y[i_tr]).predict(X[i_te])))

        controles['mejor disperso'].append(f1m(y[i_te], ajustar_y_predecir(disperso, tv.iloc[i_tr], tv.iloc[i_te], args.blade_runner)))
        controles['mejor disperso sin términos de plataforma'].append(
            f1m(y[i_te], ajustar_y_predecir(disperso, sin_plataforma.iloc[i_tr], sin_plataforma.iloc[i_te], args.blade_runner)))
        controles['regla de palabras políticas'].append(f1m(y[i_te], regla[i_te]))

    tabla_ctrl = pd.DataFrame([{'control': k, 'f1_media': np.mean(v), 'f1_desv': np.std(v)} for k, v in controles.items()]).round(3)
    print('\n== Controles ==')
    print(tabla_ctrl.to_string(index = False))
    print(f'La regla marca como censurado el {regla.mean() * 100:.1f} % de train + val.')

    # 4. Dejar un tema fuera
    filas = []

    for _, fila in mejores.iterrows():

        nombre = f"{fila['familia']}:{fila['modelo']}:{fila['representacion']}"

        for t in sorted(tv['tema'].unique()):

            m = (tv['tema'] == t).values
            pred = ajustar_y_predecir(fila, tv[~m], tv[m], args.blade_runner)
            filas.append({'modelo': nombre, 'tema_fuera': t, 'publicaciones': m.sum(), 'f1_macro': f1m(y[m], pred)})

    tabla_temas = pd.DataFrame(filas).round(3)
    print('\n== Dejar un tema fuera ==')
    print(tabla_temas.pivot_table(index = 'tema_fuera', columns = 'modelo', values = 'f1_macro').to_string())

    tabla_cv.to_csv(resultados / 'robustez_cv.csv', index = False, encoding = 'utf-8')
    tabla_ctrl.to_csv(resultados / 'robustez_controles.csv', index = False, encoding = 'utf-8')
    tabla_temas.to_csv(resultados / 'robustez_temas.csv', index = False, encoding = 'utf-8')
    print(f'\nListo. Archivos en: {resultados.resolve()}')
