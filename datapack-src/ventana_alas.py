"""Ventana aprobada 29/11. Original local; fondo procesado propio versionable."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import ventanas_20_11 as V

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '.local/gemini-nave/forja/limpia_v1.png'
CHEST, WINGS = 20, 24
COMBINE, SEPARATE = tuple(range(36, 40)), tuple(range(41, 45))
# Lineas medidas en limpia_v1: 3x9 + barra rapida.
_GX = [230, 293, 356, 419, 482, 545, 608, 671, 734, 797]
GX = ([0] + _GX + [1024], [-35.2] + V._rejilla(31, 9) + [257.3])
GY = ([0, 128, 145, 181, 270, 377, 525, 638, 668, 730, 791, 852, 874, 928, 1024],
      [0, 55, 68, 83, 101, 120, 128, 146, 178.5, 196.5, 214.5, 232.5, 236.5, 254.5, 280])

def panel():
    src = Image.open(SOURCE).convert('RGB').filter(ImageFilter.GaussianBlur(.7))
    upper = ([0, 120, 212, 345, 478, 535, 674, 812, 904, 1024],
             [0, 31, 48, 75, 102, 120, 147, 174, 193, 224])
    im = V._deformar(src, upper, GY, (448, 560))
    bottom = V._deformar(src, GX, GY, (448, 560))
    im.paste(bottom.crop((54, 340, 394, 520)), (54, 340))
    V._casillas(im, 31, 179, 3, (30, 30, 36, 255), (118, 118, 124, 255))
    V._casillas(im, 31, 237, 1, (30, 30, 36, 255), (118, 118, 124, 255))
    return im

def generate():
    V.OUT.mkdir(parents=True, exist_ok=True)
    im = panel()
    im.save(V.OUT / 'alas.png')
    out = ROOT / 'build/previews'; out.mkdir(parents=True, exist_ok=True)
    im.save(out / 'ventana_alas.png')
    d = ImageDraw.Draw(im)
    for slot in (CHEST, WINGS, *COMBINE, *SEPARATE):
        x, y = 31 + slot % 9 * 18, 57 + slot // 9 * 18
        d.rectangle((x*2, y*2, (x+16)*2-1, (y+16)*2-1), outline='lime')
        d.text((x*2, y*2), str(slot), fill='white')
    im.save(out / 'ventana_alas_slots.png')

if __name__ == '__main__':
    generate()
