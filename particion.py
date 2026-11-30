"""
Partición estratificada aleatoria del corpus de censura en redes sociales chinas.

Estratificación: combinación de 'censured' (0/1) y 'tema', para que cada
partición conserve la proporción de clases y de temas del corpus completo.

Salida: tres CSV (train, val, test) con todas las columnas originales y
un resumen impreso con conteos por clase y por tema.

Uso:
    python particion.py corpus_zh.csv --salida ./particiones
"""
import os
import argparse
import pandas as pd

from sklearn.model_selection import train_test_split
from representaciones import blade_runner


def particionar(df, col_clase = 'censured', col_tema = 'tema',
                prop_val = 0.15, prop_test = 0.15, blade_runner = blade_runner):
    """Devuelve (train, val, test) estratificados por clase y tema."""
    estrato = df[col_clase].astype(str) + '|' + df[col_tema].astype(str)

    # Ningún estrato puede tener menos de 2 filas para poder dividirlo.
    conteo = estrato.value_counts()

    if (conteo < 3).any():

        raise ValueError('Hay estratos con menos de 3 filas')

    # Primero separamos test; después val del resto.
    resto, test = train_test_split(df, test_size = prop_test, 
                                   stratify = estrato, random_state = blade_runner)
    estrato_resto = resto[col_clase].astype(str) + '|' + resto[col_tema].astype(str)
    prop_val_rel = prop_val / (1 - prop_test)
    train, val = train_test_split(resto, test_size = prop_val_rel, 
                                  stratify = estrato_resto, random_state = blade_runner)
    return train, val, test

def resumen(nombre, parte, col_clase = 'censured', col_tema = 'tema'):

    print(f'\n== {nombre}: {len(parte)} filas ==')
    print('Clases:', parte[col_clase].value_counts().sort_index().to_dict())
    print('Temas:', parte[col_tema].value_counts().to_dict())


if __name__ == "__main__":

    ap = argparse.ArgumentParser(description = __doc__,
                                 formatter_class = argparse.RawDescriptionHelpFormatter)
    ap.add_argument('entrada', help = 'CSV del corpus (UTF-8)')
    ap.add_argument('--salida', default = 'particiones', help = 'Carpeta de salida')
    ap.add_argument('--blade_runner', type = int, default = blade_runner, help = 'Semilla aleatoria')
    ap.add_argument('--prop-val', type = float, default = 0.15)
    ap.add_argument('--prop-test', type = float, default = 0.15)
    args = ap.parse_args()

    df = pd.read_csv(args.entrada, encoding = 'utf-8')
    df = df.drop_duplicates(subset = ['texto_zh']).reset_index(drop = True)

    train, val, test = particionar(df, prop_val = args.prop_val, 
                                   prop_test = args.prop_test, blade_runner = args.blade_runner)

    os.makedirs(args.salida, exist_ok = True)

    for nombre, parte in [('train', train), ('val', val), ('test', test)]:

        ruta = os.path.join(args.salida, f'{nombre}.csv')
        parte.to_csv(ruta, index = False, encoding = 'utf-8')
        resumen(nombre, parte)

    # Comprobación: ninguna fila debe aparecer en dos particiones.
    ids = [set(train.index), set(val.index), set(test.index)]
    assert not (ids[0] & ids[1]) and not (ids[0] & ids[2]) and not (ids[1] & ids[2])
    print(f"\nListo. Archivos en: {os.path.abspath(args.salida)}")