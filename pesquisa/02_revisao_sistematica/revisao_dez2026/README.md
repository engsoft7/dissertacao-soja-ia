# Revisão sistemática — atualização de dezembro de 2026

Esta pasta guarda a versão da revisão usada no artigo do V Simpósio
Internacional do NDAE (Tucuruí, 2026). Ela **não substitui** a codificação
original (`../codificacao_53_estudos.csv`), que continua sendo a base da
dissertação, dos slides da defesa e do artigo do ERAMIA, já submetido.

## O que mudou

Em dezembro de 2026 a revisão ganhou três etapas:

1. **Busca suplementar** em SciELO, BDTD e periódicos nacionais: 7 registros.
   Um foi incluído, Pereira, Beker e Schmoeller (2024). Dois foram excluídos
   pelos critérios e quatro são teses e dissertações, que ficaram fora por
   serem literatura cinzenta (`busca_suplementar.csv`).
2. **Leitura integral** de 20 dos 53 incluídos, sorteados com estratificação
   por ano. Um deles, Karuna et al. (2021), foi excluído porque modela só milho.
3. **Segunda codificação da seleção**, independente, em 20 dos 70 estudos
   triados: acordo em 18 dos 20 (90%), kappa de Cohen de 0,74.

O total continua 53 (`alteracoes.csv`):

| | Original | Dezembro de 2026 |
|---|---|---|
| Avaliados pelo resumo integral | 70 | 77 (70 + 7 da busca suplementar) |
| Excluídos | 17 | 24 (17 + 1 na leitura integral + 6 da busca suplementar) |
| Incluídos | 53 | 53 |
| Estudos de 2021 / 2024 | 7 / 15 | 6 / 16 |
| Redes recorrentes / convolucionais | 42% / 38% | 40% / 36% |
| Random Forest / XGBoost / regressão linear | 34% / 17% / 17% | 36% / 19% / 19% |
| Redes rasas (MLP) | 19% | 17% |
| Solo | 23% | 21% |
| RMSE / R² | 34% / 25% | 34% / 26% |

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `alteracoes.csv` | O estudo que sai e o que entra, com a etapa e o motivo |
| `codificacao_inclusoes.csv` | A codificação do estudo incluído, nas colunas da codificação original |
| `resumos_inclusoes.json` | O título e o resumo do estudo incluído, em português e em inglês (CC BY 4.0) |
| `busca_suplementar.csv` | Os 7 registros da busca suplementar, o destino e o endereço de cada um |
| `resultados.json` | O fluxo, os resultados agregados das duas amostras e os casos que o artigo nomeia |
| `codifica_dez2026.py` | Aplica a troca à codificação original e confere tudo contra o artigo |
| `codificacao_53_estudos_dez2026.csv` | A codificação dos 53 na versão de dezembro, gerada pelo script |

```
python pesquisa/02_revisao_sistematica/revisao_dez2026/codifica_dez2026.py
```

O script codifica o estudo incluído pelas regras de `../03_codifica_estudos.py`,
aplicadas ao título e ao resumo em inglês, e confere a linha da tabela. Depois
recalcula os percentuais das técnicas, variáveis, fontes e métricas, a
distribuição por ano e o fluxo, e sai com erro se algum número não bater com o
artigo. A auditoria de rastreabilidade
(`.github/workflows/auditoria-rastreabilidade.yml`) roda o script a cada
mudança nesta pasta.

## Correção de 6 de dezembro de 2026

A primeira versão desta pasta reconstruiu a linha de Pereira et al. (2024) a
partir dos percentuais impressos no artigo. Com o resumo em mãos
(`resumos_inclusoes.json`), as regras do `03` divergiram dela em duas colunas:

- **RMSE vale 0.** O resumo só informa o R²; o RMSE aparece apenas na seção de
  métodos.
- **Manejo vale 1.** O padrão `management` casa com "agricultural management",
  que no resumo é a finalidade do estudo, não uma variável. É um falso
  positivo da regra, mas ela vale igual para os 53, então fica como está.

A primeira codificação tinha lido o estudo além do resumo, contra o método que o
artigo descreve. A linha passou a seguir as regras, e o artigo do NDAE foi
corrigido: RMSE de 36% para 34% (resumo, abstract e seção 3) e manejo de 30%
para 32% (seção 3). Os dois voltam a ser iguais aos da codificação original,
porque o estudo excluído, Karuna et al. (2021), também tinha manejo 1 e RMSE 0.

## O que ainda não está aqui

- **As planilhas estudo a estudo das duas amostras.** O repositório guarda os
  resultados agregados e os casos nomeados no artigo (`resultados.json`), mas
  não a lista dos 20 estudos lidos na íntegra, com a recodificação de cada um,
  nem a dos 20 da segunda codificação. Sem elas, o acordo de 17 em 20, os
  percentuais de omissão e o kappa de 0,74 não podem ser recalculados a partir
  do repositório.
- **Duas identificações da busca suplementar são prováveis, não certas.** O
  registro de Crusiol et al. (2023) achado é um resumo expandido em anais da
  Embrapa Soja, não um artigo. O de Guimarães é uma dissertação de mestrado da
  USP defendida em 2020; o registro de dezembro dizia tese de 2019, e a busca
  não achou tese de 2019 sobre o tema.

## Uso de inteligência artificial

A recodificação pela leitura integral e a segunda codificação da seleção foram
feitas por inteligência artificial, sem um segundo revisor humano. A amostra é
pequena e o intervalo de confiança dos percentuais, largo.
