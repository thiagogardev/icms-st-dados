# Changelog

Mudanças relevantes nos dados e no código. Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/);
versões seguem o [Versionamento Semântico](https://semver.org/lang/pt-BR/). Mudança de coluna ou de arquivo
publicado conta como mudança incompatível.

## [Não publicado]

### Adicionado
- Pacote Python `icms-st` (src/icms_st): consulta por NCM e CEST com a vigência de cada redação,
  protocolos entre estados e alíquotas internas, sem dependências e sem acessar a internet, com linha
  de comando. A versão do pacote é a data dos dados (2026.12.17). Montagem em `scripts/empacotar.py`,
  descrição em `PACOTE.md` (17/12). Publicado no PyPI (2026.12.17), com publicação automática.
- Pacote npm `icms-st` (npm/): as mesmas consultas em JavaScript, com tipos e linha de comando, montado
  por `scripts/empacotar_npm.py`; versão AAAA.MDD.N (2026.1217.0) (17/12).
- Testes automáticos no GitHub Actions (Python 3.11, 3.12 e 3.13) a cada push e pull request.
- Diagrama do fluxo de dados no README, CHANGELOG e guia de contribuição.
- Modelos de issue (dado errado; falta um segmento ou um estado) e índice no topo do README (18/12).

### Corrigido
- Anexo XIV (medicamentos) com nova redação no texto consolidado do Conv. ICMS 166/26: a tabela antiga, que
  vem depois da nova na página, entrou como vigente na geração de 01/01/2027. Agora termina em 31/12/2026.
- NCMs separados por quebra de linha na página saíam grudados (ex.: 2201.10.002201.90.00) (01/01/2027).
- Geração diária: monta o pacote antes dos testes, para que os testes do pacote também barrem o envio.
- Geração diária: as buscas no Confaz tentam de novo (até 4 vezes) em tempo esgotado, erro de rede ou
  resposta 5xx, e a geração descarta o que uma execução interrompida deixou em `dados/`. Em 18/12 um
  tempo esgotado parou a geração e o arquivo alterado faria o `git pull` falhar nos dias seguintes.

## [0.1.0] - 2026-11-14

### Adicionado
- Convênio ICMS 142/2018 em dados abertos, com a vigência de cada redação (08/11).
- Matriz de protocolos entre estados: materiais de construção com SP, autopeças (Prot. ICMS 41/08), outros segmentos, todos os protocolos vigentes do Confaz, exclusões, denúncias, publicação no DOU e retificações (09 e 10/11).
- Listas estaduais de ST e MVA: MG, PR (com vigência), RS, BA, MT, PE (37-A, 37-B, 37-C), AL (todos os anexos) (09 e 10/11).
- Segmentos fora da ST em GO, seções vigentes em SC, ST interna de SP (Portaria CAT 68/2019) e PB (10/11).
- Alíquotas internas e FCP das 27 UFs e situação das fontes estaduais (10/11).
- TIPI em dados abertos (15.620 linhas, 582 Ex) (10/11).
- TEC: alíquota do Imposto de Importação por NCM, com vigência por data desde 01/09/2022 (12/11).

### Corrigido
- SC: título de veículos sem o trecho solto da remissão (10/11).
- RS: certificado intermediário TLS como âncora, porque a raiz GoDaddy R1 ainda não está no certifi (09/11).
- PB: a página da lista de PDFs saiu do ar; passa a usar o último PDF consolidado conhecido (13/11).

### Removido
- `catalogo.csv` dos protocolos, até a situação vigente/revogado ser conferida (10/11).

[Não publicado]: https://github.com/thiagogardev/icms-st-dados/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/thiagogardev/icms-st-dados/releases/tag/v0.1.0
