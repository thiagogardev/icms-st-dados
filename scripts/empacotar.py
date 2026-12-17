"""Copia os dados de dados/ para dentro do pacote Python (src/icms_st/dados) e grava a versão.

A versão é a data em que os dados do Confaz foram lidos (AAAA.M.D, por exemplo 2026.12.17), então
cada versão publicada no PyPI é uma fotografia da norma naquele dia. Rode antes de gerar o pacote:

    python scripts/empacotar.py
    python -m build

Com --pos N, a versão ganha o sufixo .postN (segunda publicação no mesmo dia, sem mudança nos dados).
"""

from __future__ import annotations

import argparse
import gzip
import json
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"
DESTINO = RAIZ / "src" / "icms_st" / "dados"

# origem em dados/ -> nome dentro do pacote (os grandes vão comprimidos)
ARQUIVOS = {
    "conv142/itens_historico.csv": "conv142_itens_historico.csv",
    "conv142/segmentos.csv": "conv142_segmentos.csv",
    "protocolos/matriz_origem_destino.csv": "protocolos_matriz_origem_destino.csv.gz",
    "protocolos/protocolos.csv": "protocolos_protocolos.csv",
    "estados/aliquotas_internas.csv": "estados_aliquotas_internas.csv",
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pos", type=int, default=0)
    args = ap.parse_args()

    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    DESTINO.mkdir(parents=True)
    for origem, nome in ARQUIVOS.items():
        src = DADOS / origem
        if nome.endswith(".gz"):
            with open(src, "rb") as f, gzip.GzipFile(DESTINO / nome, "wb", mtime=0) as g:
                shutil.copyfileobj(f, g)
        else:
            shutil.copyfile(src, DESTINO / nome)

    conv = json.loads((DADOS / "conv142" / "metadados.json").read_text(encoding="utf-8"))
    prot = json.loads((DADOS / "protocolos" / "metadados.json").read_text(encoding="utf-8"))
    obtido = conv["obtido_em"][:10]
    meta = {
        "pacote": "icms-st",
        "repositorio": "https://github.com/thiagogardev/icms-st-dados",
        "dados_de": obtido,
        "convenio_142": conv,
        "protocolos": prot,
        "aviso": "Dados extraídos de fontes oficiais, sem garantia. A descrição faz parte do enquadramento; confira a norma antes de decidir.",
    }
    (DESTINO / "metadados.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (DESTINO / "__init__.py").write_text("", encoding="utf-8")

    a, m, d = (int(x) for x in obtido.split("-"))
    versao = f"{a}.{m}.{d}" + (f".post{args.pos}" if args.pos else "")
    (RAIZ / "src" / "icms_st" / "_versao.py").write_text(
        f'"""Gerado por scripts/empacotar.py: a data dos dados do Confaz."""\n\n__version__ = "{versao}"\n',
        encoding="utf-8",
    )
    tamanho = sum(p.stat().st_size for p in DESTINO.iterdir()) / 1e6
    print(f"icms-st {versao}: {len(ARQUIVOS)} arquivos de dados, {tamanho:.1f} MB em {DESTINO.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
