"""
Recorta Noto Sans SC y Noto Serif SC a los caracteres que usa la presentación
y los guarda en presentacion/fonts/ como WOFF (sin internet al abrirla).

Las fuentes completas pesan ~17 MB y ~25 MB; el subconjunto, unos cientos de KB.
Hay que volver a correrlo si se agregan textos en chino nuevos (por ejemplo,
después de cambiar los ejemplos de exportar_datos.py).

Requiere fontTools (pip install fonttools). Las fuentes completas (fuentes
variables de Google Fonts, licencia OFL) se descargan de:
  https://github.com/google/fonts/raw/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf
  https://github.com/google/fonts/raw/main/ofl/notoserifsc/NotoSerifSC%5Bwght%5D.ttf

Uso:
    python presentacion/fuentes.py RUTA/NotoSansSC[wght].ttf RUTA/NotoSerifSC[wght].ttf
"""
import sys

from pathlib import Path
from fontTools import subset

AQUI = Path(__file__).resolve().parent
FUENTES = AQUI / 'fonts'


def caracteres() -> str:
    """Todos los caracteres de index.html, js/, css/ y data/, más ASCII y Latin-1."""
    texto = ''
    for patron in ['index.html', 'js/*.js', 'css/*.css', 'data/*.json']:
        for ruta in AQUI.glob(patron):
            texto += ruta.read_text(encoding='utf-8')
    base = ''.join(chr(c) for c in range(0x20, 0x7F)) + ''.join(chr(c) for c in range(0xA0, 0x180))
    extra = '–—‘’“”«»…·•→←↓↑−×±≤≥≈ ​　、。，．：；！？（）【】《》「」『』'
    return ''.join(sorted(set(texto + base + extra)))


def recortar(origen: Path, destino: Path, texto: str) -> None:
    opciones = subset.Options()
    opciones.flavor = 'woff'
    opciones.layout_features = ['*']
    opciones.name_IDs = ['*']
    opciones.notdef_outline = True
    fuente = subset.load_font(str(origen), opciones)
    sub = subset.Subsetter(opciones)
    sub.populate(text=texto)
    sub.subset(fuente)
    subset.save_font(fuente, str(destino), opciones)
    print(f'{destino.relative_to(AQUI)}: {destino.stat().st_size / 1024:.0f} KB')


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    FUENTES.mkdir(exist_ok=True)
    texto = caracteres()
    print(f'{len(texto)} caracteres distintos')
    recortar(Path(sys.argv[1]), FUENTES / 'NotoSansSC-subconjunto.woff', texto)
    recortar(Path(sys.argv[2]), FUENTES / 'NotoSerifSC-subconjunto.woff', texto)


if __name__ == '__main__':
    main()
