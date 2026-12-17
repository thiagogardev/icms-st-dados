// Mesmos casos de tests/test_pacote.py, para o pacote npm responder igual ao Python.
// Precisa de `python scripts/empacotar_npm.py` antes.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { aliquotaInterna, cestsPorNcm, historicoCest, itemPorCest, protocolosPorNcm, sobre, vigenteEm } from "./index.js";

const DIA = "2026-12-17";
const cests = (ncm, data = DIA) => cestsPorNcm(ncm, data).map((i) => i.cest);

test("NCM completo vem antes do código parcial", () => {
  const r = cestsPorNcm("4011.10.00", DIA);
  assert.equal(r[0].cest, "16.001.00");
  assert.equal(r[0].codigo_que_cobre, "40111000");
  for (let i = 1; i < r.length; i++) assert.ok(r[i - 1].codigo_que_cobre.length >= r[i].codigo_que_cobre.length);
});

test("posição de 4 dígitos alcança as subposições", () => assert.ok(cests("39174090").includes("01.002.00")));

test("NCM fora da lista e entradas inválidas", () => {
  assert.deepEqual(cests("99999999"), []);
  assert.throws(() => cestsPorNcm("x"));
  assert.throws(() => cestsPorNcm("40111000", "17/12/2026"));
});

test("Conv. ICMS 166/26: Anexo XIV novo a partir de 2027", () => {
  assert.ok(cests("30049099").includes("13.001.01"));
  const depois = cests("30049099", "2027-01-02");
  assert.ok(!depois.includes("13.001.01") && depois.includes("13.001.00"));
  assert.equal(itemPorCest("13.001.00", "2027-01-02").norma_alteradora, "Conv. ICMS 166/26");
});

test("histórico em ordem e revogado não vale na revogação", () => {
  const h = historicoCest("13.001.00");
  const ini = h.map((x) => x.vigencia_inicio || "0000");
  assert.deepEqual(ini, [...ini].sort());
  for (const cest of ["01.001.00", "13.001.00"]) for (const i of historicoCest(cest)) if (i.revogado_em) assert.ok(!vigenteEm(i, i.revogado_em));
});

test("protocolos entre estados", () => {
  assert.ok(protocolosPorNcm("32149000", "sp", "es", DIA).some((x) => x.protocolo === "Prot. ICMS 20/13" && x.mva_original === "37"));
  const mgsp = protocolosPorNcm("39174090", "MG", "SP", DIA);
  assert.ok(mgsp.length && mgsp.every((x) => x.efeito_no_destino));
});

test("alíquota interna e sobre", () => {
  assert.equal(aliquotaInterna("sp").aliquota_interna, 18);
  assert.equal(aliquotaInterna("XX"), null);
  assert.ok(sobre().convenio_142.sha256_pagina);
});

test("linha de comando --json", () => {
  const saida = execFileSync(process.execPath, [fileURLToPath(new URL("./cli.js", import.meta.url)), "ncm", "40111000", "--data", DIA, "--origem", "SP", "--destino", "ES", "--json"]);
  const r = JSON.parse(saida.toString());
  assert.equal(r.convenio_142[0].cest, "16.001.00");
  assert.ok(Array.isArray(r.protocolos));
});
