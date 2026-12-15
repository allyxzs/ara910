# ARA 910 — Memória Longa

![Demonstração do Memória Longa](assets/demo.gif)

<img src="assets/logo.svg" width="96" align="left" alt="Logo do ARA 910">

**Cada lembrança na sua gaveta, com etiqueta.**

Memória persistente e seletiva para agentes, guardada num arquivo JSON
**na sua máquina**: cada memória é uma ficha com texto, etiquetas (tags),
importância declarada (0–1), dia lógico de criação e de último acesso e
número de acessos. A busca ranqueia as fichas, a consolidação funde
quase-duplicadas e o esquecimento seletivo arquiva o que já não se segura —
sempre relatando o quê e por quê.

> **Honestidade primeiro: isto é uma heurística local e transparente, um
> modelo de brinquedo.** Não há IA, não há embeddings, não há nuvem nem
> rede externa. O "entendimento" é comparação de termos (sem acento, sem
> palavras vazias) combinada com recência e importância declarada, com os
> pesos escritos abaixo. Nada sai da sua máquina.

![Interface do Memória Longa](assets/print.png)

## Como o score funciona

```
score = 0,55 · relevância + 0,25 · recência + 0,20 · importância
```

- **Relevância** — fração dos termos da consulta presentes no texto ou nas
  etiquetas da ficha (comparação sem acento/caixa: `cafe` acha `café`).
- **Recência** — `exp(−idade/30)`, onde idade é o dia lógico atual menos o
  dia do último acesso. Buscar registra o acesso e renova a recência.
- **Importância** — o valor 0–1 declarado ao guardar a ficha.

**Consolidação:** fichas ativas com similaridade de Jaccard dos termos
≥ 0,70 são fundidas deterministicamente: sobrevive a de maior importância,
o texto guardado é o mais longo, as etiquetas se unem, os acessos somam.

**Esquecimento seletivo:** arquiva (ou remove, com `--remover`) fichas com
30+ dias sem acesso, importância < 0,35 e retenção
(`0,6·importância + 0,4·recência`) < 0,30. Ficha importante **nunca** é
esquecida só por idade — e cada esquecimento vem com o motivo por escrito.

## Exemplos reais (demo offline, valores conferidos)

A demo usa um conjunto fixo de **10 memórias** e dia lógico **100** (não
depende da data do clone). Busca por **“café manhã”**:

| Ficha | Relevância | Recência | Importância | Score |
|---|---|---|---|---|
| `m01` café sem açúcar pela manhã | 1,0000 | 0,9355 | 0,9000 | **0,9639** |
| `m02` café sem açúcar de manhã cedo | 1,0000 | 0,9048 | 0,7500 | **0,9262** |
| `m05` reunião às sextas de manhã | 0,5000 | 0,8465 | 0,7000 | **0,6266** |

- **Consolidação:** `m02` é fundida em `m01` (Jaccard **0,8750**); ficam
  as etiquetas `cafe, manha, rotina`, importância **0,90** e **8** acessos.
  Restam **9** fichas.
- **Esquecimento (dia 100):** `m06` arquivada (92 dias sem acesso,
  importância 0,10, retenção **0,0786**) e `m07` arquivada (75 dias,
  importância 0,20, retenção **0,1528**). O contrato de aluguel `m08`,
  mesmo sem acesso há 70 dias, fica: importância 0,92 não se esquece.
  Resultado: **7 ativas, 2 arquivadas, 9 no total**.

![Gráfico dos componentes do score](assets/grafico.svg)

O gráfico é gerado pelo próprio código (`./bin/ara910 grafico`) e é
determinístico byte a byte.

## Como rodar

Só Python 3.10+ da biblioteca padrão — nenhuma dependência.

```bash
./bin/ara910 demo                                   # demonstração offline
./bin/ara910 adicionar "Prefere café sem açúcar" --tags cafe,rotina --importancia 0.9
./bin/ara910 listar                                 # fichas ativas (com retenção)
./bin/ara910 listar --todas                         # inclui arquivadas
./bin/ara910 buscar "café manhã"                    # busca ranqueada
./bin/ara910 consolidar                             # funde quase-duplicadas
./bin/ara910 consolidar --simular                   # só mostra, não grava
./bin/ara910 esquecer                               # arquiva o que não se segura
./bin/ara910 esquecer --remover                     # apaga em vez de arquivar
./bin/ara910 grafico                                # gera assets/grafico.svg
./bin/ara910 serve                                  # http://127.0.0.1:9100
./bin/ara910 --help                                 # ajuda completa
./bin/ara910 --version
```

As memórias moram em `~/.ara910-memorias.json`; mude com `--arquivo CAMINHO`
ou a variável `ARA910_ARQUIVO`. `--dia N` fixa o dia lógico (sem ele, usa o
ordinal da data de hoje). Para experimentar sem tocar no seu arquivo, use o
conjunto da demo: `--arquivo exemplo/memorias.json --dia 100`.

## Interface web

Em `http://127.0.0.1:9100` (só localhost) fica o gaveteiro de madeira:
placa de latão, gavetas com etiqueta de papel e puxador de latão — uma por
ficha, com importância, retenção e acessos. A consulta vai numa tira de
papel pregada sobre as gavetas; as fichas encontradas aparecem na gaveta
aberta, com a barra dos componentes do score. Dá para guardar ficha nova,
consolidar e esquecer pelos botões de latão (estado em memória do processo,
começando pelo conjunto da demo).

## API JSON

| Rota | O que faz |
|---|---|
| `GET /api/health` | saúde do agente |
| `GET /api/demo` | demo offline determinística |
| `GET /api/memorias?dia=100` | fichas do processo, com retenção |
| `POST /api/buscar` `{"consulta": "café manhã", "dia": 100}` | busca ranqueada com componentes |
| `POST /api/adicionar` `{"texto": "…", "tags": "casa", "importancia": 0.8, "dia": 100}` | guarda ficha nova |
| `POST /api/consolidar` `{"limiar": 0.7}` | funde quase-duplicadas e relata |
| `POST /api/esquecer` `{"dia": 100, "remover": false}` | esquecimento seletivo com motivos |

Respostas 200/400/404/405 conforme o caso.

## Testes

```bash
make test   # ou: python3 -m unittest discover -s tests -v
make check  # testes + demo + gráfico conferido byte a byte
```

22 testes, todos offline: termos sem acento, validação, decaimento da
recência, scores exatos da demo, busca por etiqueta, registro de acesso,
consolidação (Jaccard, etiquetas, acessos), esquecimento (arquivar e
remover, ficha importante preservada), demo e gráfico determinísticos,
exemplo igual à demo, arquivo JSON em pasta temporária, CLI completa e o
servidor HTTP real (health, UI, rotas do domínio, 400/404/405). O CI roda
em ubuntu-24.04 com Python 3.12 e confere o `grafico.svg` byte a byte.

## Estrutura

```
bin/ara910               lançador executável
src/memoria/
  core.py                fichas, score, consolidação, esquecimento, demo, gráfico
  server.py              HTTP só em 127.0.0.1:9100
  web.py                 o gaveteiro de madeira (HTML/CSS/JS à mão)
  cli.py                 demo/listar/adicionar/buscar/consolidar/esquecer/grafico/serve
exemplo/memorias.json    as 10 fichas da demo, para experimentar
tests/                   testes offline
tools/make_assets.py     gera print.png e demo.gif da saída real
assets/                  logo, demo.gif, print.png, grafico.svg
```

## Privacidade e limitações honestas

- **Local e privado:** nenhum dado sai da máquina; o servidor escuta só em
  `127.0.0.1:9100` e a CLI só lê/escreve o JSON local indicado.
- É uma heurística de termos, não compreensão: sinônimos não se encontram
  (“automóvel” não acha “carro”), e a importância é a que você declarou.
- O esquecimento é uma regra explícita e auditável, não um julgamento do
  que importa para você — use `--simular` antes de gravar, e `--remover`
  só quando tiver certeza.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
