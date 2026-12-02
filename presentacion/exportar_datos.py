"""
Genera los JSON de la presentación a partir de resultados/*.csv, del corpus y
de las particiones. Solo usa la biblioteca estándar de Python.

Uso (desde cualquier carpeta):
    python presentacion/exportar_datos.py

Reglas:
- Los valores se copian tal como están en los CSV (sin redondear). Lo único que
  se calcula aquí son conteos y porcentajes sobre el corpus y las predicciones
  de test; cada cálculo se describe junto a su función.
- No se modifica nada fuera de presentacion/data/.
"""
import csv
import json
import re

from pathlib import Path
from collections import Counter, defaultdict

RAIZ = Path(__file__).resolve().parent.parent
RES = RAIZ / 'resultados'
SALIDA = Path(__file__).resolve().parent / 'data'

# Orden y nombres de los modelos de la evaluación final (v4), por F1 macro en test.
# El mismo orden y los mismos colores se usan en todas las diapositivas.
MODELOS = [
    # clave en los CSV,             nombre corto,          familia
    ('dispersa:svm:silabas',        'SVM · sílabas',        'disperso'),
    ('dispersa:lr:silabas',         'LR · sílabas',         'disperso'),
    ('dispersa:nb:silabas',         'NB · sílabas',         'disperso'),
    ('densa:preentrenado:palabras', 'FastText preentrenado · palabras', 'denso'),
    ('lenguaje:lm:caracteres',      'Modelo de lenguaje · caracteres', 'lenguaje'),
    ('densa:word2vec:silabas',      'Word2Vec propio · sílabas', 'denso'),
    ('densa:fasttext:silabas',      'FastText propio · sílabas', 'denso'),
    ('base:lr:longitud',            'Solo longitud',        'base'),
    ('base:mayoritaria:-',          'Clase mayoritaria',    'base'),
]
NOMBRE = {k: n for k, n, _ in MODELOS}

# Tipo de modelo (independiente de la representación) para comparar versiones
TIPO = {'svm': 'SVM', 'lr': 'LR', 'nb': 'NB', 'lm': 'Modelo de lenguaje',
        'preentrenado': 'FastText preentrenado', 'word2vec': 'Word2Vec propio',
        'fasttext': 'FastText propio'}
REP = {'silabas': 'sílabas', 'caracteres': 'caracteres', 'palabras': 'palabras',
       'bigramas_silabas': 'bigramas de sílabas', '-': '-', 'longitud': 'longitud'}

TEMAS = ['censored', 'fifty-cent', 'boxilai', 'kindergarten', 'smog', 'ditch-oil',
         'melamine', 'poisonous-milk-powder']


def leer(ruta: Path) -> list:
    with open(ruta, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def num(x: str):
    """Convierte a número sin redondear; deja el texto si no es número."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return x
    return int(v) if re.fullmatch(r'-?\d+', str(x).strip()) else v


def guardar(nombre: str, datos) -> None:
    ruta = SALIDA / f'{nombre}.json'
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    print(f'  {ruta.relative_to(RAIZ)}')


# --------------------------------------------------------------------------
def modelos() -> dict:
    return {'orden': [k for k, _, _ in MODELOS],
            'modelos': {k: {'nombre': n, 'familia': f} for k, n, f in MODELOS}}


def corpus() -> dict:
    """Conteos por tema y clase, U+200B por clase y el atajo de fifty-cent."""
    filas = leer(RAIZ / 'corpus_zh.csv')
    por_tema = defaultdict(Counter)
    categoria = {}
    for r in filas:
        por_tema[r['tema']][r['censured']] += 1
        categoria[r['tema']] = r['categoria']

    total = len(filas)
    cens = sum(r['censured'] == '1' for r in filas)

    # U+200B: porcentaje de publicaciones de cada clase cuyo texto original lo contiene
    u200b = {}
    for c in '01':
        s = [r for r in filas if r['censured'] == c]
        n = sum('​' in r['texto_original'] for r in s)
        u200b[c] = {'con': n, 'total': len(s), 'pct': 100 * n / len(s)}

    # fifty-cent: no censuradas que contienen 五毛党; censuradas que contienen 五毛 pero no 五毛党
    f = [r for r in filas if r['tema'] == 'fifty-cent']
    nc = [r for r in f if r['censured'] == '0']
    ce = [r for r in f if r['censured'] == '1']
    t = 'texto_zh'
    cinco = {
        'n_tema': len(f),
        'no_censuradas': {
            'total': len(nc),
            'wumaodang': sum('五毛党' in r[t] for r in nc),
            'wumao_sin_dang': sum('五毛' in r[t] and '五毛党' not in r[t] for r in nc)},
        'censuradas': {
            'total': len(ce),
            'wumaodang': sum('五毛党' in r[t] for r in ce),
            'wumao_sin_dang': sum('五毛' in r[t] and '五毛党' not in r[t] for r in ce)},
    }
    for clase in ['no_censuradas', 'censuradas']:
        d = cinco[clase]
        d['otras'] = d['total'] - d['wumaodang'] - d['wumao_sin_dang']
        d['pct_wumaodang'] = 100 * d['wumaodang'] / d['total']
        d['pct_wumao_sin_dang'] = 100 * d['wumao_sin_dang'] / d['total']

    particiones = {p: len(leer(RAIZ / 'particiones' / f'{p}.csv')) for p in ['train', 'val', 'test']}
    duplicados = leer(RES / 'casi_duplicados.csv')

    return {
        'total': total, 'censuradas': cens, 'pct_censuradas': 100 * cens / total,
        'temas': [{'tema': tm, 'categoria': categoria[tm],
                   'censuradas': por_tema[tm]['1'], 'no_censuradas': por_tema[tm]['0']}
                  for tm in TEMAS],
        'u200b': u200b, 'fifty_cent': cinco, 'particiones': particiones,
        'casi_duplicados': {'n': len(duplicados),
                            'por_particion': dict(Counter(r['particion'] for r in duplicados)),
                            'etiqueta_contraria': sum(r['censured'] != r['censured_train'] for r in duplicados)},
    }


def metricas() -> dict:
    """Tabla 1: métricas en test (v4) con IC bootstrap."""
    filas = {r['modelo']: r for r in leer(RES / 'test_metricas.csv')}
    salida = []
    for k, n, fam in MODELOS:
        r = filas[k]
        salida.append({'modelo': k, 'nombre': n, 'familia': fam, 'config': json.loads(r['config']),
                       **{c: num(r[c]) for c in ['f1_macro_val', 'f1_macro_test', 'ic95_bajo', 'ic95_alto',
                                                  'exactitud', 'precision_censurado',
                                                  'exhaustividad_censurado']}})
    return {'filas': salida}


def representacion() -> dict:
    """Tabla 2: mejor F1 macro en val por modelo y unidad de texto (valor del CSV, sin redondear)."""
    mejor = {}
    for archivo in ['clasicos_val.csv', 'vectores_val.csv', 'lenguaje_val.csv']:
        for r in leer(RES / archivo):
            if r['familia'] == 'base':
                continue
            k = (r['modelo'], r['representacion'])
            v = float(r['f1_macro_val'])
            if k not in mejor or v > mejor[k]['f1']:
                mejor[k] = {'f1': v, 'config': json.loads(r['config'])}
    filas = ['lr', 'svm', 'nb', 'preentrenado', 'word2vec', 'fasttext', 'lm']
    cols = ['silabas', 'caracteres', 'palabras', 'bigramas_silabas']
    return {'filas': filas, 'nombres_filas': {f: TIPO[f] for f in filas},
            'columnas': cols, 'nombres_columnas': {c: REP[c] for c in cols},
            'valores': {f: {c: (mejor[(f, c)] if (f, c) in mejor else None) for c in cols} for f in filas}}


def mcnemar() -> dict:
    """Pruebas de McNemar de v2, v3 y v4 (mejor disperso vs mejor denso elegidos en val)."""
    salida = {}
    for v, ruta in [('v2', RES / 'v2'), ('v3', RES / 'v3'), ('v4', RES)]:
        r = leer(ruta / 'test_mcnemar.csv')[0]
        salida[v] = {'modelo_a': r['modelo_a'], 'modelo_b': r['modelo_b'],
                     'solo_a_acierta': num(r['solo_a_acierta']), 'solo_b_acierta': num(r['solo_b_acierta']),
                     'p_valor': num(r['p_valor'])}
    return salida


def estabilidad() -> dict:
    """Tabla 5: F1 macro en test del mejor modelo de cada tipo con las particiones de v2, v3 y v4."""
    semillas = {'v2': 43, 'v3': 2029, 'v4': 2049}
    por_tipo = defaultdict(dict)
    for v, ruta in [('v2', RES / 'v2'), ('v3', RES / 'v3'), ('v4', RES)]:
        for r in leer(ruta / 'test_metricas.csv'):
            fam, tipo, rep = r['modelo'].split(':')
            if fam == 'base':
                continue
            por_tipo[tipo][v] = {'f1': num(r['f1_macro_test']), 'representacion': REP[rep]}
    orden = ['svm', 'lr', 'nb', 'preentrenado', 'lm', 'word2vec', 'fasttext']
    filas = []
    for t in orden:
        vals = [por_tipo[t][v]['f1'] for v in ['v2', 'v3', 'v4']]
        filas.append({'tipo': t, 'nombre': TIPO[t], 'versiones': por_tipo[t],
                      'rango': max(vals) - min(vals)})
    return {'semillas': semillas, 'filas': filas}


def robustez() -> dict:
    cv = [{'modelo': r['modelo'], 'nombre': NOMBRE.get(r['modelo'], r['modelo']),
           'f1_media': num(r['f1_media']), 'f1_desv': num(r['f1_desv']), 'pliegues': num(r['pliegues'])}
          for r in leer(RES / 'robustez_cv.csv')]
    controles = [{'control': r['control'], 'f1_media': num(r['f1_media']), 'f1_desv': num(r['f1_desv'])}
                 for r in leer(RES / 'robustez_controles.csv')]
    return {'cv': cv, 'controles': controles}


def temas() -> dict:
    """Tabla 3: F1 por tema en test (partición aleatoria) y con el tema fuera del entrenamiento."""
    test = {r['grupo']: r for r in leer(RES / 'test_por_tema.csv')}
    fuera = defaultdict(dict)
    for r in leer(RES / 'robustez_temas.csv'):
        fuera[r['tema_fuera']][r['modelo']] = {'f1': num(r['f1_macro']), 'publicaciones': num(r['publicaciones'])}
    modelos_fuera = ['dispersa:lr:silabas', 'densa:preentrenado:palabras', 'lenguaje:lm:caracteres']
    cv_long = next(r for r in leer(RES / 'robustez_cv.csv') if r['modelo'] == 'base:lr:longitud')
    return {
        'modelos': modelos_fuera,
        'referencia_longitud_cv': {'f1_media': num(cv_long['f1_media']), 'f1_desv': num(cv_long['f1_desv'])},
        'filas': [{'tema': t, 'n_test': num(test[t]['n']), 'censurados_test': num(test[t]['censurados']),
                   'test': {m: num(test[t][m]) for m in modelos_fuera + ['base:lr:longitud']},
                   'fuera': {m: fuera[t][m] for m in modelos_fuera}} for t in TEMAS],
    }


def errores() -> dict:
    """Composición VN/FP/FN/VP por tema (LR · sílabas) y errores comunes a los 7 modelos."""
    pred = leer(RES / 'test_predicciones.csv')
    mejor = 'dispersa:lr:silabas'
    siete = [k for k, _, f in MODELOS if f != 'base']
    comp = {t: Counter() for t in TEMAS}
    for r in pred:
        y, p = r['censured'], r[mejor]
        celda = {('0', '0'): 'VN', ('0', '1'): 'FP', ('1', '0'): 'FN', ('1', '1'): 'VP'}[(y, p)]
        comp[r['tema']][celda] += 1
    err = [r for r in pred if r[mejor] != r['censured']]
    comunes = [r for r in err if all(r[m] != r['censured'] for m in siete)]
    return {
        'modelo': mejor, 'n_test': len(pred),
        'errores': len(err),
        'fp': sum(r['censured'] == '0' for r in err), 'fn': sum(r['censured'] == '1' for r in err),
        'comunes_siete': len(comunes),
        'por_tema': [{'tema': t, **{c: comp[t][c] for c in ['VN', 'FP', 'FN', 'VP']},
                      'n': sum(comp[t].values())} for t in TEMAS],
    }


# Ejemplos que se muestran (textos reales del corpus, sin identificadores de usuario).
# Se buscan por su texto exacto para comprobar que existen y leer su etiqueta.
# La traducción al español es propia.
EJEMPLOS_CORPUS = [
    ('越是屏蔽人们就越好奇，有人不是不懂，是习惯了鸵鸟心态。',
     'Cuanto más se bloquea, más curiosidad tiene la gente; no es que algunos no entiendan, es que se acostumbraron a esconder la cabeza como el avestruz.'),
    ('如果薄熙来、徐才厚、郭伯雄是大老虎，那么共产党才是最大的老虎。',
     'Si Bo Xilai, Xu Caihou y Guo Boxiong son grandes tigres, el Partido Comunista es el tigre más grande.'),
    ('我是真的被新浪屏蔽了么，发的所有微博好像都石沉大海了，一点消息都没有',
     '¿De verdad Sina me bloqueó? Todo lo que publico parece hundirse en el mar, sin ninguna respuesta.'),
]

# Errores típicos (test, LR · sílabas): se buscan por el inicio del texto.
EJEMPLOS_ERRORES = [
    ('oficial', '【最高法白皮书：周永康薄熙来搞“非组织政治活动”】',
     'Libro blanco del Tribunal Supremo: Zhou Yongkang y Bo Xilai incurrieron en «actividades políticas no organizadas».'),
    ('corta', '五毛会有哭的么？', '¿Los wumao también lloran?'),
    ('spam', '兄弟姐妹，关注家人健康，远离地沟油',
     'Hermanos, cuiden la salud de su familia, eviten el aceite de alcantarilla… Aceite de camelia Wangongshan, ¡solo aceite puro!'),
]


def ejemplos() -> dict:
    corpus_filas = leer(RAIZ / 'corpus_zh.csv')
    por_texto = {r['texto_zh']: r for r in corpus_filas}
    salida_corpus = []
    for texto, trad in EJEMPLOS_CORPUS:
        r = por_texto[texto]  # KeyError si el texto no existe
        salida_corpus.append({'texto': texto, 'traduccion': trad, 'censurada': r['censured'] == '1',
                              'tema': r['tema'], 'categoria': r['categoria'], 'longitud': num(r['longitud'])})

    # Unidades de texto del primer ejemplo: caracteres, sílabas sin tono y bigramas de sílabas,
    # con las mismas reglas que representaciones.py
    r = por_texto[EJEMPLOS_CORPUS[0][0]]
    car = re.findall(r'[一-鿿]', r['texto_zh'])
    sil = [re.sub(r'\d', '', t) for t in r['pinyin'].split() if re.fullmatch(r'[a-z]+[1-5]?', t)]
    big = [f'{a}_{b}' for a, b in zip(sil, sil[1:])]
    unidades = {'texto': r['texto_zh'], 'pinyin': r['pinyin'], 'caracteres': car, 'silabas': sil,
                'bigramas_silabas': big}

    pred = leer(RES / 'test_predicciones.csv')
    siete = [k for k, _, f in MODELOS if f != 'base']
    salida_err = []
    for tipo, inicio, trad in EJEMPLOS_ERRORES:
        r = next(x for x in pred if x['texto_zh'].startswith(inicio))
        salida_err.append({'tipo': tipo, 'texto': r['texto_zh'], 'traduccion': trad, 'tema': r['tema'],
                           'censurada': r['censured'] == '1',
                           'pred_lr': r['dispersa:lr:silabas'] == '1',
                           'fallan': sum(r[m] != r['censured'] for m in siete),
                           'longitud': num(r['longitud'])})
    return {'corpus': salida_corpus, 'unidades': unidades, 'errores': salida_err}


def rasgos() -> dict:
    consistentes = [{'termino': r['termino'], 'lambda_media': num(r['lambda_media']), 'clase': r['clase'],
                     'categorias': num(r['categorias'])} for r in leer(RES / 'rasgos_consistentes.csv')]
    lam = defaultdict(lambda: {'censurado': [], 'no censurado': []})
    for r in leer(RES / 'rasgos_lambda.csv'):
        if r['representacion'] != 'palabras':
            continue
        lam[r['subdominio']][r['clase']].append({'termino': r['termino'], 'lambda': num(r['lambda'])})
    jac = [{k: num(v) for k, v in r.items()} for r in leer(RES / 'rasgos_jaccard.csv')]
    sistema = [{k: num(v) for k, v in r.items()} for r in leer(RES / 'rasgos_sistema.csv')]
    pos = [{k: num(v) for k, v in r.items()} for r in leer(RES / 'rasgos_pos_pruebas.csv')]
    return {'consistentes': consistentes, 'lambda_palabras': lam, 'jaccard': jac,
            'sistema': sistema, 'pos_pruebas': pos}


def colocaciones() -> dict:
    filas = [r for r in leer(RES / 'rasgos_colocaciones.csv') if r['tipo'] == 'colocativo']
    salida = defaultdict(lambda: {'censurado': [], 'no censurado': []})
    for r in filas:
        salida[r['nodo']][r['clase']].append({'termino': r['termino'], 'mi': num(r['mi'])})
    return salida


def eufemismos() -> dict:
    """Publicaciones de test con un eufemismo de la lista de evaluacion.py."""
    r = next(x for x in leer(RES / 'test_eufemismos.csv') if x['grupo'] == 'con eufemismo')
    return {'n': num(r['n']), 'censurados': num(r['censurados']),
            'f1': {k: num(r[k]) for k in r if ':' in k}}


def main() -> None:
    SALIDA.mkdir(exist_ok=True)
    print('Escribiendo:')
    guardar('modelos', modelos())
    guardar('corpus', corpus())
    guardar('metricas', metricas())
    guardar('representacion', representacion())
    guardar('mcnemar', mcnemar())
    guardar('estabilidad', estabilidad())
    guardar('robustez', robustez())
    guardar('temas', temas())
    guardar('errores', errores())
    guardar('ejemplos', ejemplos())
    guardar('rasgos', rasgos())
    guardar('colocaciones', colocaciones())
    guardar('eufemismos', eufemismos())


if __name__ == '__main__':
    main()
