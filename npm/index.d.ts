/** Data no formato AAAA-MM-DD ou Date. Sem data: hoje. */
export type Data = string | Date | undefined;

/** Uma redação de um item do Convênio ICMS 142/2018. */
export interface ItemConvenio {
  cest: string;
  ncm_sh: string;
  descricao: string;
  segmento_codigo: string;
  segmento: string;
  anexo: string;
  item: string;
  /** vigente | futura | anterior | revogada | sem_efeitos, na data em que os dados foram gerados */
  situacao: string;
  vigencia_inicio: string;
  vigencia_fim: string;
  revogado_em: string;
  norma_alteradora: string;
  /** Nas buscas por NCM: o código da norma que alcançou o NCM. */
  codigo_que_cobre?: string;
}

/** Um item de protocolo ICMS que faz o remetente de `origem` reter o ICMS ST para `destino`. */
export interface ItemProtocolo {
  origem: string;
  destino: string;
  protocolo: string;
  item: string;
  ncm_sh: string;
  descricao: string;
  mva_original: string;
  cests_provaveis: string;
  vigencia_inicio: string;
  /** Vazio, ou o motivo de o destino não aplicar (ex.: decreto estadual). */
  efeito_no_destino: string;
  /** qualquer | industrial_ou_importador | vazio (conferir no protocolo) */
  remetente: string;
  codigo_que_cobre: string;
}

export interface AliquotaInterna {
  uf: string;
  /** Alíquota modal, em %. */
  aliquota_interna: number;
  /** Adicional de fundo de pobreza para todas as mercadorias, em pontos. */
  fcp_geral: number;
  carga_geral: number;
  vigencia_desde: string;
  base_legal: string;
  /** alta | media | baixa */
  confianca: string;
  observacao: string;
}

export function vigenteEm(item: ItemConvenio, data?: Data): boolean;
export function cestsPorNcm(ncm: string, data?: Data): ItemConvenio[];
export function historicoCest(cest: string): ItemConvenio[];
export function itemPorCest(cest: string, data?: Data): ItemConvenio | null;
export function protocolosPorNcm(ncm: string, origem: string, destino: string, data?: Data): ItemProtocolo[];
export function aliquotaInterna(uf: string): AliquotaInterna | null;
export function sobre(): Record<string, unknown> & { dados_de: string };
