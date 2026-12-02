"""
Compara los JSON generados desde resultados/ y el corpus (presentacion/data/)
con los valores de referencia del reporte (presentacion/data/esperado_reporte.json).

Cada valor generado se redondea (mitad hacia arriba) al número de decimales con
que aparece en el reporte y se compara. Las diferencias se imprimen en una tabla;
no se corrige nada.

Uso:
    python presentacion/exportar_datos.py
    python presentacion/verificar_datos.py
Sale con código 1 si hay alguna diferencia.
"""
import json
import sys

from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

DATA = Path(__file__).resolve().parent / 'data'


def cargar(nombre):
    with open(DATA / f'{nombre}.json', encoding='utf-8') as f:
        return json.load(f)


def redondear(x, dec):
    return float(Decimal(str(x)).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP))


filas = []   # (dato, generado, esperado, ok)


def comparar(dato, generado, esperado, dec=3):
    if generado is None:
        filas.append((dato, 'sin dato', esperado, False))
        return
    if isinstance(esperado, str) or isinstance(generado, str):
        filas.append((dato, generado, esperado, generado == esperado))
        return
    g = redondear(generado, dec)
    filas.append((dato, f'{generado} -> {g}', esperado, g == float(esperado)))


def main():
    esp = cargar('esperado_reporte')
    corpus = cargar('corpus')
    met = {r['modelo']: r for r in cargar('metricas')['filas']}
    rep = cargar('representacion')['valores']
    mcn = cargar('mcnemar')
    est = {r['tipo']: r for r in cargar('estabilidad')['filas']}
    rob = cargar('robustez')
    tem = cargar('temas')
    err = cargar('errores')
    ras = cargar('rasgos')
    col = cargar('colocaciones')
    roc = cargar('roc') if (DATA / 'roc.json').exists() else {'modelos': {}, 'pendientes': {}}

    # Corpus
    e = esp['corpus']
    comparar('corpus: publicaciones', corpus['total'], e['total'], 0)
    comparar('corpus: % censuradas', corpus['pct_censuradas'], e['pct_censuradas'], 1)
    for p, v in e['particiones'].items():
        comparar(f'partición {p}', corpus['particiones'][p], v, 0)
    comparar('casi duplicados excluidos', corpus['casi_duplicados']['n'], e['casi_duplicados'], 0)
    comparar('U+200B % no censuradas', corpus['u200b']['0']['pct'], e['u200b_pct_no_censuradas'], 1)
    comparar('U+200B % censuradas', corpus['u200b']['1']['pct'], e['u200b_pct_censuradas'], 1)
    fc = corpus['fifty_cent']
    comparar('fifty-cent: % no cens. con 五毛党', fc['no_censuradas']['pct_wumaodang'],
             e['fifty_pct_no_censuradas_wumaodang'], 1)
    comparar('fifty-cent: % cens. con 五毛 sin 党', fc['censuradas']['pct_wumao_sin_dang'],
             e['fifty_pct_censuradas_wumao_sin_dang'], 1)

    # Tabla 1
    for m, v in esp['metricas_test'].items():
        comparar(f'F1 test {m}', met[m]['f1_macro_test'], v['f1'])
        comparar(f'IC bajo {m}', met[m]['ic95_bajo'], v['ic'][0])
        comparar(f'IC alto {m}', met[m]['ic95_alto'], v['ic'][1])

    # Tabla 2
    for m, cols in esp['representacion_val'].items():
        for c, v in cols.items():
            celda = rep[m][c]
            comparar(f'F1 val {m} · {c}', celda['f1'] if celda else None, v)

    # AUC (curvas recalculadas)
    for m, v in esp['auc'].items():
        if m in roc['modelos']:
            comparar(f'AUC {m}', roc['modelos'][m]['auc'], v)
        else:
            filas.append((f'AUC {m}', 'PENDIENTE: ' + roc['pendientes'].get(m, 'sin calcular'), v, None))

    # McNemar
    comparar('McNemar v4: solo LR acierta', mcn['v4']['solo_a_acierta'], esp['mcnemar']['v4']['solo_a_acierta'], 0)
    comparar('McNemar v4: solo preentrenado acierta', mcn['v4']['solo_b_acierta'],
             esp['mcnemar']['v4']['solo_b_acierta'], 0)
    for v in ['v2', 'v3', 'v4']:
        comparar(f'McNemar {v}: p', mcn[v]['p_valor'], esp['mcnemar'][v]['p_valor'])

    # Tabla 5
    for t, vs in esp['estabilidad'].items():
        for v, x in vs.items():
            comparar(f'Estabilidad {t} {v}', est[t]['versiones'][v]['f1'], x)

    # Robustez
    cv = {r['modelo']: r for r in rob['cv']}
    for m, v in esp['robustez']['cv'].items():
        comparar(f'CV media {m}', cv[m]['f1_media'], v['f1_media'])
        comparar(f'CV desv. {m}', cv[m]['f1_desv'], v['f1_desv'])
    ctl = {r['control']: r for r in rob['controles']}
    for c, v in esp['robustez']['controles'].items():
        comparar(f'Control: {c}', ctl[c]['f1_media'] if c in ctl else None, v)

    # Dejar un tema fuera: el reporte da el rango 0.44–0.62 para los cuatro temas que
    # menciona (Bo Xilai, guarderías, fifty-cent y smog) y 0.64–0.75 para los otros cuatro
    cuatro = ['boxilai', 'kindergarten', 'fifty-cent', 'smog']
    vals4 = [f['fuera'][m]['f1'] for f in tem['filas'] if f['tema'] in cuatro for m in tem['modelos']]
    otros = [f['fuera'][m]['f1'] for f in tem['filas'] if f['tema'] not in cuatro for m in tem['modelos']]
    comparar('Tema fuera: mínimo (4 temas citados)', min(vals4), esp['tema_fuera_rango'][0], 2)
    comparar('Tema fuera: máximo (4 temas citados)', max(vals4), esp['tema_fuera_rango'][1], 2)
    comparar('Tema fuera: mínimo (otros 4 temas)', min(otros), esp['tema_fuera_rango_otros'][0], 2)
    comparar('Tema fuera: máximo (otros 4 temas)', max(otros), esp['tema_fuera_rango_otros'][1], 2)

    # Errores
    for k, v in esp['errores'].items():
        comparar(f'Errores LR: {k}', err[k], v, 0)

    # Rasgos
    cons = {r['termino']: r['clase'] for r in ras['consistentes']}
    for clase, clave in [('censurado', 'consistentes_censurado'), ('no censurado', 'consistentes_no_censurado')]:
        for t in esp['rasgos'][clave]:
            comparar(f'Consistente ({clase}): {t}', cons.get(t, 'ausente'), clase)
    jac = {str(r['k']): r for r in ras['jaccard']}
    for k, (obs, p95) in esp['rasgos']['jaccard'].items():
        comparar(f'Jaccard k={k} observado', jac[k]['jaccard_observado'], obs)
        comparar(f'Jaccard k={k} azar p95', jac[k]['azar_p95'], p95)
    cmh = next(r for r in ras['sistema'] if r['categoria'] == 'CMH')
    comparar('OR CMH', cmh['or_comun'], esp['rasgos']['or_cmh'], 2)
    pos = {r['subdominio']: r for r in ras['pos_pruebas']}
    comparar('V de Cramér global', pos['todas']['v_cramer'], esp['rasgos']['v_cramer_global'], 2)
    comparar('V de Cramér Bo Xilai', pos['Bo Xilai']['v_cramer'], esp['rasgos']['v_cramer_boxilai'], 2)

    # Colocaciones
    for clase, terminos in esp['colocaciones_wumao'].items():
        presentes = {r['termino'] for r in col['五毛'][clase]}
        for t in terminos:
            comparar(f'Colocativo de 五毛 ({clase}): {t}', 'presente' if t in presentes else 'ausente', 'presente')

    # Tabla
    dif = [f for f in filas if f[3] is False]
    pend = [f for f in filas if f[3] is None]
    ancho = max(len(f[0]) for f in filas)
    print(f'{"dato":<{ancho}}  {"generado":<28} {"reporte":<10} estado')
    for dato, gen, es, ok in filas:
        estado = 'OK' if ok else ('PENDIENTE' if ok is None else 'DIFERENTE')
        print(f'{dato:<{ancho}}  {str(gen):<28} {str(es):<10} {estado}')
    print(f'\n{len(filas)} comparaciones: {len(filas) - len(dif) - len(pend)} OK, '
          f'{len(dif)} diferentes, {len(pend)} pendientes.')
    if dif:
        print('\nDIFERENCIAS:')
        for dato, gen, es, _ in dif:
            print(f'  {dato}: generado {gen}, reporte {es}')
    sys.exit(1 if dif else 0)


if __name__ == '__main__':
    main()
