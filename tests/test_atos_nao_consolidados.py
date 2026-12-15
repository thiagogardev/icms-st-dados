"""Atos publicados no DOU que o Confaz ainda não consolidou (dados/atos_nao_consolidados.csv, 15/12/2026)."""

import csv
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import atos_nao_consolidados as a  # noqa: E402
import conv142  # noqa: E402
import protocolos as p  # noqa: E402


def _item(prot, item, inicio=None, fim=None):
    i = p.Item(protocolo=prot, item=item, ncm_sh="1517", descricao="x", mva_original=None, origem="vigente_no_texto",
               vigencia_inicio=inicio, vigencia_fim=fim, sem_efeitos=False, revogado_em=None, norma_alteradora=None,
               nota_alteracao=None, nota_vigencia=None)
    i.calcular_situacao(date(2026, 12, 15))
    return i


def _ato(**k):
    base = {"ato": "Prot. ICMS 153/26", "publicado_dou": "2026-12-03", "efeitos_desde": "2027-02-01",
            "alvo": "Prot. ICMS 45/13", "operacao": "revogar_itens", "detalhe": "3.11;5.7", "resumo": "itens revogados",
            "url": "", "lido_em": "2026-12-15"}
    base.update(k)
    base["efeitos"] = date.fromisoformat(base["efeitos_desde"])
    base["dou"] = date.fromisoformat(base["publicado_dou"])
    base["itens_detalhe"] = [x for x in base["detalhe"].split(";") if x]
    return base


def _res(prot, itens, **cl):
    clausula = {"cests_excluidos": [], "destinos_na_clausula": [], "publicacao": {"notas": []}, "revogado_desde": None}
    clausula.update(cl)
    return {prot: {"itens": itens, "clausula": clausula}}


def test_arquivo_carrega_e_tem_os_seis_atos():
    atos = a.carregar()
    assert {x["ato"] for x in atos} == {"Conv. ICMS 166/26", "Conv. ICMS 164/26", "Prot. ICMS 135/26",
                                       "Prot. ICMS 145/26", "Prot. ICMS 153/26", "Prot. ICMS 156/26"}
    for x in atos:
        assert x["efeitos"] > x["dou"], x["ato"]


def test_citado_na_pagina_pelo_numero_inclusive_em_lista():
    assert a.citado_na_pagina("Prot. ICMS 135/26", "Alterado pelos Prots. ICMS 9/15, 21/15 e 135/26.")
    assert a.citado_na_pagina("Conv. ICMS 166/26", "Nova redação dada ao Anexo XIV pelo Conv. ICMS 166/2026")
    assert not a.citado_na_pagina("Prot. ICMS 135/26", "Alterado pelo Prot. ICMS 1135/26 e pelo 35/26")


def test_revogar_itens_vale_ate_a_vespera_e_mantem_os_outros():
    res = _res("45/13", [_item("45/13", "3.11"), _item("45/13", "5.7"), _item("45/13", "1.1")])
    out = a.aplicar_protocolos(res, [], {"45/13": "texto sem o ato"}, date(2026, 12, 15), [_ato()])
    i311, i57, i11 = res["45/13"]["itens"]
    assert i311.vigencia_fim == date(2027, 1, 31) and i311.revogado_em == date(2027, 2, 1)
    assert i311.situacao == "vigente"  # ainda vale até 31/01/2027
    assert i57.vigencia_fim == date(2027, 1, 31) and i11.vigencia_fim is None
    assert "ainda não consolidado" in res["45/13"]["clausula"]["publicacao"]["notas"][0]
    assert out[0]["situacao"] == "aplicado"
    # depois do efeito o item sai dos vigentes
    i311.calcular_situacao(date(2027, 2, 1))
    assert i311.situacao == "revogada"


def test_ato_ja_consolidado_nao_e_aplicado_de_novo():
    res = _res("45/13", [_item("45/13", "3.11")])
    out = a.aplicar_protocolos(res, [], {"45/13": "Item 3.11 revogado pelo Prot. ICMS 153/26"}, date(2026, 12, 15), [_ato()])
    assert out[0]["situacao"] == "ja_consolidado"
    assert res["45/13"]["itens"][0].vigencia_fim is None


def test_revogar_protocolo_marca_a_data_futura():
    ato = _ato(ato="Prot. ICMS 145/26", alvo="Prot. ICMS 128/10", operacao="revogar_protocolo", detalhe="")
    res = _res("128/10", [_item("128/10", "1")])
    a.aplicar_protocolos(res, [], {}, date(2026, 12, 15), [ato])
    cl = res["128/10"]["clausula"]
    assert cl["revogado_desde"] == date(2027, 2, 1) and cl["revogado_por"] == "Prot. ICMS 145/26"
    assert res["128/10"]["itens"][0].situacao == "vigente"


def test_excluir_signatario_e_cests_so_na_data_de_efeito():
    sai_sp = _ato(ato="Prot. ICMS 135/26", alvo="Prot. ICMS 60/11", operacao="excluir_signatario", detalhe="SP")
    cests = _ato(ato="Prot. ICMS 156/26", alvo="Prot. ICMS 15/07", operacao="excluir_cests", detalhe="21.051.01",
                 efeitos_desde="2027-01-01")
    for ref, sp_fica, cest_fora in ((date(2026, 12, 15), True, False), (date(2027, 2, 1), False, True)):
        conf = [{"protocolo": "60/11", "signatarios": ["AP", "PA", "SP"], "destinos_de_sp": ["AP", "PA"]},
                {"protocolo": "15/07", "signatarios": ["AL", "MS", "SP"], "destinos_de_sp": [], "destinos": ["AL", "MS"]}]
        res = {**_res("60/11", []), **_res("15/07", [])}
        out = a.aplicar_protocolos(res, conf, {}, ref, [sai_sp, cests])
        assert ("SP" in conf[0]["signatarios"]) is sp_fica
        assert (conf[0]["destinos_de_sp"] == []) is not sp_fica
        assert ("21.051.01" in res["15/07"]["clausula"]["cests_excluidos"]) is cest_fora
        assert len(res["60/11"]["clausula"]["publicacao"]["notas"]) == 1  # a nota aparece antes e depois
        assert {o["situacao"] for o in out} == ({"aguardando_efeito"} if sp_fica else {"aplicado"})


def test_alvo_fora_dos_dados_fica_registrado():
    ato = _ato(ato="Prot. ICMS 1/26", alvo="Prot. ICMS 999/99")
    out = a.aplicar_protocolos({}, [], {}, date(2026, 12, 15), [ato])
    assert out == [{"ato": "Prot. ICMS 1/26", "alvo": "Prot. ICMS 999/99", "situacao": "alvo_fora_dos_dados"}]


def test_conv166_troca_o_anexo_xiv_em_2027():
    def red(cest, item):
        r = conv142.Redacao(anexo="XIV", anexo_num=14, segmento_codigo="13", segmento="Medicamentos", item=item, cest=cest,
                            ncm_sh="3003 3004", descricao="antiga", origem="vigente_no_texto", vigencia_inicio=None,
                            vigencia_fim=None, sem_efeitos=False, revogado_em=None, norma_alteradora=None,
                            nota_alteracao=None, nota_vigencia=None)
        r.calcular_situacao(date(2026, 12, 15))
        return r
    dados = {"redacoes": [red("13.001.00", "1.0"), red("13.001.01", "1.1")]}
    ato = [x for x in a.carregar() if x["ato"] == "Conv. ICMS 166/26"]
    out = a.aplicar_conv142(dados, "página sem o ato", date(2026, 12, 15), ato)
    assert out[0]["itens_novos"] == 18
    antigas = [r for r in dados["redacoes"] if r.descricao == "antiga"]
    assert all(r.vigencia_fim == date(2026, 12, 31) and r.situacao == "vigente" for r in antigas)
    novas = [r for r in dados["redacoes"] if r.origem == "ato_nao_consolidado"]
    assert len(novas) == 18 and all(r.situacao == "futura" and r.vigencia_inicio == date(2027, 1, 1) for r in novas)
    assert "13.001.01" not in {r.cest for r in novas}


def test_lista_do_anexo_xiv_bate_com_o_texto_do_conv166():
    with (RAIZ / "dados" / "conv142" / "atos" / "conv166_26_anexo_xiv.csv").open(encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    assert [r["cest"] for r in linhas][:5] == ["13.001.00", "13.002.00", "13.003.00", "13.004.00", "13.005.00"]
    assert len(linhas) == 18 and linhas[-1]["cest"] == "13.016.00"
    assert all(r["cest"].startswith("13.") for r in linhas)


def test_dados_publicados_trazem_o_anexo_xiv_novo_como_futuro():
    with (RAIZ / "dados" / "conv142" / "itens_historico.csv").open(encoding="utf-8") as f:
        xiv = [r for r in csv.DictReader(f) if r["anexo"] == "XIV"]
    futuras = [r for r in xiv if r["origem"] == "ato_nao_consolidado"]
    if futuras:  # some quando o Confaz consolidar o Conv. 166/26 na página do 142
        assert len(futuras) == 18 and {r["vigencia_inicio"] for r in futuras} == {"2027-01-01"}
