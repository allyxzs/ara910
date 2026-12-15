"""Interface-objeto: gaveteiro de madeira com etiquetas de papel.

HTML/CSS/JS inline, sem CDN nem fonte externa. As gavetas são as fichas
de memória servidas pela API local; a gaveta aberta embaixo mostra as
fichas encontradas, com os componentes do score.
"""

PAGINA = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 910 — Memória Longa</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 28px 14px 44px;
    font-family: Georgia, "Times New Roman", serif; color: #3d2712;
    background:
      repeating-linear-gradient(90deg, rgba(0,0,0,.16) 0 2px, transparent 2px 118px),
      linear-gradient(180deg, #4b3620 0, #3a2a18 100%);
    background-color: #3a2a18;
  }
  .gaveteiro {
    max-width: 980px; margin: 0 auto; position: relative;
    padding: 0 26px 26px; border-radius: 6px;
    background:
      repeating-linear-gradient(93deg, rgba(60,35,10,.13) 0 3px, transparent 3px 26px),
      linear-gradient(180deg, #8a5a2b, #74491f 55%, #5f3a17);
    box-shadow: 0 26px 50px rgba(0,0,0,.55), inset 0 0 0 3px #4a2c0e,
                inset 0 0 60px rgba(40,20,0,.45);
  }
  .cornija {
    margin: 0 -26px 18px; padding: 20px 26px 16px; text-align: center;
    background: linear-gradient(180deg, #6e451d, #54330f);
    border-bottom: 5px solid #3c2308; border-radius: 6px 6px 0 0;
    box-shadow: inset 0 -8px 14px rgba(0,0,0,.35);
  }
  .placa {
    display: inline-block; padding: 10px 34px 12px; border-radius: 4px;
    background: linear-gradient(180deg, #e8c96a, #c9a227 45%, #a37f16);
    box-shadow: inset 0 0 0 2px #7a5c0d, inset 0 1px 0 #fff3c4,
                0 3px 6px rgba(0,0,0,.45);
    color: #4a3503;
  }
  .placa h1 { margin: 0; font-size: 27px; letter-spacing: .14em;
              font-variant: small-caps; }
  .placa p { margin: 3px 0 0; font-style: italic; font-size: 14px; }
  .parafuso { display: inline-block; width: 9px; height: 9px; border-radius: 50%;
    background: radial-gradient(circle at 35% 35%, #ffeeb0, #8a6a10);
    vertical-align: middle; margin: 0 14px; }
  .honestidade {
    max-width: 760px; margin: 0 auto 16px; padding: 8px 16px;
    background: #f3e7c8; color: #5d431f; font-size: 13.5px; text-align: center;
    transform: rotate(-.4deg); box-shadow: 0 3px 7px rgba(0,0,0,.4);
  }
  /* tira de papel da consulta, pregada sobre as gavetas */
  .consulta {
    display: flex; flex-wrap: wrap; gap: 10px; align-items: end;
    background: linear-gradient(180deg, #fdf6df, #f3e7c8);
    padding: 14px 18px 12px; margin-bottom: 18px; transform: rotate(.25deg);
    box-shadow: 0 5px 10px rgba(0,0,0,.42);
    background-image: repeating-linear-gradient(180deg, transparent 0 25px, rgba(122,90,51,.22) 25px 26px),
      linear-gradient(180deg, #fdf6df, #f3e7c8);
  }
  .consulta label { font-size: 12px; letter-spacing: .12em; text-transform: uppercase;
                    color: #7a5a33; display: block; margin-bottom: 3px; }
  .consulta input[type=text] { width: 300px; }
  input, select {
    font-family: "Courier New", monospace; font-size: 16px; color: #3d2712;
    background: transparent; border: none; border-bottom: 2px dotted #8a5a2b;
    padding: 3px 4px; outline: none;
  }
  input[type=number] { width: 76px; }
  button {
    font-family: Georgia, serif; font-variant: small-caps; letter-spacing: .08em;
    cursor: pointer; border-radius: 3px; padding: 8px 18px; font-size: 15px;
    color: #4a3503; border: 1px solid #7a5c0d;
    background: linear-gradient(180deg, #ecd27c, #c9a227 55%, #a37f16);
    box-shadow: inset 0 1px 0 #fff3c4, 0 3px 5px rgba(0,0,0,.4);
  }
  button:active { transform: translateY(2px); box-shadow: 0 1px 2px rgba(0,0,0,.4); }
  /* as gavetas */
  .gavetas { display: grid; grid-template-columns: repeat(auto-fill, minmax(196px, 1fr));
             gap: 14px; }
  .gaveta {
    position: relative; min-height: 128px; padding: 14px 14px 12px;
    cursor: pointer; border-radius: 3px; text-align: center;
    background:
      repeating-linear-gradient(91deg, rgba(60,35,10,.14) 0 2px, transparent 2px 22px),
      linear-gradient(180deg, #96632f, #7c4f20 60%, #6b421a);
    box-shadow: inset 0 0 0 2px #4a2c0e, inset 0 0 0 7px rgba(255,220,160,.10),
                inset 0 -12px 16px rgba(0,0,0,.30), 0 4px 8px rgba(0,0,0,.4);
    transition: transform .16s ease;
  }
  .gaveta:hover { transform: translateY(3px); }
  .gaveta.arquivada { filter: grayscale(.65) brightness(.72); }
  .moldura-etiqueta {
    display: inline-block; padding: 4px; border-radius: 2px; min-width: 128px;
    background: linear-gradient(180deg, #d9b84a, #a37f16);
    box-shadow: inset 0 0 0 1px #6e5208, 0 2px 3px rgba(0,0,0,.45);
  }
  .etiqueta {
    background: #fdf6df; padding: 5px 10px 6px; color: #4a2f16;
    font-family: "Courier New", monospace; line-height: 1.25;
  }
  .etiqueta b { font-size: 16px; letter-spacing: .1em; }
  .etiqueta span { display: block; font-size: 11.5px; color: #7a5a33; }
  .puxador {
    width: 74px; height: 20px; margin: 14px auto 2px;
    border-radius: 4px 4px 16px 16px;
    background: linear-gradient(180deg, #f0d67e, #c9a227 45%, #7a5c0d);
    box-shadow: inset 0 2px 2px #fff3c4, inset 0 -5px 6px rgba(60,40,0,.55),
                0 4px 5px rgba(0,0,0,.5);
  }
  .gaveta .meta { font-size: 12px; color: #f0dcae; margin-top: 7px;
                  text-shadow: 0 1px 2px rgba(0,0,0,.6); }
  /* gaveta aberta: bandeja com as fichas achadas */
  .bandeja {
    margin-top: 22px; padding: 16px 18px 18px; border-radius: 3px;
    background: linear-gradient(180deg, #5f3a17, #4a2c0e);
    box-shadow: inset 0 14px 22px rgba(0,0,0,.55), inset 0 0 0 2px #33200a;
  }
  .bandeja h2 { margin: 0 0 12px; color: #f0dcae; font-size: 17px;
                font-variant: small-caps; letter-spacing: .14em; font-weight: normal; }
  .ficha {
    background: #fdf6df; margin: 0 0 12px; padding: 12px 16px 12px 34px;
    position: relative; box-shadow: 0 4px 8px rgba(0,0,0,.45);
    background-image: repeating-linear-gradient(180deg, transparent 0 23px, rgba(90,120,180,.30) 23px 24px);
    font-family: "Courier New", monospace; font-size: 15px; line-height: 24px;
  }
  .ficha::before { content: ""; position: absolute; left: 24px; top: 0; bottom: 0;
                   border-left: 2px solid rgba(190,80,80,.55); }
  .ficha .cab { color: #7a5a33; font-size: 12.5px; letter-spacing: .08em; }
  .ficha .score { float: right; font-size: 19px; font-weight: bold; color: #8a5a2b; }
  .barra { display: flex; height: 11px; margin-top: 7px; background: #e4d5ae;
           box-shadow: inset 0 1px 3px rgba(0,0,0,.35); }
  .barra i { display: block; height: 100%; }
  .legenda { font-size: 12px; color: #7a5a33; margin-top: 4px; }
  .vazio { color: #d9c48f; font-style: italic; margin: 4px 2px; }
  /* ficha nova + manutenção, embaixo do gaveteiro */
  .balcao { display: flex; flex-wrap: wrap; gap: 18px; margin-top: 22px; }
  .ficha-nova {
    flex: 1 1 430px; background: #fdf6df; padding: 14px 18px 16px 34px; position: relative;
    box-shadow: 0 6px 12px rgba(0,0,0,.45); transform: rotate(-.3deg);
    background-image: repeating-linear-gradient(180deg, transparent 0 23px, rgba(90,120,180,.30) 23px 24px);
  }
  .ficha-nova::before { content: ""; position: absolute; left: 24px; top: 0; bottom: 0;
                        border-left: 2px solid rgba(190,80,80,.55); }
  .ficha-nova h2, .manutencao h2 { margin: 0 0 10px; font-size: 16px;
    font-variant: small-caps; letter-spacing: .12em; color: #6b421a; }
  .ficha-nova label { font-size: 12px; text-transform: uppercase; letter-spacing: .1em;
                      color: #7a5a33; display: block; margin: 8px 0 2px; }
  .ficha-nova input[type=text] { width: 100%; }
  .linha { display: flex; gap: 16px; flex-wrap: wrap; align-items: end; }
  .manutencao {
    flex: 1 1 260px; padding: 14px 18px; color: #f0dcae;
    background: linear-gradient(180deg, #6e451d, #54330f); border-radius: 3px;
    box-shadow: inset 0 0 0 2px #3c2308, 0 5px 10px rgba(0,0,0,.4);
  }
  .manutencao h2 { color: #f0dcae; }
  .manutencao p { font-size: 13.5px; line-height: 1.45; }
  .manutencao button { display: block; width: 100%; margin: 9px 0; }
  .relatorio {
    margin-top: 18px; background: #f3e7c8; padding: 12px 18px; display: none;
    font-family: "Courier New", monospace; font-size: 13.5px; line-height: 1.55;
    box-shadow: 0 4px 9px rgba(0,0,0,.42); white-space: pre-wrap;
  }
  footer { text-align: center; color: #c9b183; font-size: 13px; margin-top: 20px;
           font-style: italic; }
</style>
</head>
<body>
<div class="gaveteiro">
  <div class="cornija">
    <div class="placa">
      <h1><span class="parafuso"></span>ARA 910 · Memória Longa<span class="parafuso"></span></h1>
      <p>cada lembrança na sua gaveta, com etiqueta</p>
    </div>
  </div>
  <p class="honestidade">Heurística local e transparente — modelo de brinquedo:
  sem IA, sem embeddings, sem nuvem. Score = 0,55·relevância + 0,25·recência
  + 0,20·importância. Tudo fica nesta máquina (127.0.0.1:9100).</p>

  <form class="consulta" id="form-busca">
    <div><label for="consulta">Consultar as gavetas</label>
      <input type="text" id="consulta" value="café manhã"></div>
    <div><label for="dia">Dia lógico</label>
      <input type="number" id="dia" value="100" min="0"></div>
    <button type="submit">Abrir gavetas</button>
  </form>

  <div class="gavetas" id="gavetas"></div>

  <div class="bandeja">
    <h2>Gaveta aberta — fichas encontradas</h2>
    <div id="fichas"><p class="vazio">Consulte acima, ou clique numa gaveta para ler a ficha.</p></div>
  </div>

  <div class="balcao">
    <form class="ficha-nova" id="form-nova">
      <h2>Ficha nova</h2>
      <label for="novo-texto">Lembrança</label>
      <input type="text" id="novo-texto" placeholder="o que guardar?">
      <div class="linha">
        <div><label for="novas-tags">Etiquetas (vírgula)</label>
          <input type="text" id="novas-tags" placeholder="casa, familia"></div>
        <div><label for="nova-imp">Importância 0–1</label>
          <input type="number" id="nova-imp" value="0.5" min="0" max="1" step="0.05"></div>
        <button type="submit">Guardar na gaveta</button>
      </div>
    </form>
    <div class="manutencao">
      <h2>Manutenção do arquivo</h2>
      <p>Consolidar funde fichas quase-duplicadas (Jaccard ≥ 0,70).
      Esquecer arquiva fichas há 30+ dias sem acesso, com importância
      &lt; 0,35 e retenção &lt; 0,30 — ficha importante não se esquece.</p>
      <button id="btn-consolidar" type="button">Consolidar duplicadas</button>
      <button id="btn-esquecer" type="button">Esquecer seletivamente</button>
    </div>
  </div>
  <div class="relatorio" id="relatorio"></div>
</div>
<footer>ARA 910 Memória Longa · arquivo local e privado · nenhuma lembrança sai da máquina</footer>

<script>
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c =>
  ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let memorias = [];

function relatar(texto) {
  const r = $("relatorio");
  r.style.display = "block";
  r.textContent = texto;
}

function desenharGavetas() {
  $("gavetas").innerHTML = memorias.map(m => `
    <div class="gaveta ${m.arquivada ? "arquivada" : ""}" data-id="${esc(m.id)}"
         title="clique para ler a ficha">
      <span class="moldura-etiqueta"><span class="etiqueta">
        <b>${esc(m.id)}</b>
        <span>${esc(m.tags.join(" · ") || "sem etiqueta")}</span>
      </span></span>
      <div class="puxador"></div>
      <div class="meta">importância ${m.importancia.toFixed(2)} ·
        retenção ${m.retencao.toFixed(4)} · ${m.acessos} acessos
        ${m.arquivada ? "· ARQUIVADA" : ""}</div>
    </div>`).join("");
  document.querySelectorAll(".gaveta").forEach(g =>
    g.addEventListener("click", () => {
      const m = memorias.find(x => x.id === g.dataset.id);
      if (m) mostrarFichas([m], false);
    }));
}

function mostrarFichas(lista, comScore) {
  if (!lista.length) {
    $("fichas").innerHTML = '<p class="vazio">Nenhuma gaveta respondeu a essa consulta.</p>';
    return;
  }
  $("fichas").innerHTML = lista.map(m => `
    <div class="ficha">
      ${comScore ? `<span class="score">${m.score.toFixed(4)}</span>` : ""}
      <div class="cab">${esc(m.id)} · etiquetas: ${esc(m.tags.join(", ") || "—")} ·
        criada dia ${m.criado_dia} · último acesso dia ${m.ultimo_acesso_dia} ·
        ${m.acessos} acessos${m.arquivada ? " · ARQUIVADA" : ""}</div>
      <div>${esc(m.texto)}</div>
      ${comScore ? `
      <div class="barra">
        <i style="width:${(55 * m.relevancia).toFixed(2)}%;background:#8a5a2b"></i>
        <i style="width:${(25 * m.recencia).toFixed(2)}%;background:#c9a227"></i>
        <i style="width:${(20 * m.importancia).toFixed(2)}%;background:#5d7a4a"></i>
      </div>
      <div class="legenda">relevância ${m.relevancia.toFixed(4)} ×0,55 ·
        recência ${m.recencia.toFixed(4)} ×0,25 ·
        importância ${m.importancia.toFixed(4)} ×0,20</div>` : ""}
    </div>`).join("");
}

async function carregar() {
  const dia = $("dia").value || 100;
  const r = await fetch("/api/memorias?dia=" + encodeURIComponent(dia));
  const dados = await r.json();
  memorias = dados.memorias || [];
  desenharGavetas();
}

$("form-busca").addEventListener("submit", async ev => {
  ev.preventDefault();
  const r = await fetch("/api/buscar", {method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({consulta: $("consulta").value,
                          dia: Number($("dia").value || 100)})});
  const dados = await r.json();
  if (!r.ok) { relatar("Erro: " + (dados.erro || r.status)); return; }
  mostrarFichas(dados.resultados, true);
  relatar("Consulta “" + dados.consulta + "” no dia lógico " + dados.dia_logico +
          ": " + dados.resultados.length + " ficha(s). A busca registrou o acesso" +
          " (a recência se renova).");
  carregar();
});

$("form-nova").addEventListener("submit", async ev => {
  ev.preventDefault();
  const r = await fetch("/api/adicionar", {method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({texto: $("novo-texto").value,
                          tags: $("novas-tags").value,
                          importancia: Number($("nova-imp").value),
                          dia: Number($("dia").value || 100)})});
  const dados = await r.json();
  if (!r.ok) { relatar("Erro: " + (dados.erro || r.status)); return; }
  relatar("Guardada na gaveta " + dados.memoria.id + ": " + dados.memoria.texto);
  $("novo-texto").value = ""; $("novas-tags").value = "";
  carregar();
});

$("btn-consolidar").addEventListener("click", async () => {
  const r = await fetch("/api/consolidar", {method: "POST",
    headers: {"Content-Type": "application/json"}, body: "{}"});
  const dados = await r.json();
  memorias = dados.memorias || memorias;
  desenharGavetas();
  relatar(dados.fusoes.length
    ? dados.fusoes.map(f => f.absorvida + " fundida em " + f.mantida +
        " (Jaccard " + f.jaccard.toFixed(4) + "); etiquetas " +
        f.tags.join(", ") + "; importância " + f.importancia.toFixed(2)).join("\\n")
    : "Nenhuma quase-duplicada encontrada.");
});

$("btn-esquecer").addEventListener("click", async () => {
  const r = await fetch("/api/esquecer", {method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({dia: Number($("dia").value || 100)})});
  const dados = await r.json();
  memorias = dados.memorias || memorias;
  desenharGavetas();
  relatar(dados.esquecidas.length
    ? dados.esquecidas.map(e => e.id + " " + e.acao + ": " + e.texto +
        " — " + e.motivo).join("\\n")
    : "Nada a esquecer: todas as fichas ainda se seguram.");
});

carregar();
</script>
</body>
</html>
"""
