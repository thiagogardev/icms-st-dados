"""Consultas aos dados do ICMS ST empacotados com a biblioteca.

Os dados vêm do Confaz (Convênio ICMS 142/2018 e protocolos) e das leis estaduais de alíquota
interna, como estão em https://github.com/thiagogardev/icms-st-dados na data da versão do pacote.
Nada aqui acessa a internet.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import re
from dataclasses import asdict, dataclass
from datetime import date
from functools import lru_cache
from importlib import resources
from typing import Iterable, Optional, Union

Data = Union[str, date, None]

__all__ = [
    "ItemConvenio",
    "ItemProtocolo",
    "AliquotaInterna",
    "cests_por_ncm",
    "item_por_cest",
    "historico_cest",
    "protocolos_por_ncm",
    "aliquota_interna",
    "segmentos",
    "sobre",
]


# ---------- Leitura dos arquivos empacotados ----------


def _abrir(nome: str) -> io.TextIOBase:
    base = resources.files("icms_st").joinpath("dados")
    alvo = base.joinpath(nome)
    if alvo.is_file():
        return io.TextIOWrapper(alvo.open("rb"), encoding="utf-8", newline="")
    gz = base.joinpath(nome + ".gz")
    if gz.is_file():
        return io.TextIOWrapper(gzip.open(gz.open("rb")), encoding="utf-8", newline="")
    raise FileNotFoundError(
        f"{nome} não está no pacote. Num clone do repositório, rode antes: python scripts/empacotar.py"
    )


def _linhas(nome: str) -> list[dict[str, str]]:
    with _abrir(nome) as f:
        return list(csv.DictReader(f))


def _ncm(texto: str) -> str:
    """Só os dígitos: '8481.80.99' -> '84818099'."""
    return re.sub(r"\D", "", texto or "")


def _codigos(ncms: str) -> tuple[str, ...]:
    """Códigos da coluna `ncms` (separados por ';'). Códigos parciais valem para todas as subposições.
    Tokens de texto ('Capítulos', 'e') são ignorados; '39,' vira o capítulo '39'."""
    out = []
    for t in (ncms or "").split(";"):
        for parte in t.split():
            d = _ncm(parte)
            if 2 <= len(d) <= 8:
                out.append(d)
    return tuple(dict.fromkeys(out))


def _data(d: Data) -> str:
    if d is None:
        return date.today().isoformat()
    if isinstance(d, date):
        return d.isoformat()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
        raise ValueError(f"data no formato AAAA-MM-DD: {d!r}")
    return d


def _cobre(codigos: Iterable[str], ncm: str) -> Optional[str]:
    """O código mais específico da lista que cobre o NCM (prefixo), ou None."""
    melhor = None
    for c in codigos:
        if ncm.startswith(c) and (melhor is None or len(c) > len(melhor)):
            melhor = c
    return melhor


# ---------- Convênio ICMS 142/2018 ----------


@dataclass(frozen=True)
class ItemConvenio:
    """Uma redação de um item do Convênio ICMS 142/2018 (lista nacional de bens sujeitos à ST)."""

    cest: str
    ncm_sh: str
    descricao: str
    segmento_codigo: str
    segmento: str
    anexo: str
    item: str
    situacao: str
    vigencia_inicio: str
    vigencia_fim: str
    revogado_em: str
    norma_alteradora: str
    codigo_que_cobre: str = ""  # preenchido nas buscas por NCM: o código da norma que alcançou o NCM

    def vigente_em(self, d: Data = None) -> bool:
        dia = _data(d)
        if self.situacao == "sem_efeitos":
            return False
        if self.vigencia_inicio and dia < self.vigencia_inicio:
            return False
        if self.vigencia_fim and dia > self.vigencia_fim:
            return False
        if self.revogado_em and dia >= self.revogado_em:
            return False
        return True

    def para_dict(self) -> dict:
        return asdict(self)


@lru_cache(maxsize=1)
def _convenio() -> tuple[tuple[ItemConvenio, tuple[str, ...]], ...]:
    out = []
    for r in _linhas("conv142_itens_historico.csv"):
        it = ItemConvenio(
            cest=r["cest"],
            ncm_sh=r["ncm_sh"],
            descricao=r["descricao"],
            segmento_codigo=r["segmento_codigo"],
            segmento=r["segmento"],
            anexo=r["anexo"],
            item=r["item"],
            situacao=r["situacao"],
            vigencia_inicio=r["vigencia_inicio"],
            vigencia_fim=r["vigencia_fim"],
            revogado_em=r["revogado_em"],
            norma_alteradora=r["norma_alteradora"],
        )
        out.append((it, _codigos(r["ncms"])))
    return tuple(out)


def cests_por_ncm(ncm: str, data: Data = None) -> list[ItemConvenio]:
    """Itens do Convênio 142 que alcançam o NCM na data (padrão: hoje), do código mais específico ao
    mais geral.

    São candidatos: a descrição faz parte do enquadramento, e o bem só está na ST se corresponder a ela.
    Lista vazia quer dizer que o NCM não aparece na lista nacional naquela data.
    """
    n = _ncm(ncm)
    if len(n) < 2:
        raise ValueError(f"NCM inválido: {ncm!r}")
    dia = _data(data)
    achados = []
    for it, codigos in _convenio():
        c = _cobre(codigos, n)
        if c and it.vigente_em(dia):
            achados.append(ItemConvenio(**{**asdict(it), "codigo_que_cobre": c}))
    return sorted(achados, key=lambda x: (-len(x.codigo_que_cobre), x.cest))


def historico_cest(cest: str) -> list[ItemConvenio]:
    """Todas as redações de um CEST, da mais antiga para a mais nova."""
    alvo = _ncm(cest)
    itens = [it for it, _ in _convenio() if _ncm(it.cest) == alvo]
    return sorted(itens, key=lambda x: (x.vigencia_inicio or "0000", x.vigencia_fim or "9999"))


def item_por_cest(cest: str, data: Data = None) -> Optional[ItemConvenio]:
    """A redação do CEST que vale na data (padrão: hoje), ou None."""
    dia = _data(data)
    vale = [it for it in historico_cest(cest) if it.vigente_em(dia)]
    return vale[-1] if vale else None


@lru_cache(maxsize=1)
def segmentos() -> list[dict[str, str]]:
    """Os segmentos do Anexo I do Convênio 142 (código, nome e anexo)."""
    return _linhas("conv142_segmentos.csv")


# ---------- Protocolos (ST entre estados) ----------


@dataclass(frozen=True)
class ItemProtocolo:
    """Um item de protocolo ICMS que faz o remetente de `origem` reter o ICMS ST para `destino`."""

    origem: str
    destino: str
    protocolo: str
    item: str
    ncm_sh: str
    descricao: str
    mva_original: str
    cests_provaveis: str
    vigencia_inicio: str
    efeito_no_destino: str  # vazio, ou o motivo de o destino não aplicar (ex.: decreto estadual)
    remetente: str  # qualquer | industrial_ou_importador | vazio (conferir no protocolo)
    codigo_que_cobre: str = ""

    def para_dict(self) -> dict:
        return asdict(self)


@lru_cache(maxsize=1)
def _matriz() -> dict[tuple[str, str], tuple[tuple[dict, tuple[str, ...]], ...]]:
    por_par: dict[tuple[str, str], list] = {}
    for r in _linhas("protocolos_matriz_origem_destino.csv"):
        por_par.setdefault((r["origem"], r["destino"]), []).append((r, _codigos(r["ncms"])))
    return {k: tuple(v) for k, v in por_par.items()}


def protocolos_por_ncm(ncm: str, origem: str, destino: str, data: Data = None) -> list[ItemProtocolo]:
    """Itens de protocolo que obrigam o remetente de `origem` a reter o ICMS ST na venda para
    `destino`, para o NCM. Considera o início de vigência; a matriz reflete os protocolos como estão
    na data da versão do pacote (sem histórico de redações).

    Leia `efeito_no_destino`: quando preenchido, o destino tirou o produto da ST por norma própria.
    """
    n = _ncm(ncm)
    o, d = origem.strip().upper(), destino.strip().upper()
    dia = _data(data)
    out = []
    for r, codigos in _matriz().get((o, d), ()):
        c = _cobre(codigos, n)
        if not c or (r["vigencia_inicio"] and dia < r["vigencia_inicio"]):
            continue
        out.append(
            ItemProtocolo(
                origem=o,
                destino=d,
                protocolo=r["protocolo"],
                item=r["item"],
                ncm_sh=r["ncm_sh"],
                descricao=r["descricao"],
                mva_original=r["mva_original"],
                cests_provaveis=r["cests_provaveis"],
                vigencia_inicio=r["vigencia_inicio"],
                efeito_no_destino=r["efeito_no_destino"],
                remetente=r["remetente"],
                codigo_que_cobre=c,
            )
        )
    return sorted(out, key=lambda x: (-len(x.codigo_que_cobre), x.protocolo, x.item))


# ---------- Alíquota interna ----------


@dataclass(frozen=True)
class AliquotaInterna:
    uf: str
    aliquota_interna: float  # alíquota modal, em %
    fcp_geral: float  # adicional de fundo de pobreza que vale para todas as mercadorias, em pontos
    carga_geral: float  # alíquota + FCP geral
    vigencia_desde: str
    base_legal: str
    confianca: str  # alta | media | baixa: o quanto a fonte oficial foi conferida
    observacao: str

    def para_dict(self) -> dict:
        return asdict(self)


@lru_cache(maxsize=1)
def _aliquotas() -> dict[str, AliquotaInterna]:
    num = lambda s: float(s.replace(",", ".")) if s else 0.0  # noqa: E731
    out = {}
    for r in _linhas("estados_aliquotas_internas.csv"):
        out[r["uf"]] = AliquotaInterna(
            uf=r["uf"],
            aliquota_interna=num(r["aliquota_interna"]),
            fcp_geral=num(r["fcp_geral"]),
            carga_geral=num(r["carga_geral"]),
            vigencia_desde=r["vigencia_desde"],
            base_legal=r["base_legal"],
            confianca=r["confianca"],
            observacao=r["observacao"],
        )
    return out


def aliquota_interna(uf: str) -> Optional[AliquotaInterna]:
    """Alíquota modal do ICMS na UF e o FCP geral. Produtos com alíquota própria (combustível, energia,
    bebida, fumo) não estão aqui."""
    return _aliquotas().get(uf.strip().upper())


# ---------- Sobre os dados ----------


@lru_cache(maxsize=1)
def sobre() -> dict:
    """De onde e quando vieram os dados desta versão (fonte, data, hash SHA-256 da página lida)."""
    with _abrir("metadados.json") as f:
        return json.load(f)
