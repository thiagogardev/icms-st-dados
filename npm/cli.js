#!/usr/bin/env node
// icms-st ncm 40111000 [--data AAAA-MM-DD] [--origem SP --destino MG] [--json]
// icms-st cest 13.001.00 [--json] | icms-st aliquota BA [--json] | icms-st sobre

import { readFileSync } from "node:fs";
import { aliquotaInterna, cestsPorNcm, historicoCest, protocolosPorNcm, sobre } from "./index.js";

const args = process.argv.slice(2);
const opcao = (nome) => {
  const i = args.indexOf(`--${nome}`);
  return i >= 0 ? args[i + 1] : undefined;
};
const json = args.includes("--json");
const COM_VALOR = new Set(["--data", "--origem", "--destino"]);
const posicionais = args.filter((a, i) => !a.startsWith("--") && !COM_VALOR.has(args[i - 1]));
const [cmd, alvo] = posicionais;
const mostrar = (o) => console.log(JSON.stringify(o, null, 2));

if (args.includes("--version")) {
  const pkg = JSON.parse(readFileSync(new URL("./package.json", import.meta.url), "utf8"));
  console.log(`icms-st ${pkg.version}`);
  process.exit(0);
}

try {
  if (cmd === "ncm" && alvo) {
    const data = opcao("data");
    const origem = opcao("origem");
    const destino = opcao("destino");
    if (Boolean(origem) !== Boolean(destino)) throw new Error("use --origem e --destino juntos");
    const itens = cestsPorNcm(alvo, data);
    const prots = origem ? protocolosPorNcm(alvo, origem, destino, data) : [];
    if (json) mostrar({ convenio_142: itens, protocolos: prots });
    else {
      if (!itens.length) console.log(`NCM ${alvo}: não aparece no Convênio 142 nessa data.`);
      for (const i of itens) {
        console.log(`CEST ${i.cest}  ${i.segmento}  (anexo ${i.anexo}, item ${i.item}, código ${i.ncm_sh})`);
        console.log(`  ${i.descricao}`);
      }
      if (origem) {
        console.log("");
        if (!prots.length) console.log(`${origem.toUpperCase()} -> ${destino.toUpperCase()}: nenhum protocolo alcança esse NCM.`);
        for (const p of prots) {
          console.log(`${p.origem} -> ${p.destino}: ${p.protocolo}, ${p.item}${p.mva_original ? `, MVA original ${p.mva_original}%` : ""}`);
          console.log(`  ${p.descricao}`);
          if (p.efeito_no_destino) console.log(`  ATENÇÃO: ${p.efeito_no_destino}`);
        }
      }
      if (itens.length) console.log("\nA descrição faz parte do enquadramento: confira se o bem corresponde a ela.");
    }
  } else if (cmd === "cest" && alvo) {
    const h = historicoCest(alvo);
    if (json) mostrar(h);
    else if (!h.length) {
      console.log(`CEST ${alvo} não encontrado.`);
      process.exitCode = 1;
    } else for (const i of h) console.log(`${i.situacao.padEnd(12)} ${(i.vigencia_inicio || "original").padEnd(10)}  NCM ${i.ncm_sh}  ${i.descricao}`);
  } else if (cmd === "aliquota" && alvo) {
    const a = aliquotaInterna(alvo);
    if (!a) {
      console.log(`UF ${alvo} não encontrada.`);
      process.exitCode = 1;
    } else if (json) mostrar(a);
    else console.log(`${a.uf}: ${a.aliquota_interna}% + FCP ${a.fcp_geral} = ${a.carga_geral}% (desde ${a.vigencia_desde || "?"}, confiança ${a.confianca})\n  ${a.base_legal}`);
  } else if (cmd === "sobre") mostrar(sobre());
  else {
    console.log("uso: icms-st ncm <NCM> [--data AAAA-MM-DD] [--origem UF --destino UF] [--json]\n     icms-st cest <CEST> | icms-st aliquota <UF> | icms-st sobre | icms-st --version");
    process.exitCode = cmd ? 1 : 0;
  }
} catch (e) {
  console.error(e.message);
  process.exitCode = 1;
}
