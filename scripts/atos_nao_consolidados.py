"""Atos do Confaz já publicados no DOU que a página consolidada ainda não incorporou.

O Confaz leva semanas para levar um convênio ou protocolo novo ao texto consolidado do ato que ele
altera, e os geradores deste repositório leem só o consolidado. Para não ficar sem a mudança até lá,
dados/atos_nao_consolidados.csv registra, à mão e com o texto oficial lido, cada ato novo com a data
de efeito, e os geradores aplicam:

    nova_redacao_anexo   Convênio 142: as redações abertas do anexo terminam na véspera do efeito e
                         entram os itens do arquivo indicado em "detalhe", desde a data de efeito;
    revogar_protocolo    protocolo inteiro revogado a partir da data de efeito;
    revogar_itens        itens do protocolo ("detalhe": 3.11;5.7) revogados a partir da data de efeito;
    excluir_signatario   UF ("detalhe") sai do protocolo; aplicado quando a data de efeito chega;
    excluir_cests        CESTs ("detalhe") saem da lista do protocolo; aplicado quando a data chega;
    sem_efeito_nos_dados só registro (o ato mexe em algo que estes dados não cobrem).

Quando a página do ato alterado passa a citar o ato novo, ele é dado como consolidado e não é
aplicado de novo (a leitura normal da página já traz a mudança). Todo ato vira uma nota no protocolo,
para a tela mostrar a mudança antes de ela valer. Por isso a geração precisa rodar todo dia: o que
depende da data (saída de UF, CESTs excluídos, situação dos itens) muda sozinho na data de efeito.
"""

from __future__ import annotations

import csv
import re
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = RAIZ / "dados" / "atos_nao_consolidados.csv"
OPERACOES = {"nova_redacao_anexo", "revogar_protocolo", "revogar_itens", "excluir_signatario", "excluir_cests",
             "sem_efeito_nos_dados"}


def carregar(caminho: Path | None = None) -> list[dict]:
    caminho = caminho or ARQUIVO
    if not caminho.exists():
        return []
    with caminho.open(encoding="utf-8", newline="") as f:
        atos = list(csv.DictReader(f))
    for a in atos:
        if a["operacao"] not in OPERACOES:
            raise SystemExit(f"{caminho.name}: operação desconhecida {a['operacao']!r} ({a['ato']})")
        a["efeitos"] = date.fromisoformat(a["efeitos_desde"])
        a["dou"] = date.fromisoformat(a["publicado_dou"])
        a["itens_detalhe"] = [x.strip() for x in a["detalhe"].split(";") if x.strip()]
    return atos


def numero(ato: str) -> str:
    """'Prot. ICMS 135/26' -> '135/26'."""
    m = re.search(r"(\d+)\s*/\s*(\d{2,4})", ato)
    return f"{int(m.group(1))}/{m.group(2)[-2:]}" if m else ato


def citado_na_pagina(ato: str, texto: str) -> bool:
    """A página consolidada já cita o ato (nota "Alterado pelo Prot. ICMS 135/26", "Redação dada pelo
    Conv. ICMS 166/26" etc.)?"""
    n, a = numero(ato).split("/")
    # Só o número: a página também cita em lista ("Alterado pelos Prots. ICMS 9/15, 21/15 e 135/26").
    return re.search(rf"(?<![\d/]){n}\s*/\s*(?:20)?{a}\b", texto) is not None


def _br(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def nota(a: dict) -> str:
    return (f"{a['ato']} (DOU {_br(a['dou'])}), ainda não consolidado no Confaz: {a['resumo']}, "
            f"com efeitos a partir de {_br(a['efeitos'])}")


def aplicar_protocolos(resultados: dict, protocolos: list[dict], textos: dict[str, str], ref: date,
                       atos: list[dict] | None = None) -> list[dict]:
    """Aplica os atos aos resultados de scripts/protocolos.py (chave: '60/11'). `protocolos` é a lista
    configurada (signatários e destinos). Devolve o que foi aplicado, para os metadados."""
    atos = carregar() if atos is None else atos
    conf = {p["protocolo"]: p for p in protocolos}
    aplicados = []
    for a in atos:
        if not a["alvo"].startswith("Prot."):
            continue
        prot = numero(a["alvo"])
        if prot not in resultados:
            aplicados.append({"ato": a["ato"], "alvo": a["alvo"], "situacao": "alvo_fora_dos_dados"})
            continue
        if citado_na_pagina(a["ato"], textos.get(prot, "")):
            aplicados.append({"ato": a["ato"], "alvo": a["alvo"], "situacao": "ja_consolidado"})
            continue
        r = resultados[prot]
        cl = r["clausula"]
        cl.setdefault("publicacao", {}).setdefault("notas", []).append(nota(a))
        ef, vale = a["efeitos"], a["efeitos"] <= ref
        op = a["operacao"]
        if op == "revogar_protocolo":
            if not cl.get("revogado_desde"):
                cl["revogado_desde"], cl["revogado_por"] = ef, a["ato"]
            _encerrar(r["itens"], lambda i: True, a, ref)
        elif op == "revogar_itens":
            alvo = set(a["itens_detalhe"])
            _encerrar(r["itens"], lambda i: i.item in alvo, a, ref)
        elif op == "excluir_cests" and vale:
            for c in a["itens_detalhe"]:
                if c not in cl["cests_excluidos"]:
                    cl["cests_excluidos"].append(c)
        elif op == "excluir_signatario" and vale:
            p = conf[prot]
            fora = set(a["itens_detalhe"])
            p["signatarios"] = [u for u in p["signatarios"] if u not in fora]
            p["destinos_de_sp"] = [] if "SP" in fora else [u for u in p["destinos_de_sp"] if u not in fora]
            if p.get("destinos"):
                p["destinos"] = [u for u in p["destinos"] if u not in fora]
            if cl.get("destinos_na_clausula"):
                cl["destinos_na_clausula"] = [u for u in cl["destinos_na_clausula"] if u not in fora]
        aplicados.append({"ato": a["ato"], "alvo": a["alvo"], "operacao": op, "efeitos_desde": a["efeitos_desde"],
                          "situacao": "aplicado" if vale or op in ("revogar_protocolo", "revogar_itens") else "aguardando_efeito"})
    return aplicados


def _encerrar(itens, filtro, a: dict, ref: date) -> None:
    ef = a["efeitos"]
    for i in itens:
        if not filtro(i) or i.sem_efeitos:
            continue
        if i.vigencia_inicio and i.vigencia_inicio >= ef:
            continue
        if i.vigencia_fim is None or i.vigencia_fim >= ef:
            i.vigencia_fim = ef - timedelta(days=1)
            i.revogado_em = ef
            i.norma_alteradora = i.norma_alteradora or a["ato"]
            i.nota_vigencia = nota(a)
            i.calcular_situacao(ref)


def aplicar_conv142(dados: dict, texto_pagina: str, ref: date, atos: list[dict] | None = None) -> list[dict]:
    """Aplica os atos ao resultado de scripts/conv142.py (lista dados['redacoes'])."""
    from conv142 import Redacao

    atos = carregar() if atos is None else atos
    aplicados = []
    for a in atos:
        if not a["alvo"].startswith("Conv. ICMS 142/18") or a["operacao"] != "nova_redacao_anexo":
            continue
        if citado_na_pagina(a["ato"], texto_pagina):
            aplicados.append({"ato": a["ato"], "alvo": a["alvo"], "situacao": "ja_consolidado"})
            continue
        anexo = a["alvo"].rsplit(" ", 1)[-1]
        ef = a["efeitos"]
        do_anexo = [r for r in dados["redacoes"] if r.anexo == anexo]
        if not do_anexo:
            raise SystemExit(f"{a['ato']}: Anexo {anexo} não encontrado na página do Convênio 142")
        modelo = do_anexo[0]
        for r in do_anexo:
            if r.sem_efeitos or (r.vigencia_inicio and r.vigencia_inicio >= ef):
                continue
            if r.vigencia_fim is None or r.vigencia_fim >= ef:
                r.vigencia_fim = ef - timedelta(days=1)
                r.nota_vigencia = f"Anexo {anexo} com nova redação: {nota(a)}"
                r.calcular_situacao(ref)
        with (RAIZ / a["detalhe"]).open(encoding="utf-8", newline="") as f:
            novos = list(csv.DictReader(f))
        for n in novos:
            r = Redacao(anexo=anexo, anexo_num=modelo.anexo_num, segmento_codigo=modelo.segmento_codigo,
                        segmento=modelo.segmento, item=n["item"], cest=n["cest"], ncm_sh=n["ncm_sh"],
                        descricao=n["descricao"], origem="ato_nao_consolidado", vigencia_inicio=ef, vigencia_fim=None,
                        sem_efeitos=False, revogado_em=None, norma_alteradora=a["ato"], nota_alteracao=None,
                        nota_vigencia=nota(a))
            r.calcular_situacao(ref)
            dados["redacoes"].append(r)
        aplicados.append({"ato": a["ato"], "alvo": a["alvo"], "operacao": a["operacao"],
                          "efeitos_desde": a["efeitos_desde"], "itens_novos": len(novos), "situacao": "aplicado"})
    return aplicados
