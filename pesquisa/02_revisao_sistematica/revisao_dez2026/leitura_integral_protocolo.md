# Leitura integral dos 48 estudos (protocolo, 6/12/2026)

A planilha estudo a estudo da leitura integral de dezembro (20 dos 53, acordo de
17 em 20 na técnica principal) não foi encontrada. Em vez de sortear uma nova
amostra, a leitura integral será refeita nos 48 estudos do conjunto do artigo do
NDAE, para que o resultado possa ser recalculado a partir do repositório. Este
protocolo foi registrado antes de qualquer texto completo ser lido.

## Textos

- A lista dos 48, com o código (E01 a E48, por ano e DOI) e o acesso provável,
  está em `lista_textos_completos.csv`.
- Os PDFs ficam no Google Drive do autor, fora do repositório: os textos têm
  direitos autorais e não são versionados. O repositório guarda só a codificação
  e a localização (seção, tabela ou página) de cada evidência.
- Os de acesso aberto são baixados das editoras; os pagos, pelo Portal de
  Periódicos CAPES, com o acesso institucional do autor.
- O estudo cujo texto não for obtido entra como `texto_obtido = N` e fica fora
  dos denominadores. O artigo informa quantos foram lidos.

## Codificador

Um agente de inteligência artificial iniciado sem o contexto da revisão, como na
segunda codificação. Não houve segundo revisor humano. O agente não recebe a
codificação por título e resumo (`codificacao_dez2026.csv`), os resultados de
dezembro, nem o artigo.

## Etapas, para cada estudo

1. **Só o título e o resumo.** O agente registra a técnica que o resumo apresenta
   como principal ou melhor, se o resumo informa o R² do melhor modelo e se
   descreve o desenho de validação.
2. **O texto completo.** O agente registra o melhor modelo segundo os resultados,
   o R² desse modelo, o desenho de validação, a escala e a confirmação dos
   critérios de inclusão, com a localização de cada evidência.

## Campos (`leitura_integral_48.csv`)

| Campo | Valores |
|---|---|
| `codigo`, `doi` | E01 a E48; DOI |
| `texto_obtido` | S ou N |
| `inclusao_confirmada` | S ou N; se N, `motivo_exclusao` com o critério do Quadro 3 (I1 a I5, A a E). Talhão com satélite é aceito, como no artigo do NDAE |
| `tecnica_resumo` | categoria da técnica principal segundo o resumo, ou `resumo não indica` |
| `tecnica_texto` | categoria do melhor modelo segundo os resultados |
| `tecnica_coincide` | S ou N (N/A se o resumo não indica) |
| `r2_resumo` | valor do R² do melhor modelo no resumo, ou vazio |
| `r2_texto` | valor do R² do melhor modelo no texto completo, ou vazio |
| `r2_onde` | `resumo`, `so_texto_completo` ou `nenhum` |
| `r2_resumo_confere` | S ou N, quando o resumo informa o R² (N/A se não) |
| `validacao_desenho` | `ano ou safra deixado de fora`, `divisão temporal`, `validação cruzada aleatória`, `divisão aleatória treino e teste`, `divisão espacial`, `não descrito` |
| `validacao_onde` | `resumo`, `so_texto_completo` ou `nenhum` |
| `escala` | `talhão`, `município ou condado`, `estado ou região`, `país` |
| `problema_r2` | vazio, ou uma frase: R² sem validação descrita, invertido, validação muito acima do teste, atribuído ao modelo errado, outro |
| `localizacao` | seção, tabela ou página de cada evidência |

Categorias de técnica: as de `../03_codifica_estudos.py` (redes recorrentes,
CNN, Transformer, Random Forest, SVR/SVM, XGBoost, regressão linear, rede rasa
ou MLP) e `outra: <nome>` para as demais.

## Medidas

Calculadas por script, sobre os estudos com texto obtido:

- técnica principal do resumo igual à do texto completo;
- R² do resumo confirmado no texto completo;
- R² só no texto completo, e em lugar nenhum;
- desenho de validação só no texto completo, e em lugar nenhum;
- estudos que não confirmam a inclusão.

Os números de dezembro (17 de 20 etc.) ficam em `resultados.json` como histórico
da primeira versão do artigo.
