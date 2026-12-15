#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) da saída real da demo.

Cena: gaveteiro de madeira com etiquetas de papel e puxadores de latão;
a gaveta m01 abre e a ficha do café sobe, com o score real da demo.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from memoria import core
from PIL import Image, ImageDraw, ImageFont

W, H = 820, 460
PAREDE = (58, 42, 24)
MADEIRA = (138, 90, 43)
MADEIRA_ESCURA = (95, 58, 23)
FRENTE = (150, 99, 47)
PAPEL = (253, 246, 223)
TINTA = (61, 39, 18)
LATAO = (201, 162, 39)
LATAO_CLARO = (240, 214, 126)


def fonte(tamanho, tipo="serif"):
    caminhos = {
        "serif": "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "serif-bold": "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "mono": "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "mono-bold": "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    }
    caminho = caminhos[tipo]
    if os.path.exists(caminho):
        return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def gaveta(d, x, y, w, h, memoria, desloc_y=0):
    y += desloc_y
    d.rectangle([x, y, x + w, y + h], fill=FRENTE, outline=(74, 44, 14), width=2)
    d.rectangle([x + 6, y + 6, x + w - 6, y + h - 6],
                outline=(255, 220, 160), width=1)
    for i in range(1, 5):  # veio da madeira
        d.line([x + 4, y + i * h // 5, x + w - 4, y + i * h // 5 + 3],
               fill=(124, 79, 32), width=1)
    # moldura de latão + etiqueta de papel
    ex, ey, ew, eh = x + w // 2 - 46, y + 10, 92, 34
    d.rectangle([ex - 3, ey - 3, ex + ew + 3, ey + eh + 3], fill=LATAO,
                outline=(110, 82, 8), width=1)
    d.rectangle([ex, ey, ex + ew, ey + eh], fill=PAPEL)
    d.text((x + w // 2, ey + 10), memoria["id"], font=fonte(14, "mono-bold"),
           fill=TINTA, anchor="mm")
    d.text((x + w // 2, ey + 25), " · ".join(memoria["tags"])[:16],
           font=fonte(8, "mono"), fill=(122, 90, 51), anchor="mm")
    # puxador de latão (concha)
    px, py = x + w // 2, y + h - 18
    d.pieslice([px - 30, py - 14, px + 30, py + 16], 0, 180, fill=LATAO,
               outline=(110, 82, 8), width=1)
    d.rectangle([px - 30, py - 15, px + 30, py - 11], fill=LATAO_CLARO)


def cena(abertura=0.0):
    """abertura 0..1: a gaveta m01 desliza e a ficha sobe."""
    dados = core.demo()
    memorias = core.memorias_demo()
    melhor = dados["busca"][0]
    im = Image.new("RGB", (W, H), PAREDE)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 118):  # tábuas da parede
        d.line([x, 0, x, H], fill=(40, 28, 14), width=2)
    # corpo do gaveteiro
    d.rectangle([46, 30, W - 46, H - 26], fill=MADEIRA, outline=(51, 32, 10),
                width=3)
    for i in range(14):
        y = 40 + i * 30
        d.line([52, y, W - 52, y + 4], fill=(124, 79, 32), width=1)
    # cornija + placa de latão
    d.rectangle([46, 30, W - 46, 96], fill=MADEIRA_ESCURA,
                outline=(51, 32, 10), width=2)
    d.rectangle([W // 2 - 252, 42, W // 2 + 252, 86], fill=LATAO,
                outline=(110, 82, 8), width=2)
    d.text((W // 2, 58), "ARA 910 · MEMÓRIA LONGA", font=fonte(21, "serif-bold"),
           fill=(74, 53, 3), anchor="mm")
    d.text((W // 2, 78), "cada lembrança na sua gaveta, com etiqueta",
           font=fonte(12, "serif"), fill=(74, 53, 3), anchor="mm")
    for sx in (W // 2 - 236, W // 2 + 236):
        d.ellipse([sx - 4, 60, sx + 4, 68], fill=LATAO_CLARO,
                  outline=(110, 82, 8))
    # grade de gavetas 5 x 2 (as 10 fichas da demo)
    gx, gy, gw, gh, gap = 66, 112, 132, 104, 8
    for i, m in enumerate(memorias):
        col, lin = i % 5, i // 5
        x = gx + col * (gw + gap)
        y = gy + lin * (gh + gap)
        if i == 0 and abertura > 0:
            # cavidade escura + ficha subindo atrás da frente
            d.rectangle([x, y, x + gw, y + gh], fill=(38, 24, 10))
            ficha_y = y + 18 - int(abertura * 66)
            d.rectangle([x + 12, ficha_y, x + gw - 12, ficha_y + 92],
                        fill=PAPEL, outline=(190, 160, 100), width=1)
            d.line([x + 24, ficha_y, x + 24, ficha_y + 92],
                   fill=(190, 80, 80), width=2)
            d.text((x + gw // 2 + 4, ficha_y + 16), "café · manhã",
                   font=fonte(12, "mono-bold"), fill=TINTA, anchor="mm")
            d.text((x + gw // 2 + 4, ficha_y + 36), "score",
                   font=fonte(11, "mono"), fill=(122, 90, 51), anchor="mm")
            d.text((x + gw // 2 + 4, ficha_y + 50), f"{melhor['score']:.4f}",
                   font=fonte(19, "mono-bold"), fill=(138, 90, 43), anchor="mm")
            gaveta(d, x, y, gw, gh, m, desloc_y=int(abertura * 30))
        else:
            gaveta(d, x, y, gw, gh, m)
    # rodapé de papel com os números reais da demo
    d.rectangle([66, 348, W - 66, 416], fill=PAPEL, outline=(190, 160, 100),
                width=1)
    d.line([92, 348, 92, 416], fill=(190, 80, 80), width=2)
    linhas = [
        f"busca “{dados['consulta']}” (dia {dados['dia_logico']}): "
        + "  ·  ".join(f"{a['id']} {a['score']:.4f}" for a in dados["busca"]),
        f"consolidação: m02 → m01 (Jaccard "
        f"{dados['consolidacao']['fusoes'][0]['jaccard']:.4f}) · "
        f"esquecidas: m06, m07",
        "heurística local transparente · sem IA · sem nuvem · 127.0.0.1:9100",
    ]
    for i, linha in enumerate(linhas):
        d.text((W // 2 + 10, 366 + i * 19), linha, font=fonte(13, "mono"),
               fill=TINTA, anchor="mm")
    return im


def main():
    raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    assets = os.path.join(raiz, "assets")
    os.makedirs(assets, exist_ok=True)
    cena(abertura=0.85).save(os.path.join(assets, "print.png"))
    quadros = [cena(abertura=t / 7) for t in range(8)]
    quadros += [cena(abertura=1.0)] * 2
    quadros += [cena(abertura=1 - t / 3) for t in (1, 2)]
    quadros[0].save(os.path.join(assets, "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=300, loop=0)
    print(f"assets gerados: print.png, demo.gif ({len(quadros)} quadros)")


if __name__ == "__main__":
    main()
