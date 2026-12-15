"""Núcleo do ARA 910 Memória Longa.

Heurística local e transparente (modelo de brinquedo, sem IA, sem
embeddings, sem nuvem): cada memória é uma ficha com texto, etiquetas
(tags), importância declarada (0–1) e dias lógicos de criação/último
acesso. A busca ranqueia por

    score = 0,55·relevância + 0,25·recência + 0,20·importância

- relevância: fração dos termos da consulta presentes no texto ou nas
  etiquetas (comparação sem acento/caixa, palavras vazias removidas);
- recência: exp(−idade/30), onde idade = dia − último acesso (dias
  lógicos, nunca a data do relógio na demo);
- importância: o valor declarado na ficha.

Consolidação funde quase-duplicadas (Jaccard de termos ≥ limiar) e o
esquecimento seletivo arquiva fichas velhas, pouco importantes e com
retenção baixa — sempre relatando o quê e por quê.
"""
import copy
import json
import math
import os
import re
import unicodedata
from pathlib import Path

PESO_RELEVANCIA = 0.55
PESO_RECENCIA = 0.25
PESO_IMPORTANCIA = 0.20
TAU_DIAS = 30.0            # constante de decaimento da recência
LIMIAR_JACCARD = 0.70      # quase-duplicada a partir daqui
IDADE_MINIMA_ESQUECER = 30  # dias sem acesso para poder esquecer
IMPORTANCIA_MAXIMA_ESQUECER = 0.35
RETENCAO_MAXIMA_ESQUECER = 0.30

VAZIAS = {
    "a", "ao", "aos", "as", "com", "da", "das", "de", "do", "dos", "e",
    "em", "na", "nas", "no", "nos", "o", "os", "para", "pela", "pelo",
    "por", "que", "se", "sem", "um", "uma", "uns", "umas",
}


class ErroMemoria(Exception):
    pass


def normalizar(texto):
    """Minúsculas sem acento: 'Café' -> 'cafe'."""
    decomposto = unicodedata.normalize("NFKD", str(texto).lower())
    return "".join(c for c in decomposto if not unicodedata.combining(c))


def termos(texto):
    """Conjunto de termos úteis (sem acento, sem palavras vazias)."""
    return {t for t in re.findall(r"[a-z0-9]+", normalizar(texto))
            if t not in VAZIAS}


def validar_memoria(m):
    if not isinstance(m, dict):
        raise ErroMemoria("memória precisa ser um objeto JSON")
    texto = str(m.get("texto") or "").strip()
    if not texto:
        raise ErroMemoria("memória sem texto")
    try:
        importancia = float(m.get("importancia", 0.5))
        criado = int(m.get("criado_dia", 0))
        ultimo = int(m.get("ultimo_acesso_dia", criado))
        acessos = int(m.get("acessos", 0))
    except (TypeError, ValueError):
        raise ErroMemoria("importancia/dias/acessos precisam ser números")
    if not 0.0 <= importancia <= 1.0:
        raise ErroMemoria("importancia precisa estar entre 0 e 1")
    if criado < 0 or ultimo < criado or acessos < 0:
        raise ErroMemoria("dias/acessos inconsistentes (ultimo >= criado >= 0)")
    tags = m.get("tags") or []
    if not isinstance(tags, list):
        raise ErroMemoria("tags precisa ser uma lista")
    return {
        "id": str(m.get("id") or ""),
        "texto": texto,
        "tags": sorted({normalizar(t).strip() for t in tags if str(t).strip()}),
        "importancia": round(importancia, 4),
        "criado_dia": criado,
        "ultimo_acesso_dia": ultimo,
        "acessos": acessos,
        "arquivada": bool(m.get("arquivada", False)),
    }


def recencia(memoria, dia):
    idade = max(0, int(dia) - memoria["ultimo_acesso_dia"])
    return math.exp(-idade / TAU_DIAS)


def relevancia(memoria, termos_consulta):
    if not termos_consulta:
        return 0.0
    presentes = termos(memoria["texto"]) | set(memoria["tags"])
    return len(termos_consulta & presentes) / len(termos_consulta)


def componentes(memoria, termos_consulta, dia):
    rel = relevancia(memoria, termos_consulta)
    rec = recencia(memoria, dia)
    imp = memoria["importancia"]
    return {
        "relevancia": round(rel, 4),
        "recencia": round(rec, 4),
        "importancia": round(imp, 4),
        "score": round(PESO_RELEVANCIA * rel + PESO_RECENCIA * rec
                       + PESO_IMPORTANCIA * imp, 4),
    }


def buscar(memorias, consulta, dia, limite=10, registrar=False):
    """Busca ranqueada (só fichas ativas com relevância > 0).

    Com registrar=True, as fichas devolvidas ganham +1 acesso e
    ultimo_acesso_dia = dia (é assim que a recência se renova).
    """
    tc = termos(consulta)
    if not tc:
        raise ErroMemoria("consulta sem termos úteis")
    if int(limite) < 1:
        raise ErroMemoria("limite precisa ser >= 1")
    achados = []
    for m in memorias:
        if m["arquivada"]:
            continue
        comp = componentes(m, tc, dia)
        if comp["relevancia"] <= 0:
            continue
        achados.append((m, comp))
    achados.sort(key=lambda par: (-par[1]["score"], par[0]["id"]))
    achados = achados[:int(limite)]
    resultado = []
    for m, comp in achados:
        if registrar:
            m["acessos"] += 1
            m["ultimo_acesso_dia"] = max(m["ultimo_acesso_dia"], int(dia))
        resultado.append({**copy.deepcopy(m), **comp})
    return resultado


def jaccard(a, b):
    ta, tb = termos(a["texto"]), termos(b["texto"])
    if not ta and not tb:
        return 1.0
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def consolidar(memorias, limiar=LIMIAR_JACCARD):
    """Funde quase-duplicadas (Jaccard >= limiar), deterministicamente.

    Sobrevive a ficha de maior importância (empate: criada antes, depois
    menor id); o texto guardado é o mais longo dos dois, as etiquetas se
    unem, importância é a maior, acessos somam, criado é o menor e
    último acesso é o maior. Devolve (memorias, fusoes).
    """
    if not 0.0 < float(limiar) <= 1.0:
        raise ErroMemoria("limiar precisa estar em (0, 1]")
    fichas = [copy.deepcopy(m) for m in memorias]
    fusoes = []
    while True:
        ativas = sorted((m for m in fichas if not m["arquivada"]),
                        key=lambda m: m["id"])
        par = None
        for i, a in enumerate(ativas):
            for b in ativas[i + 1:]:
                j = jaccard(a, b)
                if j >= limiar:
                    par = (a, b, j)
                    break
            if par:
                break
        if not par:
            break
        a, b, j = par
        mantida, absorvida = sorted(
            (a, b),
            key=lambda m: (-m["importancia"], m["criado_dia"], m["id"]))
        fundida = {
            "id": mantida["id"],
            "texto": max((a["texto"], b["texto"]), key=len),
            "tags": sorted(set(a["tags"]) | set(b["tags"])),
            "importancia": max(a["importancia"], b["importancia"]),
            "criado_dia": min(a["criado_dia"], b["criado_dia"]),
            "ultimo_acesso_dia": max(a["ultimo_acesso_dia"],
                                     b["ultimo_acesso_dia"]),
            "acessos": a["acessos"] + b["acessos"],
            "arquivada": False,
        }
        fichas = [m for m in fichas if m["id"] not in (a["id"], b["id"])]
        fichas.append(fundida)
        fusoes.append({
            "mantida": mantida["id"],
            "absorvida": absorvida["id"],
            "jaccard": round(j, 4),
            "texto_guardado": fundida["texto"],
            "tags": fundida["tags"],
            "importancia": fundida["importancia"],
        })
    fichas.sort(key=lambda m: m["id"])
    return fichas, fusoes


def retencao(memoria, dia):
    """0,6·importância + 0,4·recência — quanto a ficha ainda 'segura'."""
    return round(0.6 * memoria["importancia"] + 0.4 * recencia(memoria, dia), 4)


def esquecer(memorias, dia, remover=False):
    """Esquecimento seletivo determinístico.

    Arquiva (ou remove, se remover=True) fichas ativas com idade sem
    acesso >= 30 dias, importância < 0,35 e retenção < 0,30. Ficha
    importante nunca é esquecida por idade. Devolve (memorias, relatorio).
    """
    fichas = [copy.deepcopy(m) for m in memorias]
    relatorio = []
    restantes = []
    for m in sorted(fichas, key=lambda x: x["id"]):
        idade = max(0, int(dia) - m["ultimo_acesso_dia"])
        ret = retencao(m, dia)
        esquecer_esta = (
            not m["arquivada"]
            and idade >= IDADE_MINIMA_ESQUECER
            and m["importancia"] < IMPORTANCIA_MAXIMA_ESQUECER
            and ret < RETENCAO_MAXIMA_ESQUECER)
        if esquecer_esta:
            relatorio.append({
                "id": m["id"],
                "texto": m["texto"],
                "acao": "removida" if remover else "arquivada",
                "idade_dias": idade,
                "importancia": m["importancia"],
                "retencao": ret,
                "motivo": (f"{idade} dias sem acesso, importância "
                           f"{m['importancia']:.2f} < 0,35 e retenção "
                           f"{ret:.4f} < 0,30"),
            })
            if remover:
                continue
            m = {**m, "arquivada": True}
        restantes.append(m)
    restantes.sort(key=lambda m: m["id"])
    return restantes, relatorio


# ---------------------------------------------------------------- arquivo

def caminho_padrao(arquivo=None):
    if arquivo:
        return Path(arquivo)
    env = os.environ.get("ARA910_ARQUIVO")
    return Path(env) if env else Path.home() / ".ara910-memorias.json"


def carregar(arquivo=None):
    caminho = caminho_padrao(arquivo)
    if not caminho.exists():
        return []
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ErroMemoria(f"arquivo de memórias ilegível: {e}")
    lista = dados.get("memorias") if isinstance(dados, dict) else dados
    if not isinstance(lista, list):
        raise ErroMemoria("arquivo precisa conter {\"memorias\": [...]}")
    fichas = [validar_memoria(m) for m in lista]
    ids = [m["id"] for m in fichas]
    if len(ids) != len(set(ids)) or "" in ids:
        raise ErroMemoria("ids de memória duplicados ou vazios")
    return sorted(fichas, key=lambda m: m["id"])


def salvar(memorias, arquivo=None):
    caminho = caminho_padrao(arquivo)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    dados = {"versao": 1,
             "memorias": sorted((validar_memoria(m) for m in memorias),
                                key=lambda m: m["id"])}
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
    return caminho


def proximo_id(memorias):
    maior = 0
    for m in memorias:
        achado = re.fullmatch(r"m(\d+)", m["id"])
        if achado:
            maior = max(maior, int(achado.group(1)))
    return f"m{maior + 1:02d}"


def adicionar(memorias, texto, tags=None, importancia=0.5, dia=0):
    nova = validar_memoria({
        "id": proximo_id(memorias), "texto": texto, "tags": tags or [],
        "importancia": importancia, "criado_dia": dia,
        "ultimo_acesso_dia": dia, "acessos": 0, "arquivada": False,
    })
    memorias.append(nova)
    return nova


# ------------------------------------------------------------------- demo

DIA_DEMO = 100
CONSULTA_DEMO = "café manhã"


def memorias_demo():
    """Conjunto fixo da demo (dias lógicos, sem relógio)."""
    brutas = [
        ("m01", "O usuário prefere café sem açúcar pela manhã antes de programar",
         ["rotina", "cafe"], 0.90, 90, 98, 5),
        ("m02", "O usuário prefere café sem açúcar de manhã cedo antes de programar",
         ["cafe", "manha"], 0.75, 92, 97, 3),
        ("m03", "Aniversário da mãe do usuário é em 14 de março",
         ["familia", "aniversario"], 0.95, 10, 99, 12),
        ("m04", "Projeto ARA publica agentes locais em lotes na madrugada",
         ["ara", "projeto"], 0.85, 80, 99, 9),
        ("m05", "Reunião de revisão do projeto ARA às sextas de manhã",
         ["ara", "reuniao"], 0.70, 85, 95, 4),
        ("m06", "Promoção de fones bluetooth vista numa loja qualquer",
         ["compras"], 0.10, 5, 8, 1),
        ("m07", "Horário do ônibus para o centro anotado num papel",
         ["transporte"], 0.20, 20, 25, 2),
        ("m08", "Contrato de aluguel vence em dezembro e exige aviso prévio",
         ["casa", "contrato"], 0.92, 0, 30, 3),
        ("m09", "Ideia solta: testar um tema azul no editor",
         ["ideias"], 0.15, 98, 99, 1),
        ("m10", "Receita de bolo de fubá da avó leva erva-doce e queijo",
         ["receita", "familia"], 0.60, 60, 90, 6),
    ]
    return [validar_memoria({
        "id": i, "texto": t, "tags": tags, "importancia": imp,
        "criado_dia": criado, "ultimo_acesso_dia": ultimo,
        "acessos": acessos, "arquivada": False,
    }) for i, t, tags, imp, criado, ultimo, acessos in brutas]


def demo():
    fichas = memorias_demo()
    achados = buscar(copy.deepcopy(fichas), CONSULTA_DEMO, DIA_DEMO)
    consolidadas, fusoes = consolidar(fichas)
    finais, esquecidas = esquecer(consolidadas, DIA_DEMO)
    return {
        "agente": "ARA 910 Memória Longa",
        "modelo": ("heurística local transparente (modelo de brinquedo): "
                   "sem IA, sem embeddings, sem nuvem"),
        "dia_logico": DIA_DEMO,
        "pesos": {"relevancia": PESO_RELEVANCIA, "recencia": PESO_RECENCIA,
                  "importancia": PESO_IMPORTANCIA, "tau_dias": TAU_DIAS},
        "memorias_iniciais": len(fichas),
        "consulta": CONSULTA_DEMO,
        "busca": [{k: a[k] for k in ("id", "texto", "relevancia", "recencia",
                                     "importancia", "score")}
                  for a in achados],
        "consolidacao": {"limiar_jaccard": LIMIAR_JACCARD, "fusoes": fusoes,
                         "restantes": len(consolidadas)},
        "esquecimento": {"esquecidas": esquecidas,
                         "ativas": sum(1 for m in finais if not m["arquivada"]),
                         "arquivadas": sum(1 for m in finais if m["arquivada"]),
                         "total": len(finais)},
        "memorias": finais,
    }


def grafico_svg():
    """Componentes do score da busca da demo, em barras empilhadas.

    Determinístico byte a byte: só depende do conjunto fixo da demo.
    """
    achados = buscar(memorias_demo(), CONSULTA_DEMO, DIA_DEMO)
    largura, altura = 820, 360
    x0, largura_barra = 210, 520
    cores = {"relevancia": "#8a5a2b", "recencia": "#c9a227",
             "importancia": "#5d7a4a"}
    pesos = {"relevancia": PESO_RELEVANCIA, "recencia": PESO_RECENCIA,
             "importancia": PESO_IMPORTANCIA}
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" '
        f'height="{altura}" viewBox="0 0 {largura} {altura}">',
        '<rect width="820" height="360" fill="#f7efdb"/>',
        '<rect x="14" y="14" width="792" height="332" fill="none" '
        'stroke="#8a5a2b" stroke-width="3"/>',
        '<text x="410" y="52" text-anchor="middle" '
        'font-family="Georgia, serif" font-size="24" fill="#4a2f16">'
        'ARA 910 — de onde vem o score</text>',
        '<text x="410" y="78" text-anchor="middle" '
        'font-family="Georgia, serif" font-size="14" fill="#7a5a33">'
        f'busca “{CONSULTA_DEMO}” no dia lógico {DIA_DEMO} · '
        'score = 0,55·relevância + 0,25·recência + 0,20·importância</text>',
    ]
    for i, a in enumerate(achados):
        y = 120 + i * 62
        partes.append(
            f'<text x="{x0 - 12}" y="{y + 20}" text-anchor="end" '
            f'font-family="Courier New, monospace" font-size="15" '
            f'fill="#4a2f16">{a["id"]}</text>')
        x = x0
        for nome in ("relevancia", "recencia", "importancia"):
            w = pesos[nome] * a[nome] * largura_barra
            partes.append(
                f'<rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="30" '
                f'fill="{cores[nome]}"/>')
            x += w
        partes.append(
            f'<text x="{x + 10:.2f}" y="{y + 20}" '
            f'font-family="Courier New, monospace" font-size="15" '
            f'fill="#4a2f16">{a["score"]:.4f}</text>')
    lx = x0
    for nome, rotulo in (("relevancia", "relevância ×0,55"),
                         ("recencia", "recência ×0,25"),
                         ("importancia", "importância ×0,20")):
        partes.append(f'<rect x="{lx}" y="312" width="16" height="16" '
                      f'fill="{cores[nome]}"/>')
        partes.append(f'<text x="{lx + 22}" y="325" '
                      f'font-family="Georgia, serif" font-size="13" '
                      f'fill="#4a2f16">{rotulo}</text>')
        lx += 190
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
