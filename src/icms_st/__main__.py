"""Linha de comando: icms-st ncm 40111000 [--data AAAA-MM-DD] [--origem SP --destino MG] [--json]"""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .consulta import aliquota_interna, cests_por_ncm, historico_cest, protocolos_por_ncm, sobre


def _json(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="icms-st", description="ICMS ST por NCM e CEST (Convênio 142/2018 e protocolos).")
    p.add_argument("--version", action="version", version=f"icms-st {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    n = sub.add_parser("ncm", help="CESTs do Convênio 142 e, com --origem e --destino, os protocolos")
    n.add_argument("ncm")
    n.add_argument("--data", help="AAAA-MM-DD (padrão: hoje)")
    n.add_argument("--origem", help="UF do remetente")
    n.add_argument("--destino", help="UF do destinatário")
    n.add_argument("--json", action="store_true")

    c = sub.add_parser("cest", help="todas as redações de um CEST")
    c.add_argument("cest")
    c.add_argument("--json", action="store_true")

    a = sub.add_parser("aliquota", help="alíquota interna modal e FCP geral da UF")
    a.add_argument("uf")
    a.add_argument("--json", action="store_true")

    sub.add_parser("sobre", help="fonte e data dos dados desta versão")

    args = p.parse_args(argv)

    if args.cmd == "ncm":
        itens = cests_por_ncm(args.ncm, args.data)
        prots = []
        if args.origem or args.destino:
            if not (args.origem and args.destino):
                p.error("use --origem e --destino juntos")
            prots = protocolos_por_ncm(args.ncm, args.origem, args.destino, args.data)
        if args.json:
            _json({"convenio_142": [i.para_dict() for i in itens], "protocolos": [x.para_dict() for x in prots]})
            return 0
        if not itens:
            print(f"NCM {args.ncm}: não aparece no Convênio 142 nessa data.")
        for i in itens:
            print(f"CEST {i.cest}  {i.segmento}  (anexo {i.anexo}, item {i.item}, código {i.ncm_sh})")
            print(f"  {i.descricao}")
            if i.vigencia_inicio or i.norma_alteradora:
                print(f"  vigente desde {i.vigencia_inicio or 'a redação original'}{', ' + i.norma_alteradora if i.norma_alteradora else ''}")
        if args.origem:
            print()
            if not prots:
                print(f"{args.origem.upper()} -> {args.destino.upper()}: nenhum protocolo alcança esse NCM.")
            for x in prots:
                aviso = f"  ATENÇÃO: {x.efeito_no_destino}" if x.efeito_no_destino else ""
                mva = f", MVA original {x.mva_original}%" if x.mva_original else ""
                print(f"{x.origem} -> {x.destino}: {x.protocolo}, {x.item}{mva}")
                print(f"  {x.descricao}")
                if aviso:
                    print(aviso)
        if itens:
            print("\nA descrição faz parte do enquadramento: confira se o bem corresponde a ela.")
        return 0

    if args.cmd == "cest":
        hist = historico_cest(args.cest)
        if args.json:
            _json([i.para_dict() for i in hist])
            return 0
        if not hist:
            print(f"CEST {args.cest} não encontrado.")
            return 1
        for i in hist:
            fim = i.vigencia_fim or (f"revogado em {i.revogado_em}" if i.revogado_em else "")
            print(f"{i.situacao:12} {i.vigencia_inicio or 'original':10} a {fim or 'hoje':10}  NCM {i.ncm_sh}  {i.descricao}")
        return 0

    if args.cmd == "aliquota":
        a = aliquota_interna(args.uf)
        if not a:
            print(f"UF {args.uf} não encontrada.")
            return 1
        if args.json:
            _json(a.para_dict())
            return 0
        print(f"{a.uf}: {a.aliquota_interna:g}% + FCP {a.fcp_geral:g} = {a.carga_geral:g}% (desde {a.vigencia_desde or '?'}, confiança {a.confianca})")
        print(f"  {a.base_legal}")
        return 0

    _json(sobre())
    return 0


if __name__ == "__main__":
    sys.exit(main())
