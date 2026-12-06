# Segunda codificação da seleção, cega, dos 70 estudos triados (6/12/2026)

As listas da segunda codificação de dezembro (amostra de 20 dos 70, acordo de 18
em 20 e kappa de 0,74) não foram encontradas e não estão versionadas. Em
6/12/2026 a segunda codificação foi refeita em todos os 70 estudos que tiveram o
resumo integral avaliado, de modo que o resultado possa ser recalculado a partir
do repositório (`concordancia_selecao.py`).

## Como foi feita

- **Codificador:** um agente de inteligência artificial (Claude, por meio do
  Claude Code) iniciado sem o contexto da revisão. Não houve segundo revisor
  humano.
- **Cegamento:** o agente recebeu apenas um arquivo com identificador, título,
  ano, veículo e resumo de cada estudo, sem DOI, sem a decisão original, sem a
  justificativa e sem a prioridade. Foi instruído a não abrir nenhum outro
  arquivo, não usar a internet e não procurar os títulos. A ordem dos 70 foi
  embaralhada com semente fixa (`random.Random(20261206)`), e os identificadores
  T01 a T70 seguem essa ordem.
- **Critérios:** os do Quadro 3 do protocolo, na redação da dissertação:

  | Inclusão (todos) | Exclusão (basta um) |
  |---|---|
  | I1. Aplica aprendizado de máquina à previsão ou estimativa de produtividade | A. Não emprega aprendizado de máquina |
  | I2. Tem a soja como cultura-alvo, isolada ou entre as modeladas | B. Soja só como perspectiva de trabalho futuro |
  | I3. Escala regional (município, condado, distrito, estado, país) | C. Parcela experimental, com VANT ou sensores proximais |
  | I4. Publicado de 2015 a 2025, com resumo | D. Melhoramento genético, fenotipagem ou seleção de cultivares |
  | I5. Estudo primário que reporta métricas | E. Revisão, bibliometria ou mapeamento sistemático |

- **Regra de aplicação:** excluir só quando o título ou o resumo indica uma
  violação; o silêncio do resumo sobre um item não exclui.
- **Saída:** decisão (S ou N), código do critério e uma frase de justificativa
  por estudo (`segunda_codificacao_70.csv`).

## O que a comparação mede

A decisão da segunda codificação é comparada com a decisão da seleção original
(coluna `DECISAO` de `../estudos_triados.csv`: 53 incluídos e 17 excluídos),
pelo acordo simples e pelo kappa de Cohen.

Uma diferença de critério pesa no resultado: o Quadro 3 exige escala regional,
mas a seleção original aceitou estudos em escala de talhão com satélite, e o
artigo do NDAE descreve os critérios sem a exigência de escala regional.
