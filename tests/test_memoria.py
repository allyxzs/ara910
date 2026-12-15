import copy
import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stdout
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from memoria import cli, core
from memoria.server import fazer_handler


class TestNucleo(unittest.TestCase):
    def test_termos_sem_acento_e_sem_vazias(self):
        self.assertEqual(core.termos("Café da manhã!"), {"cafe", "manha"})
        self.assertEqual(core.normalizar("Açúcar"), "acucar")

    def test_validacao(self):
        with self.assertRaises(core.ErroMemoria):
            core.validar_memoria({"texto": "  "})
        with self.assertRaises(core.ErroMemoria):
            core.validar_memoria({"texto": "x", "importancia": 1.5})
        with self.assertRaises(core.ErroMemoria):
            core.validar_memoria({"texto": "x", "criado_dia": 10,
                                  "ultimo_acesso_dia": 5})

    def test_recencia_decaimento(self):
        m = core.memorias_demo()[0]  # ultimo acesso dia 98
        self.assertAlmostEqual(core.recencia(m, 98), 1.0)
        self.assertAlmostEqual(core.recencia(m, 100), 0.9355, places=4)
        self.assertAlmostEqual(core.recencia(m, 128), 0.3679, places=4)

    def test_busca_demo_scores_exatos(self):
        achados = core.buscar(core.memorias_demo(), "café manhã", 100)
        self.assertEqual([a["id"] for a in achados], ["m01", "m02", "m05"])
        self.assertEqual([a["score"] for a in achados],
                         [0.9639, 0.9262, 0.6266])
        self.assertEqual(achados[2]["relevancia"], 0.5)

    def test_busca_sem_acento_e_por_etiqueta(self):
        achados = core.buscar(core.memorias_demo(), "cafe", 100)
        self.assertEqual([a["id"] for a in achados], ["m01", "m02"])
        por_tag = core.buscar(core.memorias_demo(), "contrato", 100)
        self.assertEqual(por_tag[0]["id"], "m08")
        self.assertEqual(por_tag[0]["relevancia"], 1.0)

    def test_busca_registra_acesso(self):
        fichas = core.memorias_demo()
        core.buscar(fichas, "café manhã", 100, registrar=True)
        m01 = next(m for m in fichas if m["id"] == "m01")
        self.assertEqual((m01["acessos"], m01["ultimo_acesso_dia"]), (6, 100))
        m03 = next(m for m in fichas if m["id"] == "m03")
        self.assertEqual(m03["acessos"], 12)  # não achada: intacta

    def test_busca_consulta_vazia_e_limite(self):
        with self.assertRaises(core.ErroMemoria):
            core.buscar(core.memorias_demo(), "de da", 100)
        achados = core.buscar(core.memorias_demo(), "café manhã", 100, limite=1)
        self.assertEqual(len(achados), 1)

    def test_consolidacao_demo(self):
        fichas, fusoes = core.consolidar(core.memorias_demo())
        self.assertEqual(len(fichas), 9)
        self.assertEqual(len(fusoes), 1)
        f = fusoes[0]
        self.assertEqual((f["mantida"], f["absorvida"], f["jaccard"]),
                         ("m01", "m02", 0.875))
        m01 = next(m for m in fichas if m["id"] == "m01")
        self.assertEqual(m01["tags"], ["cafe", "manha", "rotina"])
        self.assertEqual(m01["importancia"], 0.90)
        self.assertEqual(m01["acessos"], 8)
        self.assertEqual(m01["criado_dia"], 90)
        self.assertIn("cedo", m01["texto"])  # texto mais longo guardado

    def test_consolidacao_limiar_alto_nao_funde(self):
        fichas, fusoes = core.consolidar(core.memorias_demo(), limiar=0.95)
        self.assertEqual((len(fichas), fusoes), (10, []))
        with self.assertRaises(core.ErroMemoria):
            core.consolidar(core.memorias_demo(), limiar=0)

    def test_esquecimento_demo(self):
        fichas, relatorio = core.esquecer(core.memorias_demo(), 100)
        self.assertEqual([r["id"] for r in relatorio], ["m06", "m07"])
        self.assertEqual([r["retencao"] for r in relatorio], [0.0786, 0.1528])
        self.assertTrue(all(r["acao"] == "arquivada" for r in relatorio))
        arquivadas = [m["id"] for m in fichas if m["arquivada"]]
        self.assertEqual(arquivadas, ["m06", "m07"])
        # importante e velha (m08) e recente e boba (m09) ficam
        self.assertNotIn("m08", arquivadas)
        self.assertNotIn("m09", arquivadas)

    def test_esquecimento_remover(self):
        fichas, relatorio = core.esquecer(core.memorias_demo(), 100,
                                          remover=True)
        self.assertEqual(len(fichas), 8)
        self.assertTrue(all(r["acao"] == "removida" for r in relatorio))

    def test_demo_deterministica_e_completa(self):
        d1, d2 = core.demo(), core.demo()
        self.assertEqual(d1, d2)
        self.assertEqual(d1["memorias_iniciais"], 10)
        self.assertEqual(d1["consolidacao"]["restantes"], 9)
        self.assertEqual(d1["esquecimento"]["ativas"], 7)
        self.assertEqual(d1["esquecimento"]["arquivadas"], 2)
        self.assertEqual(d1["esquecimento"]["total"], 9)

    def test_grafico_deterministico(self):
        svg = core.grafico_svg()
        self.assertEqual(svg, core.grafico_svg())
        self.assertIn("0.9639", svg)
        self.assertIn("m01", svg)
        raiz = Path(__file__).resolve().parent.parent
        self.assertEqual(svg, (raiz / "assets" / "grafico.svg")
                         .read_text(encoding="utf-8"))

    def test_exemplo_igual_a_demo(self):
        raiz = Path(__file__).resolve().parent.parent
        fichas = core.carregar(str(raiz / "exemplo" / "memorias.json"))
        self.assertEqual(fichas, core.memorias_demo())

    def test_arquivo_roundtrip_e_adicionar(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = str(Path(tmp) / "memorias.json")
            fichas = core.carregar(caminho)  # não existe: vazio
            self.assertEqual(fichas, [])
            nova = core.adicionar(fichas, "Comprar café em grãos",
                                  tags=["Casa", "café"], importancia=0.4,
                                  dia=100)
            self.assertEqual(nova["id"], "m01")
            self.assertEqual(nova["tags"], ["cafe", "casa"])
            core.salvar(fichas, caminho)
            self.assertEqual(core.carregar(caminho), fichas)


class TestCLI(unittest.TestCase):
    def rodar(self, *args):
        saida = io.StringIO()
        with redirect_stdout(saida):
            codigo = cli.main(list(args))
        return codigo, saida.getvalue()

    def test_help_e_version(self):
        codigo, saida = self.rodar("--help")
        self.assertEqual(codigo, 0)
        self.assertIn("consolidar", saida)
        codigo, saida = self.rodar("--version")
        self.assertIn("1.0.0", saida)
        self.assertEqual(self.rodar("inexistente")[0], 2)

    def test_demo_cli(self):
        codigo, saida = self.rodar("demo")
        self.assertEqual(codigo, 0)
        dados = json.loads(saida)
        self.assertEqual(dados["busca"][0]["score"], 0.9639)

    def test_fluxo_completo_em_arquivo(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = str(Path(tmp) / "m.json")
            codigo, saida = self.rodar(
                "adicionar", "O usuário prefere café sem açúcar de manhã",
                "--tags", "cafe,rotina", "--importancia", "0.9",
                "--dia", "90", "--arquivo", arq)
            self.assertEqual(codigo, 0)
            self.assertIn("m01", saida)
            self.rodar("adicionar",
                       "O usuário prefere café sem açúcar de manhã cedo",
                       "--tags", "cafe", "--importancia", "0.7",
                       "--dia", "92", "--arquivo", arq)
            codigo, saida = self.rodar("listar", "--dia", "100",
                                       "--arquivo", arq)
            self.assertIn("m02", saida)
            codigo, saida = self.rodar("buscar", "café manhã", "--dia", "100",
                                       "--arquivo", arq)
            self.assertIn("score", saida)
            codigo, saida = self.rodar("consolidar", "--simular",
                                       "--arquivo", arq)
            self.assertIn("fundida", saida)
            self.assertEqual(len(core.carregar(arq)), 2)  # simulação não grava
            codigo, saida = self.rodar("consolidar", "--arquivo", arq)
            self.assertEqual(len(core.carregar(arq)), 1)
            codigo, saida = self.rodar("esquecer", "--dia", "100",
                                       "--arquivo", arq)
            self.assertIn("Nada a esquecer", saida)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), fazer_handler())
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever,
                                   daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def pedir(self, caminho, corpo=None, metodo=None):
        dados = None
        cabecalhos = {}
        if corpo is not None:
            dados = json.dumps(corpo).encode("utf-8")
            cabecalhos["Content-Type"] = "application/json"
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{caminho}", data=dados,
            headers=cabecalhos, method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8")

    def test_health_e_ui(self):
        codigo, corpo = self.pedir("/api/health")
        self.assertEqual(codigo, 200)
        self.assertTrue(json.loads(corpo)["ok"])
        codigo, corpo = self.pedir("/")
        self.assertEqual(codigo, 200)
        self.assertIn("Memória Longa", corpo)
        self.assertIn("gaveta", corpo.lower())

    def test_demo_e_memorias(self):
        codigo, corpo = self.pedir("/api/demo")
        self.assertEqual(json.loads(corpo)["busca"][0]["id"], "m01")
        codigo, corpo = self.pedir("/api/memorias?dia=100")
        dados = json.loads(corpo)
        self.assertGreaterEqual(len(dados["memorias"]), 8)
        self.assertIn("retencao", dados["memorias"][0])

    def test_buscar_adicionar_consolidar_esquecer(self):
        codigo, corpo = self.pedir("/api/buscar",
                                   {"consulta": "café manhã", "dia": 100})
        dados = json.loads(corpo)
        self.assertEqual([r["id"] for r in dados["resultados"]],
                         ["m01", "m02", "m05"])
        codigo, corpo = self.pedir(
            "/api/adicionar",
            {"texto": "Guardar a chave reserva com a vizinha",
             "tags": "casa", "importancia": 0.8, "dia": 100})
        self.assertEqual(json.loads(corpo)["memoria"]["id"], "m11")
        codigo, corpo = self.pedir("/api/consolidar", {})
        self.assertEqual(len(json.loads(corpo)["fusoes"]), 1)
        codigo, corpo = self.pedir("/api/esquecer", {"dia": 100})
        dados = json.loads(corpo)
        self.assertEqual([e["id"] for e in dados["esquecidas"]],
                         ["m06", "m07"])

    def test_erros(self):
        self.assertEqual(self.pedir("/nada")[0], 404)
        self.assertEqual(self.pedir("/api/buscar",
                                    {"consulta": "de da"})[0], 400)
        self.assertEqual(self.pedir("/api/adicionar",
                                    {"texto": ""})[0], 400)
        self.assertEqual(self.pedir("/api/health", metodo="PUT")[0], 405)


if __name__ == "__main__":
    unittest.main()
