"""
Funciones comunes del proyecto: carga de particiones y representaciones del texto.

Representaciones (cada una devuelve una lista de tokens por publicación):
- palabras: segmentación con jieba (con diccionario de usuario), palabras
  formadas solo por caracteres chinos, de cualquier longitud. Un filtro de 2 o
  más caracteres perdía el 38.6 % de los tokens (党, 霾, 被…).
- caracteres: cada carácter chino es un token.
- silabas: sílabas del pinyin sin tono.
- bigramas_silabas: pares consecutivos de sílabas sin tono.

Este archivo no se ejecuta solo; lo importan los demás scripts.
"""
# %% Bibliotecas
import re
import jieba
import numpy as np
import pandas as pd

from pathlib import Path

jieba.setLogLevel(60)

carpeta = Path('particiones')
resultados = Path('resultados')
blade_runner = 2029 # semilla aleatoria de todo el proyecto

HAN = re.compile(r'^[\u4e00-\u9fff]+$')
SILABA = re.compile(r'[a-z]+[1-5]?')

# Nombres de persona del corpus que jieba parte (赵/红霞, 谷/开来, 袁/腾飞…).
# Se agregan al diccionario de jieba para que queden como una sola palabra.
DICCIONARIO = ['赵红霞', '谷开来', '袁腾飞', '吴文康', '罗昌平', '薛蛮子', '郭立新', '王旭光',
               '杨栋梁', '王功权', '李元龙', '李天一', '芮成钢']

for nombre in DICCIONARIO: jieba.add_word(nombre, tag = 'nr')

# %% Carga
def cargar(nombre: str, carpeta: Path = carpeta) -> pd.DataFrame:
    """Lee train, val o test y verifica que el texto esté limpio."""
    ruta = carpeta / f'{nombre}.csv'

    if not ruta.exists():

        raise FileNotFoundError(f'No existe {ruta.resolve()}. Corre antes particion.py')

    df = pd.read_csv(ruta, encoding = 'utf-8', dtype = {'texto_zh': str, 'pinyin': str, 'tema': str})

    if df['texto_zh'].str.contains('​', regex = False).any():

        raise ValueError(f'{nombre}: texto_zh todavía contiene U+200B')

    return df

def cargar_particiones(carpeta: Path = carpeta) -> dict:
    """Devuelve {'train': df, 'val': df, 'test': df}."""
    return {n: cargar(n, carpeta) for n in ['train', 'val', 'test']}

# %% Representaciones
def palabras(texto: str) -> list:
    """Segmenta con jieba y conserva las palabras formadas solo por caracteres chinos."""
    return [t for t in jieba.lcut(texto) if HAN.match(t)]

def caracteres(texto: str) -> list:
    """Cada carácter chino es un token (sin puntuación, dígitos ni letras latinas)."""
    return re.findall(r'[\u4e00-\u9fff]', texto)

def silabas(p: str) -> list:
    """Sílabas del pinyin sin tono."""
    return [re.sub(r'\d', '', t) for t in str(p).split() if SILABA.fullmatch(t)]

def bigramas_silabas(p: str) -> list:
    """Pares consecutivos de sílabas sin tono, unidos con '_'."""
    lst = silabas(p)
    return [f'{a}_{b}' for a, b in zip(lst, lst[1:])]

# Nombre de la representación -> (columna de entrada, función que tokeniza)
REPRESENTACIONES = {
    'palabras': ('texto_zh', palabras),
    'caracteres': ('texto_zh', caracteres),
    'silabas': ('pinyin', silabas),
    'bigramas_silabas': ('pinyin', bigramas_silabas)}

def tokens(df: pd.DataFrame, representacion: str) -> np.ndarray:
    """Lista de tokens por publicación, como arreglo de objetos para usar con sklearn."""
    columna, funcion = REPRESENTACIONES[representacion]

    X = np.empty(len(df), dtype = object)

    for i, texto in enumerate(df[columna].fillna('')): X[i] = funcion(texto)

    return X

def identidad(x):
    """Analizador para sklearn cuando los tokens ya vienen separados."""
    return x
