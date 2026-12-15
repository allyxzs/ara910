import argparse
import datetime
import json
import sys
from pathlib import Path

from . import __version__, core
from .server import servir

AJUDA = """ARA 910 Memória Longa — cada lembrança na sua gaveta, com etiqueta.

Uso: ara910 <comando> [opções]

Comandos:
  demo                          demonstração offline determinística (dia lógico 100)
  listar [--todas]              lista as fichas do arquivo (ativas; --todas inclui arquivadas)
  adicionar "TEXTO"             guarda uma memória nova
      [--tags a,b] [--importancia 0.8] [--dia N]
  buscar "CONSULTA"             busca ranqueada (relevância+recência+importância)
      [--dia N] [--limite N] [--sem-registrar]
  consolidar [--limiar 0.7]     funde quase-duplicadas (Jaccard) [--simular]
  esquecer [--dia N]            arquiva fichas velhas e pouco importantes
      [--remover] [--simular]   (--remover apaga em vez de arquivar)
  grafico [ARQUIVO]             gera assets/grafico.svg (ou o caminho dado)
  serve [--porta N]             interface web em 127.0.0.1:9100
  --version                     versão
  help                          esta ajuda

As memórias ficam num JSON local: ~/.ara910-memorias.json por padrão,
ou $ARA910_ARQUIVO, ou --arquivo CAMINHO em qualquer comando.
--dia é o dia lógico (inteiro); sem ele, usa o ordinal da data de hoje.
Buscar registra o acesso (renova a recência), salvo --sem-registrar.
Heurística local transparente: sem IA, sem embeddings, sem nuvem.
"""


def _dia(valor):
    return datetime.date.today().toordinal() if valor is None else valor


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(AJUDA)
        return 0
    if argv[0] in ("--version", "-V", "version"):
        print(f"ARA 910 Memória Longa {__version__}")
        return 0
    comando, resto = argv[0], argv[1:]
    p = argparse.ArgumentParser(prog=f"ara910 {comando}")
    p.add_argument("--arquivo", default=None)
    try:
        if comando == "demo":
            p.parse_args(resto)
            print(json.dumps(core.demo(), ensure_ascii=False, indent=2))
        elif comando == "listar":
            p.add_argument("--todas", action="store_true")
            p.add_argument("--dia", type=int, default=None)
            a = p.parse_args(resto)
            fichas = core.carregar(a.arquivo)
            dia = _dia(a.dia)
            mostradas = [m for m in fichas if a.todas or not m["arquivada"]]
            if not mostradas:
                print("Gaveteiro vazio.")
            for m in mostradas:
                estado = "arquivada" if m["arquivada"] else "ativa"
                print(f"{m['id']}  [{estado}] imp {m['importancia']:.2f}  "
                      f"retenção {core.retencao(m, dia):.4f}  "
                      f"acessos {m['acessos']}  tags {','.join(m['tags']) or '-'}"
                      f"  {m['texto']}")
        elif comando == "adicionar":
            p.add_argument("texto")
            p.add_argument("--tags", default="")
            p.add_argument("--importancia", type=float, default=0.5)
            p.add_argument("--dia", type=int, default=None)
            a = p.parse_args(resto)
            fichas = core.carregar(a.arquivo)
            nova = core.adicionar(
                fichas, a.texto,
                tags=[t for t in a.tags.split(",") if t.strip()],
                importancia=a.importancia, dia=_dia(a.dia))
            destino = core.salvar(fichas, a.arquivo)
            print(f"Guardada na gaveta {nova['id']}: {nova['texto']}")
            print(f"Arquivo: {destino}")
        elif comando == "buscar":
            p.add_argument("consulta")
            p.add_argument("--dia", type=int, default=None)
            p.add_argument("--limite", type=int, default=10)
            p.add_argument("--sem-registrar", action="store_true")
            a = p.parse_args(resto)
            fichas = core.carregar(a.arquivo)
            achados = core.buscar(fichas, a.consulta, _dia(a.dia),
                                  limite=a.limite,
                                  registrar=not a.sem_registrar)
            if not a.sem_registrar and achados:
                core.salvar(fichas, a.arquivo)
            if not achados:
                print("Nenhuma gaveta respondeu a essa consulta.")
            for x in achados:
                print(f"{x['id']}  score {x['score']:.4f}  "
                      f"(relevância {x['relevancia']:.4f} · "
                      f"recência {x['recencia']:.4f} · "
                      f"importância {x['importancia']:.4f})  {x['texto']}")
        elif comando == "consolidar":
            p.add_argument("--limiar", type=float, default=core.LIMIAR_JACCARD)
            p.add_argument("--simular", action="store_true")
            a = p.parse_args(resto)
            fichas = core.carregar(a.arquivo)
            novas, fusoes = core.consolidar(fichas, a.limiar)
            if not fusoes:
                print("Nenhuma quase-duplicada encontrada.")
            for f in fusoes:
                print(f"{f['absorvida']} fundida em {f['mantida']} "
                      f"(Jaccard {f['jaccard']:.4f}); tags "
                      f"{','.join(f['tags'])}; importância {f['importancia']:.2f}")
            if fusoes and not a.simular:
                core.salvar(novas, a.arquivo)
                print(f"Consolidação gravada: {len(fichas)} -> {len(novas)} fichas.")
            elif fusoes:
                print(f"Simulação: {len(fichas)} -> {len(novas)} fichas (nada gravado).")
        elif comando == "esquecer":
            p.add_argument("--dia", type=int, default=None)
            p.add_argument("--remover", action="store_true")
            p.add_argument("--simular", action="store_true")
            a = p.parse_args(resto)
            fichas = core.carregar(a.arquivo)
            novas, relatorio = core.esquecer(fichas, _dia(a.dia),
                                             remover=a.remover)
            if not relatorio:
                print("Nada a esquecer: todas as fichas ainda se seguram.")
            for r in relatorio:
                print(f"{r['id']} {r['acao']}: {r['texto']} — {r['motivo']}")
            if relatorio and not a.simular:
                core.salvar(novas, a.arquivo)
                print(f"Esquecimento gravado: {len(novas)} fichas no arquivo.")
            elif relatorio:
                print("Simulação: nada gravado.")
        elif comando == "grafico":
            p.add_argument("arquivo_svg", nargs="?", default="assets/grafico.svg")
            a = p.parse_args(resto)
            Path(a.arquivo_svg).parent.mkdir(parents=True, exist_ok=True)
            Path(a.arquivo_svg).write_text(core.grafico_svg(), encoding="utf-8")
            print(f"Gráfico gerado em {a.arquivo_svg}")
        elif comando == "serve":
            p.add_argument("--porta", type=int, default=9100)
            a = p.parse_args(resto)
            servir(a.porta)
        else:
            print(f"Comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr)
            return 2
    except (core.ErroMemoria, OSError) as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
