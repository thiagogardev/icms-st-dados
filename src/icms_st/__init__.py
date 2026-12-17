"""icms-st: o Convênio ICMS 142/2018, os protocolos de ST entre estados e as alíquotas internas,
com a vigência de cada redação, para consultar por NCM ou CEST sem acessar a internet.

    >>> import icms_st
    >>> icms_st.cests_por_ncm("40111000", data="2026-12-17")[0].cest
    '16.001.00'
"""

from ._versao import __version__
from .consulta import (
    AliquotaInterna,
    ItemConvenio,
    ItemProtocolo,
    aliquota_interna,
    cests_por_ncm,
    historico_cest,
    item_por_cest,
    protocolos_por_ncm,
    segmentos,
    sobre,
)

__all__ = [
    "__version__",
    "AliquotaInterna",
    "ItemConvenio",
    "ItemProtocolo",
    "aliquota_interna",
    "cests_por_ncm",
    "historico_cest",
    "item_por_cest",
    "protocolos_por_ncm",
    "segmentos",
    "sobre",
]
