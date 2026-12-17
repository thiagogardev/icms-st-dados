// icms-st: o Convênio ICMS 142/2018, os protocolos de ST entre estados e as alíquotas internas,
// com a vigência de cada redação, para consultar por NCM ou CEST sem acessar a internet.
// Mesmos dados e mesmas regras do pacote Python icms-st (https://pypi.org/project/icms-st/).

import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";

const cache = new Map();
function carregar(nome) {
  if (!cache.has(nome)) {
    const bruto = readFileSync(new URL(`./dados/${nome}.json.gz`, import.meta.url));
    cache.set(nome, JSON.parse(gunzipSync(bruto).toString("utf8")));
  }
  return cache.get(nome);
}

const soDigitos = (t) => String(t ?? "").replace(/\D/g, "");

function dataISO(d) {
  if (d === undefined || d === null) return new Date().toISOString().slice(0, 10);
  if (d instanceof Date) return d.toISOString().slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) throw new Error(`data no formato AAAA-MM-DD: ${d}`);
  return d;
}

// O código mais específico da lista que cobre o NCM (prefixo), ou null.
function cobre(codigos, ncm) {
  let melhor = null;
  for (const c of codigos) if (ncm.startsWith(c) && (melhor === null || c.length > melhor.length)) melhor = c;
  return melhor;
}

// A matriz vem em colunas + linhas; aqui vira um índice por par "UF-UF".
function matrizPorPar() {
  if (!cache.has("matrizPorPar")) {
    const { colunas, linhas } = carregar("matriz");
    const porPar = new Map();
    for (const l of linhas) {
      const r = Object.fromEntries(colunas.map((c, i) => [c, l[i]]));
      r.codigos = r.codigos ? r.codigos.split(";") : [];
      const k = `${r.origem}-${r.destino}`;
      if (!porPar.has(k)) porPar.set(k, []);
      porPar.get(k).push(r);
    }
    cache.set("matrizPorPar", porPar);
  }
  return cache.get("matrizPorPar");
}

function semCodigos({ codigos, ...resto }) {
  return resto;
}

/** A redação vale na data? */
export function vigenteEm(item, data) {
  const dia = dataISO(data);
  if (item.situacao === "sem_efeitos") return false;
  if (item.vigencia_inicio && dia < item.vigencia_inicio) return false;
  if (item.vigencia_fim && dia > item.vigencia_fim) return false;
  if (item.revogado_em && dia >= item.revogado_em) return false;
  return true;
}

/**
 * Itens do Convênio 142 que alcançam o NCM na data (padrão: hoje), do código mais específico ao mais
 * geral. São candidatos: a descrição faz parte do enquadramento.
 */
export function cestsPorNcm(ncm, data) {
  const n = soDigitos(ncm);
  if (n.length < 2) throw new Error(`NCM inválido: ${ncm}`);
  const dia = dataISO(data);
  const achados = [];
  for (const it of carregar("conv142")) {
    const c = cobre(it.codigos, n);
    if (c && vigenteEm(it, dia)) achados.push({ ...semCodigos(it), codigo_que_cobre: c });
  }
  return achados.sort((a, b) => b.codigo_que_cobre.length - a.codigo_que_cobre.length || a.cest.localeCompare(b.cest));
}

/** Todas as redações de um CEST, da mais antiga para a mais nova. */
export function historicoCest(cest) {
  const alvo = soDigitos(cest);
  return carregar("conv142")
    .filter((it) => soDigitos(it.cest) === alvo)
    .map(semCodigos)
    .sort(
      (a, b) =>
        (a.vigencia_inicio || "0000").localeCompare(b.vigencia_inicio || "0000") ||
        (a.vigencia_fim || "9999").localeCompare(b.vigencia_fim || "9999"),
    );
}

/** A redação do CEST que vale na data (padrão: hoje), ou null. */
export function itemPorCest(cest, data) {
  const dia = dataISO(data);
  const vale = historicoCest(cest).filter((it) => vigenteEm(it, dia));
  return vale.length ? vale[vale.length - 1] : null;
}

/**
 * Itens de protocolo que obrigam o remetente de `origem` a reter o ICMS ST na venda para `destino`.
 * A matriz reflete os protocolos como estão na data da versão (sem histórico de redações).
 * `efeito_no_destino` preenchido: o destino tirou o produto da ST por norma própria.
 */
export function protocolosPorNcm(ncm, origem, destino, data) {
  const n = soDigitos(ncm);
  const o = String(origem).trim().toUpperCase();
  const d = String(destino).trim().toUpperCase();
  const dia = dataISO(data);
  const out = [];
  for (const r of matrizPorPar().get(`${o}-${d}`) ?? []) {
    const c = cobre(r.codigos, n);
    if (!c || (r.vigencia_inicio && dia < r.vigencia_inicio)) continue;
    out.push({ ...semCodigos(r), codigo_que_cobre: c });
  }
  return out.sort(
    (a, b) =>
      b.codigo_que_cobre.length - a.codigo_que_cobre.length ||
      a.protocolo.localeCompare(b.protocolo) ||
      a.item.localeCompare(b.item),
  );
}

/** Alíquota modal do ICMS na UF e o FCP geral, ou null. */
export function aliquotaInterna(uf) {
  const r = carregar("aliquotas").find((x) => x.uf === String(uf).trim().toUpperCase());
  if (!r) return null;
  const num = (s) => (s ? Number(String(s).replace(",", ".")) : 0);
  return {
    ...r,
    aliquota_interna: num(r.aliquota_interna),
    fcp_geral: num(r.fcp_geral),
    carga_geral: num(r.carga_geral),
  };
}

/** De onde e quando vieram os dados desta versão (fonte, data, hash SHA-256 da página lida). */
export function sobre() {
  return carregar("sobre");
}
