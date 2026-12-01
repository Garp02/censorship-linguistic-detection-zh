"""
Guarda en img/ todas las figuras de eda.ipynb y analisis_final.ipynb.

Ejecuta cada notebook en memoria, con una resolución mayor que la de pantalla,
y guarda cada figura como PNG. Los notebooks no se modifican.

Nombre de cada archivo: <notebook>_<número>_<sección>.png, donde la sección es
el último encabezado markdown antes de la figura. Las matrices de confusión
llevan además el nombre del modelo, en el mismo orden que el notebook (F1 macro
en test, de mayor a menor).

Uso:
    python figuras.py
    python figuras.py --dpi 300
    python figuras.py --sin-ejecutar # solo extrae las figuras ya guardadas en los notebooks
"""
# %% Bibliotecas
import re
import base64
import argparse
import unicodedata
import nbformat
import pandas as pd

from pathlib import Path
from nbclient import NotebookClient

salida = Path('img')
resultados = Path('resultados')
NOTEBOOKS = {'eda': Path('eda.ipynb'), 'final': Path('analisis_final.ipynb')}

# %% Funciones
def slug(texto: str, largo: int = 50) -> str:
    """Encabezado -> nombre de archivo: sin acentos, en minúsculas y con guiones."""
    texto = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode()
    texto = re.sub(r'[^a-z0-9]+', '-', texto.lower()).strip('-')

    return texto[:largo].rstrip('-') or 'figura'

def ejecutar(ruta: Path, dpi: int):
    """Ejecuta el notebook en memoria con la resolución indicada."""
    nb = nbformat.read(ruta, as_version = 4)

    # Después de la celda de configuración (la que fija figure.dpi) se cambia la resolución
    config = next(i for i, c in enumerate(nb.cells) if c.cell_type == 'code' and 'plt.rcParams.update' in c.source)
    nb.cells.insert(config + 1, nbformat.v4.new_code_cell(f"plt.rcParams['figure.dpi'] = {dpi}"))

    NotebookClient(nb, timeout = 1800, kernel_name = 'python3',
                   resources = {'metadata': {'path': str(Path.cwd())}}).execute()

    return nb

def figuras(nb) -> list:
    """Lista de (sección, PNG) en el orden en que aparecen en el notebook."""
    seccion, lista = 'inicio', []

    for c in nb.cells:

        if c.cell_type == 'markdown':

            encabezados = [l.lstrip('#').strip() for l in c.source.splitlines() if l.startswith('#')]

            if encabezados: seccion = encabezados[-1]

        else:

            for o in c.get('outputs', []):

                if 'image/png' in o.get('data', {}): lista.append((seccion, base64.b64decode(o['data']['image/png'])))

    return lista

def modelos_por_f1() -> list:
    """Modelos en el orden de las matrices de confusión, como 'svm-silabas'."""
    metricas = pd.read_csv(resultados / 'test_metricas.csv').sort_values('f1_macro_test', ascending = False)

    return [slug(m.replace('dispersa:', '').replace('densa:', '').replace('lenguaje:', '').replace(':', '-'))
            for m in metricas['modelo']]

# %% Main
if __name__ == '__main__':

    ap = argparse.ArgumentParser(description = __doc__,
                                 formatter_class = argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dpi', type = int, default = 200, help = 'Resolución de las figuras')
    ap.add_argument('--sin-ejecutar', action = 'store_true',
                    help = 'Extrae las figuras guardadas en los notebooks sin volver a ejecutarlos')
    args = ap.parse_args()

    salida.mkdir(exist_ok = True)

    # Se borran los PNG anteriores para no mezclar figuras de corridas distintas
    for f in salida.glob('*.png'): f.unlink()

    modelos = modelos_por_f1()
    total = 0

    for prefijo, ruta in NOTEBOOKS.items():

        print(f'{ruta}: {"leyendo" if args.sin_ejecutar else f"ejecutando con dpi = {args.dpi}"}...')
        nb = nbformat.read(ruta, as_version = 4) if args.sin_ejecutar else ejecutar(ruta, args.dpi)
        k_matriz = 0

        for n, (seccion, png) in enumerate(figuras(nb), start = 1):

            nombre = f'{prefijo}_{n:02d}_{slug(seccion)}'

            if slug(seccion) == 'matrices-de-confusion' and k_matriz < len(modelos):

                nombre += f'_{modelos[k_matriz]}'
                k_matriz += 1

            (salida / f'{nombre}.png').write_bytes(png)
            print(f'  {nombre}.png')
            total += 1

    print(f'\nListo. {total} figuras en: {salida.resolve()}')
