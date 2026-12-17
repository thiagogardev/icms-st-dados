"""Testes do pacote Python icms-st (src/icms_st). Precisam de `python scripts/empacotar.py` antes,
para os dados estarem dentro do pacote. Os casos vêm do texto do Convênio 142/2018 e dos protocolos."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

try:
    import icms_st
    from icms_st.__main__ import main
    icms_st.sobre()
except (ImportError, FileNotFoundError):  # pacote não montado: os testes dos dados seguem rodando
    pytest.skip("rode antes: python scripts/empacotar.py", allow_module_level=True)

DIA = "2026-12-17"


def cests(ncm, data=DIA):
    return [i.cest for i in icms_st.cests_por_ncm(ncm, data=data)]


def test_ncm_completo_vem_antes_do_codigo_parcial():
    # Pneus: 4011.10.00 tem item próprio (16.001.00) e a posição 4011 cobre os demais.
    r = icms_st.cests_por_ncm("4011.10.00", data=DIA)
    assert r[0].cest == "16.001.00" and r[0].codigo_que_cobre == "40111000"
    assert all(len(a.codigo_que_cobre) >= len(b.codigo_que_cobre) for a, b in zip(r, r[1:]))


def test_posicao_de_4_digitos_alcanca_as_subposicoes():
    assert "01.002.00" in cests("39174090")  # autopeças: tubos de plástico, posição 3917


def test_ncm_fora_da_lista():
    assert cests("99999999") == []


def test_ncm_invalido():
    with pytest.raises(ValueError):
        icms_st.cests_por_ncm("x")
    with pytest.raises(ValueError):
        icms_st.cests_por_ncm("40111000", data="17/12/2026")


def test_vigencia_futura_conv_166_26_medicamentos():
    # Conv. ICMS 166/26: nova redação do Anexo XIV a partir de 01/01/2027, sem as listas positiva,
    # negativa e neutra (13.001.01, 13.001.02).
    hoje = cests("30049099", DIA)
    depois = cests("30049099", "2027-01-02")
    assert "13.001.01" in hoje and "13.001.01" not in depois
    assert "13.001.00" in depois
    assert icms_st.item_por_cest("13.001.00", "2027-01-02").norma_alteradora == "Conv. ICMS 166/26"


def test_historico_de_cest_tem_redacoes_em_ordem():
    for cest in {i.cest for i in icms_st.cests_por_ncm("30049099", DIA)}:
        h = icms_st.historico_cest(cest)
        inicios = [x.vigencia_inicio or "0000" for x in h]
        assert inicios == sorted(inicios)


def test_item_revogado_nao_vale_depois_da_revogacao():
    revogados = [i for i, _ in icms_st.consulta._convenio() if i.revogado_em]
    assert revogados
    for i in revogados:
        assert not i.vigente_em(i.revogado_em)


def test_protocolo_entre_estados():
    # Prot. ICMS 20/13 (SP -> ES, material de construção): argamassa com MVA de 37%.
    r = icms_st.protocolos_por_ncm("32149000", "sp", "es", data=DIA)
    assert any(x.protocolo == "Prot. ICMS 20/13" and x.mva_original == "37" for x in r)


def test_protocolo_com_destino_que_nao_aplica_avisa():
    r = icms_st.protocolos_por_ncm("39174090", "MG", "SP", data=DIA)
    assert r and all(x.efeito_no_destino for x in r)


def test_aliquota_interna():
    sp = icms_st.aliquota_interna("sp")
    assert sp.aliquota_interna == 18.0 and sp.carga_geral >= sp.aliquota_interna
    assert icms_st.aliquota_interna("XX") is None
    assert len(icms_st.consulta._aliquotas()) == 27


def test_sobre_e_versao_batem():
    s = icms_st.sobre()
    a, m, d = (int(x) for x in s["dados_de"].split("-"))
    assert icms_st.__version__.startswith(f"{a}.{m}.{d}")
    assert s["convenio_142"]["sha256_pagina"]


def test_linha_de_comando_json(capsys):
    assert main(["ncm", "40111000", "--data", DIA, "--origem", "SP", "--destino", "ES", "--json"]) == 0
    saida = json.loads(capsys.readouterr().out)
    assert saida["convenio_142"][0]["cest"] == "16.001.00"
    assert isinstance(saida["protocolos"], list)
