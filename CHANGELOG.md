# Changelog

## 1.0.0 — 2026-12-15

- Primeira versão do ARA 910 Memória Longa: memórias locais persistidas em
  JSON (texto, etiquetas, importância 0–1, dias lógicos, acessos), busca por
  termos com score transparente (0,55·relevância + 0,25·recência com
  decaimento exp(−idade/30) + 0,20·importância), consolidação determinística
  de quase-duplicadas por Jaccard e esquecimento seletivo com relatório do
  quê e por quê.
- Interface de gaveteiro de madeira com etiquetas em 127.0.0.1:9100; CLI
  completa (listar/adicionar/buscar/consolidar/esquecer); demo 100% offline
  e determinística com dias lógicos fixos. Heurística local rotulada: sem
  IA, sem embeddings, sem nuvem.
