# icms-st

**Este NCM tem ICMS ST? Em qual CEST? Desde quando? E na venda de SP para outro estado, qual protocolo
vale?** Consulta ao Convênio ICMS 142/2018 com a vigência de cada redação, aos protocolos de ST entre
estados e às alíquotas internas, em Python, sem acessar a internet.

O Confaz publica o Convênio 142 só como uma página HTML, com as redações antigas misturadas às atuais.
Não existe planilha nem API oficial. Os dados deste pacote são extraídos das fontes oficiais pelo
repositório [icms-st-dados](https://github.com/thiagogardev/icms-st-dados), que refaz a leitura todo dia
e guarda o hash SHA-256 de cada página lida. **A versão do pacote é a data dos dados**: `2026.12.17` traz
a norma como estava em 17/12/2026.

## Instalar

```bash
pip install icms-st
```

Python 3.9 ou mais novo, sem dependências.

## Usar

```python
import icms_st

for item in icms_st.cests_por_ncm("4011.10.00", data="2026-12-17"):
    print(item.cest, item.segmento, item.descricao)
# 16.001.00 Pneumáticos, câmaras de ar e protetores de borracha  Pneus novos, dos tipos utilizados em automóveis ...

icms_st.item_por_cest("13.001.00", data="2027-01-02").norma_alteradora   # 'Conv. ICMS 166/26'
icms_st.historico_cest("13.001.00")                                     # todas as redações

for p in icms_st.protocolos_por_ncm("32149000", origem="SP", destino="ES"):
    print(p.protocolo, p.item, p.mva_original, p.efeito_no_destino)
# Prot. ICMS 20/13 1 37

icms_st.aliquota_interna("MG")   # alíquota modal, FCP geral e a base legal
icms_st.sobre()                  # fonte, data da leitura e hash da página do Confaz
```

Na linha de comando:

```bash
icms-st ncm 40111000 --origem SP --destino PR
icms-st cest 13.001.00
icms-st aliquota BA
icms-st ncm 30049099 --data 2027-01-02 --json
```

## O que a resposta quer dizer

- **`cests_por_ncm` devolve candidatos**, do código mais específico ao mais geral (`codigo_que_cobre`
  diz qual código da norma alcançou o NCM). A descrição faz parte do enquadramento: o bem só está na ST
  se corresponder a ela. Códigos parciais da norma (posição de 4 dígitos, capítulo) valem para todas as
  subposições.
- **A data importa.** Cada redação tem início e fim de vigência; itens revogados deixam de valer na data
  da revogação; redações futuras já publicadas (como o Anexo XIV a partir de 01/01/2027) aparecem quando
  a data pedida chega lá.
- **Protocolos:** a matriz traz os protocolos catalogados no repositório como estão na data da versão,
  sem histórico de redações. `efeito_no_destino` preenchido quer dizer que o destino tirou o produto da
  ST por norma própria (o protocolo segue no Confaz, mas o remetente não retém). Não achar protocolo não
  prova que não há ST na operação: confira também o regulamento do estado de destino.
- **Alíquota interna** é a modal do estado; produtos com alíquota própria (combustível, energia, bebida,
  fumo) não estão aqui.

## Aviso

Dados extraídos de fontes oficiais, **sem garantia** (licença MIT). Não substitui a leitura da norma
nem a conferência de um profissional. Encontrou divergência? Abra uma issue no
[repositório](https://github.com/thiagogardev/icms-st-dados/issues) com o NCM, a data e a fonte.
