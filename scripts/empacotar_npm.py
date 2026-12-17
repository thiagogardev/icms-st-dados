"""Gera os dados do pacote npm (npm/dados/*.json.gz) e a versão do npm/package.json.

Usa os mesmos arquivos e a mesma leitura de códigos NCM do pacote Python (src/icms_st), para as
duas bibliotecas responderem igual. A versão é a data dos dados no formato semver que o npm exige:
AAAA.MDD.N, por exemplo 2026.1217.0 para 17/12/2026 (N sobe com --pos numa segunda publicação no dia).

    python scripts/empacotar_npm.py
    cd npm && npm test && npm pack
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"
NPM = RAIZ / "npm"
sys.path.insert(0, str(RAIZ / "src"))
from icms_st.consulta import _codigos  # noqa: E402  (mesma leitura dos NCMs nas duas bibliotecas)


def linhas(rel: str) -> list[dict[str, str]]:
    with open(DADOS / rel, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def gravar(nome: str, obj) -> int:
    bruto = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with gzip.GzipFile(NPM / "dados" / nome, "wb", mtime=0) as g:
        g.write(bruto)
    return (NPM / "dados" / nome).stat().st_size


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pos", type=int, default=0)
    args = ap.parse_args()
    (NPM / "dados").mkdir(parents=True, exist_ok=True)

    campos_conv = ["cest", "ncm_sh", "descricao", "segmento_codigo", "segmento", "anexo", "item", "situacao",
                   "vigencia_inicio", "vigencia_fim", "revogado_em", "norma_alteradora"]
    conv = [{**{k: r[k] for k in campos_conv}, "codigos": list(_codigos(r["ncms"]))}
            for r in linhas("conv142/itens_historico.csv")]

    campos_prot = ["protocolo", "item", "ncm_sh", "descricao", "mva_original", "cests_provaveis",
                   "vigencia_inicio", "efeito_no_destino", "remetente"]
    # Colunas + linhas em lista, na ordem do CSV: o gzip aproveita as linhas repetidas vizinhas
    # (a mesma regra para vários pares de estados). O índice por par é montado ao carregar.
    colunas = ["origem", "destino", *campos_prot, "codigos"]
    matriz = {"colunas": colunas, "linhas": [
        [r["origem"], r["destino"], *(r[k] for k in campos_prot), ";".join(_codigos(r["ncms"]))]
        for r in linhas("protocolos/matriz_origem_destino.csv")]}

    campos_aliq = ["uf", "aliquota_interna", "fcp_geral", "carga_geral", "vigencia_desde", "base_legal",
                   "confianca", "observacao"]
    aliq = [{k: r[k] for k in campos_aliq} for r in linhas("estados/aliquotas_internas.csv")]

    c = json.loads((DADOS / "conv142" / "metadados.json").read_text(encoding="utf-8"))
    p = json.loads((DADOS / "protocolos" / "metadados.json").read_text(encoding="utf-8"))
    obtido = c["obtido_em"][:10]
    sobre = {
        "pacote": "icms-st",
        "repositorio": "https://github.com/thiagogardev/icms-st-dados",
        "dados_de": obtido,
        "convenio_142": c,
        "protocolos": p,
        "aviso": "Dados extraídos de fontes oficiais, sem garantia. A descrição faz parte do enquadramento; confira a norma antes de decidir.",
    }

    tam = sum(gravar(n, o) for n, o in [("conv142.json.gz", conv), ("matriz.json.gz", matriz),
                                        ("aliquotas.json.gz", aliq), ("sobre.json.gz", sobre)])

    a, m, d = (int(x) for x in obtido.split("-"))
    versao = f"{a}.{m * 100 + d}.{args.pos}"
    pj = NPM / "package.json"
    pkg = json.loads(pj.read_text(encoding="utf-8"))
    pkg["version"] = versao
    pj.write_text(json.dumps(pkg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"icms-st (npm) {versao}: 4 arquivos de dados, {tam / 1e6:.1f} MB em npm/dados")


if __name__ == "__main__":
    main()
