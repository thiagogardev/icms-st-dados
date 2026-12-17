# icms-st

**Este NCM tem ICMS ST? Em qual CEST? Desde quando? E na venda de SP para outro estado, qual protocolo
vale?** Consulta ao Convênio ICMS 142/2018 com a vigência de cada redação, aos protocolos de ST entre
estados e às alíquotas internas, em JavaScript (Node 18+), sem dependências e sem acessar a internet.

O Confaz publica o Convênio 142 só como uma página HTML, com as redações antigas misturadas às atuais.
Não existe planilha nem API oficial. Os dados deste pacote são extraídos das fontes oficiais pelo
repositório [icms-st-dados](https://github.com/thiagogardev/icms-st-dados), que refaz a leitura todo dia
e guarda o hash SHA-256 de cada página lida. **A versão é a data dos dados**: `2026.1217.0` traz a norma
como estava em 17/12/2026. Os mesmos dados existem em Python: [`pip install icms-st`](https://pypi.org/project/icms-st/).

## Instalar

```bash
npm install icms-st
```

## Usar

```js
import { cestsPorNcm, itemPorCest, historicoCest, protocolosPorNcm, aliquotaInterna, sobre } from "icms-st";

for (const item of cestsPorNcm("4011.10.00", "2026-12-17")) {
  console.log(item.cest, item.segmento, item.descricao);
}
// 16.001.00 Pneumáticos, câmaras de ar e protetores de borracha Pneus novos, dos tipos utilizados em automóveis ...

itemPorCest("13.001.00", "2027-01-02").norma_alteradora;   // 'Conv. ICMS 166/26'
historicoCest("13.001.00");                                // todas as redações

protocolosPorNcm("32149000", "SP", "ES");                  // Prot. ICMS 20/13, MVA original 37%
aliquotaInterna("MG");                                     // alíquota modal, FCP geral e a base legal
sobre();                                                   // fonte, data da leitura e hash da página
```

Os tipos (TypeScript) vêm junto. Na linha de comando:

```bash
npx icms-st ncm 40111000 --origem SP --destino PR
npx icms-st cest 13.001.00
npx icms-st aliquota BA
npx icms-st ncm 30049099 --data 2027-01-02 --json
```

## O que a resposta quer dizer

- **`cestsPorNcm` devolve candidatos**, do código mais específico ao mais geral (`codigo_que_cobre` diz
  qual código da norma alcançou o NCM). A descrição faz parte do enquadramento: o bem só está na ST se
  corresponder a ela. Códigos parciais da norma (posição de 4 dígitos, capítulo) valem para todas as
  subposições.
- **A data importa.** Cada redação tem início e fim de vigência; itens revogados deixam de valer na data
  da revogação; redações futuras já publicadas aparecem quando a data pedida chega lá.
- **Protocolos:** a matriz traz os protocolos catalogados no repositório como estão na data da versão,
  sem histórico de redações. `efeito_no_destino` preenchido quer dizer que o destino tirou o produto da
  ST por norma própria. Não achar protocolo não prova que não há ST na operação: confira também o
  regulamento do estado de destino.
- **Alíquota interna** é a modal do estado; produtos com alíquota própria (combustível, energia, bebida,
  fumo) não estão aqui.

Os dados (0,6 MB comprimidos) são carregados na primeira consulta de cada tipo e ficam em memória.

## Aviso

Dados extraídos de fontes oficiais, **sem garantia** (licença MIT). Não substitui a leitura da norma
nem a conferência de um profissional. Encontrou divergência? Abra uma issue no
[repositório](https://github.com/thiagogardev/icms-st-dados/issues) com o NCM, a data e a fonte.
