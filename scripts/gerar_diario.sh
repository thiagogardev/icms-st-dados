#!/usr/bin/env bash
# Geração diária dos dados a partir do Confaz, num servidor no Brasil.
#
# Roda no cron (03:15, horário de Brasília) como usuário sem privilégios, com uma chave de
# escrita que só vale para este repositório. Não roda no GitHub Actions porque o Confaz não
# responde às máquinas do GitHub (fora do Brasil): o primeiro pedido fica sem resposta.
#
# Precisa ser diário: a situação de cada item (vigente, futura, revogada), a saída de UF de um
# protocolo e os atos ainda não consolidados (dados/atos_nao_consolidados.csv) mudam sozinhos na
# data de efeito. O catálogo dos protocolos (índices anuais do Confaz) roda só às segundas, ou
# com CATALOGO=1. dados/geracao.json registra a última geração completa; o vigia de rotinas
# confere que ele tem menos de 30 h.
set -euo pipefail

cd "$(dirname "$0")/.."
PY=.venv/bin/python
echo "== $(date -Iseconds) início"

# Uma execução anterior que parou no meio (ex.: o Confaz não respondeu) deixa dados/ pela metade,
# e com arquivo alterado o git pull recusa: a rotina ficaria parada para sempre. Descarta só o que
# está em dados/ (tudo ali é refeito logo abaixo); o código nunca é tocado.
git checkout -q -- dados
git clean -fdq -- dados
git pull -q --rebase
$PY scripts/conv142.py
if [ "${CATALOGO:-0}" = "1" ] || [ "$(date +%u)" = "1" ]; then
  $PY scripts/catalogo_protocolos.py
else
  echo "catálogo só às segundas"
fi
$PY scripts/protocolos.py
# Monta o pacote antes: sem ele os testes de tests/test_pacote.py são pulados, e foi assim que os dados
# errados de 01/01/2027 chegaram ao repositório. Teste que falha para aqui, sem commit nem envio.
$PY scripts/empacotar.py
$PY -m pytest -q

$PY - <<'EOF'
import json, datetime, pathlib
d = {"gerado_em": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
     "resultado": "ok", "onde": "servidor no Brasil (cron diário)"}
for nome in ("conv142", "protocolos"):
    m = json.loads(pathlib.Path(f"dados/{nome}/metadados.json").read_text(encoding="utf-8"))
    d[nome] = {"atos_nao_consolidados": m.get("atos_nao_consolidados", [])}
pathlib.Path("dados/geracao.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
EOF

git add dados
if git diff --cached --quiet; then
  echo "nada mudou"
else
  git commit -q -m "Dados gerados de novo em $(date +%Y-%m-%d) (Confaz)"
  git pull -q --rebase
  git push -q
  echo "enviado: $(git log --oneline -1)"
fi
echo "== $(date -Iseconds) fim ok"
