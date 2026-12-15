import copy
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import core
from .web import PAGINA

LIMITE_BYTES = 64 * 1024


def fazer_handler():
    """Estado em memória do processo: começa com o conjunto da demo."""
    estado = {"memorias": core.memorias_demo()}
    trava = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def _json(self, codigo, obj):
            self._enviar(codigo, json.dumps(obj, ensure_ascii=False))

        def _erro(self, codigo, msg):
            self._json(codigo, {"erro": msg})

        def _listagem(self, dia):
            return {"dia_logico": dia, "memorias": [
                {**copy.deepcopy(m), "retencao": core.retencao(m, dia)}
                for m in sorted(estado["memorias"], key=lambda x: x["id"])]}

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            try:
                if u.path == "/":
                    self._enviar(200, PAGINA, "text/html; charset=utf-8")
                elif u.path == "/api/health":
                    self._json(200, {"ok": True,
                                     "agente": "ARA 910 Memória Longa"})
                elif u.path == "/api/demo":
                    self._json(200, core.demo())
                elif u.path == "/api/memorias":
                    dia = int(q.get("dia", [core.DIA_DEMO])[0])
                    with trava:
                        self._json(200, self._listagem(dia))
                else:
                    self._erro(404, "rota não encontrada")
            except (ValueError, core.ErroMemoria) as e:
                self._erro(400, str(e))

        def do_POST(self):
            u = urlparse(self.path)
            if u.path not in ("/api/buscar", "/api/adicionar",
                              "/api/consolidar", "/api/esquecer"):
                return self._erro(404, "rota não encontrada")
            try:
                tamanho = int(self.headers.get("Content-Length") or 0)
                if tamanho > LIMITE_BYTES:
                    raise core.ErroMemoria("corpo grande demais")
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
                if not isinstance(corpo, dict):
                    raise core.ErroMemoria("corpo precisa ser um objeto JSON")
                with trava:
                    if u.path == "/api/buscar":
                        dia = int(corpo.get("dia", core.DIA_DEMO))
                        achados = core.buscar(
                            estado["memorias"], corpo.get("consulta", ""), dia,
                            limite=int(corpo.get("limite", 10)),
                            registrar=bool(corpo.get("registrar", True)))
                        self._json(200, {"consulta": corpo.get("consulta", ""),
                                         "dia_logico": dia,
                                         "resultados": achados})
                    elif u.path == "/api/adicionar":
                        tags = corpo.get("tags") or []
                        if isinstance(tags, str):
                            tags = [t for t in tags.split(",") if t.strip()]
                        nova = core.adicionar(
                            estado["memorias"], corpo.get("texto", ""),
                            tags=tags,
                            importancia=float(corpo.get("importancia", 0.5)),
                            dia=int(corpo.get("dia", core.DIA_DEMO)))
                        self._json(200, {"memoria": copy.deepcopy(nova)})
                    elif u.path == "/api/consolidar":
                        novas, fusoes = core.consolidar(
                            estado["memorias"],
                            float(corpo.get("limiar", core.LIMIAR_JACCARD)))
                        estado["memorias"] = novas
                        self._json(200, {"fusoes": fusoes,
                                         **self._listagem(core.DIA_DEMO)})
                    else:  # /api/esquecer
                        dia = int(corpo.get("dia", core.DIA_DEMO))
                        novas, relatorio = core.esquecer(
                            estado["memorias"], dia,
                            remover=bool(corpo.get("remover", False)))
                        estado["memorias"] = novas
                        self._json(200, {"esquecidas": relatorio,
                                         **self._listagem(dia)})
            except (ValueError, core.ErroMemoria) as e:
                self._erro(400, str(e))

        def do_PUT(self):
            self._erro(405, "método não permitido")

        do_DELETE = do_PUT
        do_PATCH = do_PUT

    return Handler


def servir(porta=9100):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), fazer_handler())
    print(f"ARA 910 Memória Longa em http://127.0.0.1:{porta} (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
