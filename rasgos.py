"""
P3: términos y categorías gramaticales que distinguen a cada clase, por subdominio.

Es un análisis descriptivo; usa el corpus completo (train + val + test).

1. Razón de Naive Bayes multinomial sobre palabras y bigramas de sílabas:
       lambda(w) = log P(w | censurado) - log P(w | no censurado)
   con suavizado de Laplace (la misma estimación de P(w | c) del clasificador).
   Se calcula para el corpus completo y para cada categoría (subdominio).
2. Términos consistentes: los que apuntan a la misma clase en todas las
   categorías donde aparecen (al menos 3). Evitan que un término parezca
   asociado a una clase solo por el tamaño o el balance de su tema.
3. Solapamiento (Jaccard) de las k palabras con mayor lambda entre categorías,
   comparado con el que se obtiene al permutar la etiqueta dentro de cada
   categoría: ¿se censuran las mismas palabras en todos los temas?
4. Del tema al sistema: porcentaje de publicaciones con términos sistémicos
   por clase y categoría, con la prueba de Cochran-Mantel-Haenszel.
5. Colocaciones: información mutua de bigramas de palabras por clase y
   colocativos de algunos nodos (ventana de ±2 palabras).
6. Categorías gramaticales (jieba.posseg): proporción por clase, prueba
   chi cuadrado y V de Cramér, global y por categoría.

Salida en resultados/: rasgos_lambda.csv, rasgos_consistentes.csv,
rasgos_jaccard.csv, rasgos_sistema.csv, rasgos_colocaciones.csv,
rasgos_pos.csv y rasgos_pos_pruebas.csv.

Uso:
    python rasgos.py
    python rasgos.py --top 30 --permutaciones 100
"""
# %% Bibliotecas
import re
import math
import argparse
import numpy as np
import pandas as pd
import jieba.posseg as pseg

from collections import Counter
from itertools import combinations
from scipy.stats import chi2_contingency
from statsmodels.stats.contingency_tables import StratifiedTable
from representaciones import blade_runner, resultados, cargar_particiones, tokens

# Términos que nombran al sistema político. La lista se fijó después de revisar
# los datos (EDA), así que la prueba del punto 4 es exploratoria.
SISTEMA = ['政治', '体制', '制度', '政府', '共产党', '中共', '国家', '政权', '民主', '宪政',
           '专制', '独裁', '人民', '官员', '领导']

NODOS = ['五毛', '政府']

# %% Funciones
def lambdas(docs, y, min_docs: int = 3) -> pd.Series:
    """lambda(w) = log P(w|censurado) - log P(w|no censurado), con suavizado de Laplace."""
    c1 = Counter(w for d, c in zip(docs, y) if c == 1 for w in d)
    c0 = Counter(w for d, c in zip(docs, y) if c == 0 for w in d)
    n_docs = Counter(w for d in docs for w in set(d))
    V = len(set(c1) | set(c0))
    N1, N0 = sum(c1.values()), sum(c0.values())

    return pd.Series({w: math.log((c1[w] + 1) / (N1 + V)) - math.log((c0[w] + 1) / (N0 + V))
                      for w, n in n_docs.items() if n >= min_docs})

def jaccard_medio(lam_cat: pd.DataFrame, k: int) -> float:
    """Jaccard medio entre categorías de las k palabras con mayor lambda."""
    tops = {c: set(lam_cat[c].dropna().sort_index().sort_values(kind = 'stable').tail(k).index) for c in lam_cat}

    return np.mean([len(tops[a] & tops[b]) / len(tops[a] | tops[b]) for a, b in combinations(tops, 2)])

def informacion_mutua(docs, min_n: int = 10) -> pd.Series:
    """MI(x, y) = log2 P(x, y) / (P(x) P(y)) de los bigramas con al menos min_n apariciones."""
    uni = Counter(w for d in docs for w in d)
    bi = Counter(b for d in docs for b in zip(d, d[1:]))
    N1, N2 = sum(uni.values()), sum(bi.values())

    return pd.Series({f'{a}·{b}': math.log2((n / N2) / ((uni[a] / N1) * (uni[b] / N1)))
                      for (a, b), n in bi.items() if n >= min_n})

def colocativos(nodo: str, docs, ventana: int = 2, min_n: int = 3) -> pd.Series:
    """MI de cada palabra que aparece a ±ventana posiciones del nodo."""
    uni = Counter(w for d in docs for w in d)
    N = sum(uni.values())
    co = Counter()

    for d in docs:

        for i, w in enumerate(d):

            if w == nodo: co.update(x for x in d[max(0, i - ventana):i] + d[i + 1:i + 1 + ventana] if x != nodo)

    return pd.Series({x: math.log2(n * N / (uni[nodo] * uni[x] * 2 * ventana)) for x, n in co.items() if n >= min_n})

def etiquetas_pos(texto: str) -> list:
    """Etiquetas POS de las palabras formadas solo por caracteres chinos."""
    return [p for w, p in pseg.lcut(texto) if re.fullmatch(r'[一-鿿]+', w)]

def prueba_pos(pos: pd.Series, y: np.ndarray, top: int = 12) -> dict:
    """Chi cuadrado y V de Cramér de la tabla clase × etiqueta POS (las más frecuentes)."""
    conteo = {e: Counter(p for lst in pos[y == e] for p in lst) for e in [1, 0]}
    frecuentes = [p for p, _ in (conteo[1] + conteo[0]).most_common(top)]
    tabla = np.array([[conteo[e][p] for p in frecuentes] for e in [1, 0]])
    chi2, pval, gl, _ = chi2_contingency(tabla)
    v = np.sqrt(chi2 / (tabla.sum() * (min(tabla.shape) - 1)))

    return {'chi2': round(chi2, 2), 'gl': gl, 'p_valor': pval, 'v_cramer': round(v, 4),
            'palabras': int(tabla.sum())}

# %% Main
if __name__ == '__main__':

    ap = argparse.ArgumentParser(description = __doc__,
                                 formatter_class = argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--top', type = int, default = 20, help = 'Términos por clase a reportar')
    ap.add_argument('--min-docs', type = int, default = 5, help = 'Publicaciones mínimas por término (corpus completo)')
    ap.add_argument('--permutaciones', type = int, default = 50, help = 'Permutaciones para el Jaccard de azar')
    ap.add_argument('--blade_runner', type = int, default = blade_runner, help = 'Semilla aleatoria')
    args = ap.parse_args()

    df = pd.concat(cargar_particiones().values(), ignore_index = True)
    y = df['censured'].values
    categorias = sorted(df['categoria'].unique())
    print(f'Corpus: {len(df)} publicaciones')

    # 1. Lambda por representación y subdominio
    filas, lam_cat = [], {}

    for rep in ['palabras', 'bigramas_silabas']:

        docs = tokens(df, rep)
        grupos = {'todas': (docs, y, args.min_docs)}
        grupos.update({c: (docs[(df['categoria'] == c).values], y[(df['categoria'] == c).values], 3)
                       for c in categorias})

        for g, (d, yy, minimo) in grupos.items():

            # Desempate alfabético: sin él, el orden de los empatados cambia entre ejecuciones
            lam = lambdas(d, yy, minimo).sort_index().sort_values(kind = 'stable')

            if rep == 'palabras' and g != 'todas': lam_cat[g] = lam

            filas.append(pd.concat([lam.tail(args.top)[::-1].rename('lambda').to_frame().assign(clase = 'censurado'),
                                    lam.head(args.top).rename('lambda').to_frame().assign(clase = 'no censurado')])
                         .rename_axis('termino').reset_index().assign(representacion = rep, subdominio = g))

    tabla_lam = pd.concat(filas, ignore_index = True)
    tabla_lam['lambda'] = tabla_lam['lambda'].round(3)

    print('\n== Palabras más asociadas a censurado (todas) ==')
    sel = tabla_lam[(tabla_lam.representacion == 'palabras') & (tabla_lam.subdominio == 'todas')
                    & (tabla_lam.clase == 'censurado')]
    print(' '.join(f'{t}({v:.2f})' for t, v in zip(sel['termino'], sel['lambda'])))

    # 2. Términos consistentes entre categorías
    lam_cat = pd.DataFrame(lam_cat)
    varias = lam_cat[lam_cat.notna().sum(axis = 1) >= 3]
    signo, presentes = np.sign(varias).sum(axis = 1), varias.notna().sum(axis = 1)
    consistentes = pd.concat([varias[signo == presentes].mean(axis = 1).rename('lambda_media').to_frame().assign(clase = 'censurado'),
                              varias[-signo == presentes].mean(axis = 1).rename('lambda_media').to_frame().assign(clase = 'no censurado')])
    consistentes['categorias'] = presentes.reindex(consistentes.index).values
    consistentes = consistentes.rename_axis('termino').reset_index()
    consistentes['orden'] = consistentes['lambda_media'].abs()
    consistentes = consistentes.sort_values(['clase', 'orden', 'termino'], ascending = [True, False, True]).drop(columns = 'orden')
    consistentes['lambda_media'] = consistentes['lambda_media'].round(3)

    print('\n== Términos consistentes ==')

    for c in ['censurado', 'no censurado']:

        print(f'{c}:', ' '.join(consistentes.loc[consistentes.clase == c, 'termino'].head(args.top)))

    # 3. Jaccard observado contra azar
    rng = np.random.default_rng(args.blade_runner)
    ks = [20, 50, 100]
    azar = {k: [] for k in ks}
    docs_p = tokens(df, 'palabras')

    for _ in range(args.permutaciones):

        y_perm = y.copy()

        for c in categorias:

            m = (df['categoria'] == c).values
            y_perm[m] = rng.permutation(y_perm[m])

        lc = pd.DataFrame({c: lambdas(docs_p[(df['categoria'] == c).values], y_perm[(df['categoria'] == c).values])
                           for c in categorias})

        for k in ks: azar[k].append(jaccard_medio(lc, k))

    jac = pd.DataFrame({'k': ks, 'jaccard_observado': [jaccard_medio(lam_cat, k) for k in ks],
                        'azar_media': [np.mean(azar[k]) for k in ks],
                        'azar_p95': [np.percentile(azar[k], 95) for k in ks]}).round(3)

    print('\n== Jaccard entre categorías contra azar ==')
    print(jac.to_string(index = False))

    # 4. Del tema al sistema
    df['sistemico'] = df['texto_zh'].apply(lambda s: any(w in s for w in SISTEMA))
    sistema = (df.pivot_table(index = 'categoria', columns = 'censured', values = 'sistemico', aggfunc = 'mean') * 100)
    sistema = sistema.rename(columns = {1: '% censurado', 0: '% no censurado'}).round(1).reset_index()
    tablas = [pd.crosstab(g['sistemico'], g['censured']).reindex(index = [True, False], columns = [1, 0], fill_value = 0).values + 0.5
              for _, g in df.groupby('categoria')]
    cmh = StratifiedTable(tablas)
    sistema = pd.concat([sistema, pd.DataFrame([{'categoria': 'CMH', '% censurado': np.nan, '% no censurado': np.nan,
                                                 'or_comun': round(cmh.oddsratio_pooled, 3),
                                                 'p_valor': cmh.test_null_odds().pvalue,
                                                 'p_homogeneidad': cmh.test_equal_odds().pvalue}])], ignore_index = True)

    print('\n== Términos sistémicos por categoría ==')
    print(sistema.to_string(index = False))

    # 5. Colocaciones
    coloc = []

    for c, nombre in [(1, 'censurado'), (0, 'no censurado')]:

        d = docs_p[y == c].tolist()
        mi = informacion_mutua(d).sort_index().sort_values(ascending = False, kind = 'stable').head(args.top)
        coloc += [{'tipo': 'bigrama', 'nodo': '', 'clase': nombre, 'termino': t, 'mi': v} for t, v in mi.items()]

        for nodo in NODOS:

            cn = colocativos(nodo, d).sort_index().sort_values(ascending = False, kind = 'stable').head(10)
            coloc += [{'tipo': 'colocativo', 'nodo': nodo, 'clase': nombre, 'termino': t, 'mi': v} for t, v in cn.items()]

    coloc = pd.DataFrame(coloc)
    coloc['mi'] = coloc['mi'].round(2)

    print('\n== Colocativos ==')

    for nodo in NODOS:

        for nombre in ['censurado', 'no censurado']:

            sel = coloc[(coloc.nodo == nodo) & (coloc.clase == nombre)]
            print(f'{nodo} ({nombre}):', ' '.join(sel['termino']))

    # 6. Categorías gramaticales
    print('\nEtiquetando POS con jieba...')
    df['pos'] = df['texto_zh'].apply(etiquetas_pos)

    grupos = {'todas': np.ones(len(df), dtype = bool)}
    grupos.update({c: (df['categoria'] == c).values for c in categorias})
    proporciones, pruebas = [], []

    for g, m in grupos.items():

        for e, nombre in [(1, 'censurado'), (0, 'no censurado')]:

            c = Counter(p for lst in df.loc[m & (y == e), 'pos'] for p in lst)
            total = sum(c.values())
            proporciones += [{'subdominio': g, 'clase': nombre, 'pos': p, 'porcentaje': n / total * 100}
                             for p, n in c.items()]

        pruebas.append({'subdominio': g, **prueba_pos(df.loc[m, 'pos'], y[m])})

    pos = pd.DataFrame(proporciones).pivot_table(index = ['subdominio', 'pos'], columns = 'clase',
                                                 values = 'porcentaje', fill_value = 0)
    pos['dif (pp)'] = pos['censurado'] - pos['no censurado']
    pos = pos.round(2).reset_index()
    pruebas = pd.DataFrame(pruebas)

    print('\n== Chi cuadrado clase × POS ==')
    print(pruebas.to_string(index = False))

    resultados.mkdir(exist_ok = True)
    tabla_lam.to_csv(resultados / 'rasgos_lambda.csv', index = False, encoding = 'utf-8')
    consistentes.to_csv(resultados / 'rasgos_consistentes.csv', index = False, encoding = 'utf-8')
    jac.to_csv(resultados / 'rasgos_jaccard.csv', index = False, encoding = 'utf-8')
    sistema.to_csv(resultados / 'rasgos_sistema.csv', index = False, encoding = 'utf-8')
    coloc.to_csv(resultados / 'rasgos_colocaciones.csv', index = False, encoding = 'utf-8')
    pos.to_csv(resultados / 'rasgos_pos.csv', index = False, encoding = 'utf-8')
    pruebas.to_csv(resultados / 'rasgos_pos_pruebas.csv', index = False, encoding = 'utf-8')
    print(f'\nListo. Archivos en: {resultados.resolve()}')
