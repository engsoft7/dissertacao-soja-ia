# AgroInteligência — Plataforma de Inteligência Agrícola

> Código-fonte, dados, documentação e materiais de pesquisa do AgroInteligência, produto técnico desenvolvido no contexto de uma pesquisa de Mestrado Profissional em Computação Aplicada (PPCA/UFPA).

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.21285918-1682D4?logo=doi&logoColor=white)](https://doi.org/10.5281/zenodo.21285918)
[![Site Engsoft7](https://img.shields.io/badge/Site_Engsoft7-engsoft7.com.br-111827?logo=googlechrome&logoColor=white)](https://engsoft7.com.br/)
[![Plataforma](https://img.shields.io/badge/Plataforma-AgroIntelig%C3%AAncia-238B57?logo=react&logoColor=white)](https://agro.engsoft7.com.br)
[![Google Play](https://img.shields.io/badge/Google_Play-Android-34A853?logo=googleplay&logoColor=white)](https://play.google.com/store/apps/details?id=com.agrointeligencia.app&hl=pt)
[![API](https://img.shields.io/badge/API-api.engsoft7.com.br-2563EB?logo=fastapi&logoColor=white)](https://api.engsoft7.com.br)
[![Versões](https://img.shields.io/badge/C%C3%B3digo-e_releases-3DDC84?logo=github&logoColor=white)](https://github.com/engsoft7/agrointeligencia/releases)

**Componentes em produção:** painel web em React, TypeScript e Vite; API REST em FastAPI; aplicativo Android nativo em Kotlin e Jetpack Compose. O repositório também mantém o painel Streamlit e os scripts de pesquisa para reprodução e auditoria dos resultados.

## Navegação

- [Pesquisa e resultados](#sobre)
- [Estrutura do repositório](#estrutura)
- [Executar o painel web](#executar-o-painel-web-oficial)
- [Reproduzir as análises](#como-reproduzir)
- [Atualização dos dados](#atualização-automática-dos-dados)
- [Testes](#testes-automáticos)
- [Fontes, segurança e licença](#fontes-de-dados)

---

## Sobre

O trabalho compara modelos de Aprendizado de Máquina para prever a produtividade
municipal da soja, em dois recortes:

1. **Estudo nacional** — 24.860 registros município-safra (2001–2020, 7 estados),
   a partir da base pública de von Bloh *et al.* (2023).
2. **Estudo de caso do Pará** — base construída nesta pesquisa: 415 registros
   município-safra, 38 municípios, 2001–2024, integrando IBGE, MODIS, CHIRPS,
   ERA5-Land e a máscara anual de soja do MapBiomas.

### Principais resultados

| Recorte | Melhor modelo | RMSE | R² | Erro relativo |
|---|---|---|---|---|
| Nacional | **SVR** (ajustado) | **461 kg/ha** | 0,425 | **17,1%** |
| Pará (com máscara) | MLP | 416 kg/ha | 0,216 | 13,9% |

O Pará é o recorte da dissertação. Desde a v2.5.0 (13/11/2026) o painel, a API
e o aplicativo atendem também, como extensão, Mato Grosso, Maranhão, Tocantins
e Rondônia, com a mesma conta e uma base por estado
(`pesquisa/dados/estados/`, `software/api_backend/estados.py`).

No recorte nacional os números acima são os da **busca de hiperparâmetros**
(`03_busca_hiperparametros.py` → `04_avalia_ajustado.py`). Depois do ajuste o
SVR passa a ser o melhor modelo, à frente do XGBoost, que liderava na versão
sem ajuste. O script `01_treina_modelos.py` foi preservado como registro dessa
versão anterior e **não reproduz a Tabela 3** — quem quiser os números da
dissertação deve rodar `04_avalia_ajustado.py`.

*Nota de Engenharia:* O Produto Técnico (painel web, API e aplicativo) usa o
**MLP** (`MLPRegressor` em `software/dashboard_web/model.py`), o modelo que a
Tabela 6 documenta para a base completa do Pará e que empata com o baseline; as
métricas que o painel informa são as dele. Uma versão anterior desta nota dizia
que o produto usava o Random Forest por ter menor custo computacional; nem uma
coisa nem outra se sustenta: o painel roda o MLP desde a `v2.4.1`, e o tempo de
predição medido nas cinco safras do estudo nacional
(`10_mede_custo_escalabilidade.py`, 7.000 registros de treino) foi de 0,004 s no
MLP contra 0,11 s no Random Forest.

No Pará, **as variáveis climáticas e espectrais não superaram um modelo de
referência** baseado apenas no histórico municipal e na tendência tecnológica.
Esse resultado se sustenta sob dois controles adicionais:

- **A máscara de soja foi avaliada em amostra controlada.** As duas bases do
  Pará têm tamanhos diferentes (493 registros sem máscara, 415 com máscara), e
  compará-las diretamente confunde o efeito da máscara com o efeito de estar
  olhando conjuntos distintos de municípios e safras. O script
  `01_compara_mascara_controlada.py` roda os dois cenários sobre os **379
  registros comuns** às duas bases e traz uma verificação embutida: como o
  baseline não usa variável ambiental alguma, ele tem de dar exatamente o mesmo
  resultado nos dois cenários, e o script aborta se não der. Sob esse controle os
  baselines coincidem (406 kg/ha nos dois) e o efeito real da máscara aparece,
  concentrado nos métodos de árvore: o XGBoost sobe de R² 0,102 para 0,162 e o
  Random Forest, de 0,165 para 0,179, enquanto SVR e MLP ficam estáveis. É
  agronomicamente coerente: a máscara restringe o sinal espectral à lavoura
  efetiva, e os modelos de árvore são os que mais se beneficiam de preditores
  menos ruidosos.
- **Nenhum modelo supera o baseline mesmo após busca aninhada.** Uma objeção
  natural é que os modelos poderiam vencer se fossem melhor ajustados.
  `03_busca_hiperparametros.py` responde com validação cruzada aninhada: os
  hiperparâmetros são escolhidos dentro de cada dobra, sem jamais ver a safra
  avaliada. Nenhum modelo supera o baseline (416 kg/ha, R² 0,216): o MLP **iguala**
  o baseline (416 kg/ha, R² 0,216 — aprende a prever resíduo aproximadamente
  nulo), o SVR fica logo atrás (418, R² 0,208) e os métodos de árvore degradam o
  desempenho (Random Forest 432, XGBoost 440). As variáveis ambientais não
  acrescentam capacidade preditiva à informação já contida no histórico do
  município somado à tendência.

A investigação da variável-alvo revelou que **40,1% dos pares de safras
sucessivas da PAM/IBGE nos municípios paraenses apresentam produtividade
rigorosamente idêntica** (151 de 377; contando só anos seguidos, sem lacuna na
série, 147 de 367, também 40,1%), padrão compatível com imputação, repetição ou
arredondamento nos levantamentos oficiais. O efeito não é um teto sobre o quanto
se pode prever: com repetição injetada no alvo e os preditores intactos
(`07_injecao_de_repeticao.py`), o R² aparente sobe e a diferença entre o modelo
e a referência desaparece (de −0,052 para −0,001). O que a repetição compromete
é a capacidade de verificar se um modelo é melhor que outro.

No recorte nacional o mesmo contraste dá o resultado oposto
(`pesquisa/08_previsao_futura/04_referencia_nacional.py`): a referência (média do
município mais tendência) erra 587 kg/ha, com R² de 0,066, contra 461 kg/ha e
0,425 do SVR. E em Mato Grosso e no Maranhão, onde a PAM repete 12,1% e 9,5%
dos pares, os quatro modelos (Mato Grosso) e dois deles (Maranhão) superam a
referência no protocolo da Tabela 6
(`pesquisa/10_trabalhos_futuros/06_amazonia_legal.py`).

---

## Estrutura

```
pesquisa/01_coleta_dados/
  01_coleta_gee_sem_mascara.py            coleta inicial (média do município)
  02_coleta_gee_com_mascara_mapbiomas.py  versão usada nos resultados
pesquisa/02_revisao_sistematica/
  01_busca_bases_abertas.py               busca em OpenAlex e Crossref (PRISMA)
  02_recupera_autoria_crossref.py         autoria real via DOI, formato ABNT
  03_codifica_estudos.py                  técnicas, variáveis e métricas dos 53 → Figuras 1 a 5
  estudos_triados.csv                     70 elegíveis, com a decisão e o motivo (DECISAO, JUSTIFICATIVA)
  05_sensibilidade_escala.py              a síntese só com os 39 estudos de escala regional
  codificacao_53_estudos.csv              a codificação que as Figuras 2 a 5 mostram
  referencias_53_estudos_abnt.txt         os 53 incluídos, em ABNT
pesquisa/03_analise_nacional/
  00_baixa_dados.py                       baixa a base de von Bloh et al. (2023)
  01_treina_modelos.py                    RF, XGBoost, SVR, MLP — SEM ajuste (registro)
  02_gera_figuras.py                      figuras da versão sem ajuste
  03_busca_hiperparametros.py             busca aleatória na janela 2001–2015
  06_confirma_busca.py                    reavalia o topo do ranking com 7.000 registros
  07_repeticao_27_estados.py              repetição da PAM nas 27 UFs, da fonte primária
  08_nulo_com_dependencia.py              teste de acaso com IAAFT e AR(1), na PAM nacional
  09_coerencia_interna.py                 rendimento que repete com a área mudando
  11_lstm_series_mensais.py               LSTM no recorte nacional → subseção 5.1
  12_sem_subamostragem.py                 Tabela 3 com o treino completo
  13_variaveis_extras.py                  solo (SoilGrids) e variáveis por fase no nacional
  04_avalia_ajustado.py                   avaliação em 2016–2020 → Tabela 3
  05_gera_figuras_ajustado.py             Figuras 7, 8 e 9 (importância por permutação)
  10_mede_custo_escalabilidade.py         custo de ajuste e memória até a base completa
  resultados_busca.json                   ranking completo da busca
  confirmacao_7000.json                   confirmação do topo do ranking
  resultados_ajustados.json               métricas da Tabela 3
  custo_medicoes.jsonl, custo_escala.jsonl
                                          registro da medição de custo (um ajuste por linha)
  custo_agregado.csv                      custo e acurácia por modelo e tamanho de treino
pesquisa/04_analise_para/
  01_compara_mascara_controlada.py        com/sem máscara na amostra comum → Tabela 5, Figura 10
  02_desempenho_base_completa.py          os cinco modelos na base completa → Tabela 6
  02_gera_figuras.py
  03_busca_hiperparametros.py             busca aninhada, um algoritmo por chamada
  04_gera_fig6_aninhada.py                Figura 11
  05_natureza_da_repeticao.py             repetição na PAM → subseção 6.4
  06_repeticao_e_sinal_espectral.py       repetição contra NDVI, área e chuva → subseção 6.4
  07_injecao_de_repeticao.py              teste da hipótese subsidiária → subseção 6.4
  09_lstm_series_para.py                  LSTM com séries de 16 dias no Pará
  08_nulo_com_dependencia_para.py         teste de acaso com IAAFT e AR(1) → subseção 6.4
  nulo_com_dependencia_para.json          resultados do teste de acaso
  comparacao_controlada.json              métricas da Tabela 5
  resultados_busca_aninhada.json          métricas da Tabela 6
  01_compara_mascara_e_baseline_DEPRECADO.py
                                          desenho anterior, confundido; mantido
                                          como registro histórico (não usar)
pesquisa/05_artigo/
  gera_figuras_artigo.py                  figuras do artigo sobre a PAM
pesquisa/06_figuras_defesa/              figuras dos slides da defesa
pesquisa/07_referencias/                 conferência das referências na Crossref (Actions)
pesquisa/08_previsao_futura/             previsão em janela crescente (só o passado)
  01_enso_para.py                         El Niño/La Niña x chuva e produtividade no Pará
  02_previsao_rendimento_para.py          produtividade 1-3 safras à frente e ao fim do ciclo
  03_previsao_producao_para.py            produção estadual (área x produtividade), 2025-2027
  04_referencia_nacional.py               SVR da Tabela 3 contra o modelo de referência
  05_oni_na_tabela6.py                    ONI como variável no protocolo da Tabela 6
  06_confere_projecao_2025.py             projeção de 2025 contra a PAM 2025; teste municipal
  07_variaveis_por_fase.py                ambiente na floração e no enchimento; Atlântico
  08_triangula_conab.py                   PAM contra a série histórica da CONAB, por UF
  fases.py, conab.py                      variáveis por fase; leitura das planilhas da CONAB
  coleta/                                 coleta pelo Actions (SIDRA, NOAA, CONAB, Earth Engine)
  dados/                                  o que a coleta trouxe
  README.md, TRABALHOS_FUTUROS.md         resultados e protocolos do que falta testar
pesquisa/09_contagem_por_imagem/         contador de vagens do aplicativo
  treina_contador_vagens.py               mapa de densidade, treinado com a YOLO POD
  converte_para_celular.py                conversão para o LiteRT e conferência no caminho do celular
  ciclo_retreino.py                       junta, mede, retreina, colheita e publica (fotos do Pará)
  LEVANTAMENTO_DE_BASES.md                bases públicas de imagens e suas licenças
pesquisa/10_trabalhos_futuros/           trabalhos futuros já testados
  02_sensores_recentes.py                 Sentinel-1, Sentinel-2 e SMAP no Pará
  03_retroteste_preco_para.py             retroteste do preço estimado do Pará
  04_valida_tempo_inmet.py                previsão e janela de pulverização contra o INMET
  05_solo_na_tabela6.py                   SoilGrids na Tabela 6
  06_amazonia_legal.py                    Tabela 6 em TO, MA, RO e MT, e nos cinco juntos
  07_data_semeadura.py                    semeadura estimada pelo NDVI de 16 dias
  08_preditores_estados.py                quais preditores acompanham o erro da referência
pesquisa/dados/
  soja_para_mascarado_2001_2024.csv       base da dissertação (congelada: Tabelas 5 e 6, subseção 6.4)
  soja_para_painel.csv                    base do produto (painel, API; atualizada por automação)
  soja_para_sem_mascara_2001_2023.csv     base sem máscara (comparação)
  municipios_para.csv                     nome oficial acentuado e centroide (mapa)
  para_geo.json                           contorno do estado (fundo do mapa)
  rios_para.json                          principais rios (contexto do mapa)
  eventos_enso.json                       períodos históricos de El Niño/La Niña
  metricas_validacao.json                 métricas pré-calculadas para o painel
  estados/                                Mato Grosso, Maranhão, Tocantins e Rondônia no
                                          produto: base, série oficial, sedes e contorno de
                                          cada estado (monta_base_estados.py)
software/api_backend/
  api.py                                  API REST (FastAPI) para clientes

A API oferece `GET /api/ping` para aquecimento leve e `GET /api/health`
para prontidão operacional. O segundo informa se o modelo padrão está pronto,
quantos estados já carregaram e o ano de referência de cada base disponível;
não expõe caminhos locais nem credenciais. Estados ainda em preparação aparecem
como não carregados, sem serem confundidos com erro de cobertura permanente.
  estados.py                              os cinco estados do produto; ?uf= nas rotas
  prepara_estados.py                      estados prontos na build (modelo e históricos)
  financas.py                             cálculos financeiros (VTN, custos)
  mercado.py, precos_para.py              Chicago em reais, praças do Pará (Agrolink), preço estimado do Pará
  precos_conab.py                         média do mês da CONAB no estado (preço recebido pelo produtor)
  plantio.py                              janela de plantio: calendário da portaria e risco do ZARC
  tempo.py, avisos_inmet.py               tempo na lavoura, janela de pulverização, avisos
  historico_oficial.py, validacao.py      série oficial do IBGE e validação das entradas
software/dashboard_frontend/
  src/App.tsx                           painel web oficial (React, TypeScript, Vite)
  public/                               manifesto PWA, ícones e service worker
  package.json                          dependências e comandos de desenvolvimento
software/dashboard_web/
  app.py                                  interface Streamlit (SPA)
  model.py                                núcleo preditivo (produto técnico)
  ui/                                     componentes visuais (charts, themes)
  data/                                   carregadores de dados
  README.md                               como executar e limitações
software/aplicativo_mobile/
  app/.../MainActivity.kt                 app Android (Jetpack Compose), uma tela por arquivo
  README.md                               telas, arquivos e publicação
  teste_premium/, auditoria/              relatórios de teste e de conferência dos números
  app/.../ApiService.kt                   cliente Retrofit da API
  app/build.gradle.kts                    configuração de build
software/automacao_github/
  atualiza_pam.py                         revisões da PAM via SIDRA (GitHub Actions)
  atualiza_enso.py                        atualização automática NOAA ONI
  coleta_gee_safra.py                     coleta headless de safra nova no GEE
  gera_metricas.py                        pré-calcula a validação para o painel
  atualiza_conab.py, gera_levantamento_conab.py
                                          levantamento de custos da CONAB
  monta_base_estados.py                   base de Mato Grosso e do Maranhão
  gera_municipios.py                      nomes acentuados (IBGE) + coordenadas
  gera_geo_para.py                        contorno do Pará (malha do IBGE)
  gera_rios_para.py                       principais rios do Pará (Natural Earth)
```

---

## Executar o painel web oficial

Requisitos: Node.js 22 ou superior.

```bash
cd software/dashboard_frontend
npm install
npm run dev
```

Para validar a versão de produção:

```bash
npm run build
npm run preview
```

O painel usa `https://api.engsoft7.com.br` como API padrão. Em desenvolvimento ou homologação, defina `VITE_API_URL` para apontar para outra instância.

## Como reproduzir

Requisitos: Python 3.10+.

```bash
pip install -r requirements.txt   # fixa scikit-learn < 1.9, sem o que a Tabela 3 não se reproduz
```

**Estudo nacional** — os números da dissertação (Tabela 3) vêm dos scripts
`03`/`06`/`04`, nesta ordem:

```bash
cd pesquisa/03_analise_nacional
python 00_baixa_dados.py                            # base de von Bloh et al. (2023)
python 01_treina_modelos.py "Random Forest" "XGBoost" "SVR" "MLP"   # versão sem ajuste

# a busca recebe um modelo por vez (o 2º argumento é o nº de configurações, padrão 15)
python 03_busca_hiperparametros.py "Random Forest"
python 03_busca_hiperparametros.py "XGBoost"
python 03_busca_hiperparametros.py "SVR"
python 03_busca_hiperparametros.py "MLP"

python 06_confirma_busca.py              # reavalia o topo com 7.000 registros

# a medida de repetição nas 27 UFs baixa a PAM inteira do SIDRA (~5 min)
python 07_repeticao_27_estados.py
python 07_repeticao_27_estados.py --conferir   # refaz a análise do CSV já baixado
python 04_avalia_ajustado.py             # avalia em 2016–2020 → Tabela 3
python 05_gera_figuras_ajustado.py       # Figuras 7, 8 e 9

# custo de ajuste e memória, da subamostra à base completa (cerca de meia hora)
python 10_mede_custo_escalabilidade.py
python 10_mede_custo_escalabilidade.py --analisar   # só agrega o registro versionado
```

`10_mede_custo_escalabilidade.py` mede, com os hiperparâmetros da Tabela 3,
quanto custa treinar cada modelo em tamanhos crescentes de treino até a base
completa, nas cinco safras de teste. Cada ajuste roda num processo próprio,
para que o pico de memória de um não esconda o do seguinte. O registro
versionado (`custo_*.jsonl`, `custo_agregado.csv`) foi gerado numa máquina
virtual com 2 vCPUs Intel Xeon e 7 GB de RAM, com scikit-learn 1.8.0 e XGBoost
3.4.1: noutra máquina tempo e memória mudam, R² e RMSE não. Com a base completa,
os quatro modelos levam 205 s somados contra 37 s na configuração reduzida, e o
R² não piora (SVR 0,413, RF 0,386, XGBoost 0,409, MLP 0,224). O registro guarda
as previsões, mas não a produtividade observada, que é da base de terceiros:
`--analisar` a relê de `data/data_cast.csv`.

`04_avalia_ajustado.py` fecha com um comparativo entre a versão sem ajuste e a
ajustada, que depende de `01_treina_modelos.py` ter rodado antes — é ele quem
gera `results/all_results.json`. Sem esse arquivo o comparativo é omitido, e os
resultados ajustados são gravados do mesmo jeito.

A busca é a etapa cara (cerca de uma hora em uma máquina comum). Os JSONs
versionados aqui já trazem os resultados dela, então `04_avalia_ajustado.py` e
`05_gera_figuras_ajustado.py` podem ser rodados isoladamente — as configurações
da dissertação estão escritas no próprio `04_avalia_ajustado.py`.

Os JSONs versionados ao lado dos scripts (`resultados_busca.json`,
`confirmacao_7000.json`, `resultados_ajustados.json`) são o **registro** dos
resultados que a dissertação reporta. Os scripts escrevem a saída de uma nova
execução em `results/`, que não é versionado — assim dá para comparar o que a
sua máquina produz com o que está no texto, sem sobrescrever o registro.

**Sobre reproduzir os números exatos.** O SVR e o MLP reproduzem os valores da
dissertação dígito a dígito, safra a safra, e a importância por permutação da
Figura 9 sai idêntica até a casa decimal. O Random Forest e o XGBoost dependem
da versão da biblioteca, e os dois se reproduzem nas versões indicadas abaixo.

**Random Forest — resolvido pelo pin.** A partir do scikit-learn 1.9 o Random
Forest muda de resultado mesmo com `random_state` fixo, e a linha da Tabela 3 cai
de 476,0 para 473,7 kg/ha. As versões 1.3.2, 1.4.2, 1.5.0, 1.5.2 e 1.8.0 foram
testadas e todas devolvem 476,0 / 353,5 / 0,387, exatamente o registrado. Por
isso o `requirements.txt` fixa `scikit-learn>=1.3,<1.9`. Verificado de ponta a
ponta: rodando `04_avalia_ajustado.py` com scikit-learn 1.8.0, as linhas do SVR,
do Random Forest e do MLP saem idênticas às registradas, e com XGBoost 3.3.0 ou
posterior a do XGBoost também.

**XGBoost — resolvido pela versão: 3.3.0 ou posterior.** Da 3.3.0 em diante a
linha do XGBoost sai 480,6 / 352,8 / 0,374, exatamente o registrado; testadas
3.3.0, 3.4.0 e 3.4.1, com scikit-learn 1.8.0. As versões anteriores devolvem
outro valor:

| versão do XGBoost | RMSE |
|---|---|
| 1.5.0, 1.5.2, 1.6.2, 1.7.6 | 479,0 |
| 2.0.0, 2.0.1, 2.0.2, 2.0.3 | 479,3 |
| 2.1.0, 2.1.1, 2.1.2 | 476,5 |
| 2.1.3, 2.1.4 | 479,3 |
| 3.0.0, 3.0.2, 3.0.5, 3.1.0, 3.1.1, 3.2.0 | 479,3 |
| 3.3.0, 3.4.0, 3.4.1 | **480,6** |

A versão anterior desta nota atribuía a diferença ao conjunto de instruções da
CPU, por não ter encontrado versão que chegasse a 480,6. Não é a CPU: na mesma
máquina, em 22/10/2026, a 3.2.0 devolveu 479,3 e a 3.3.0, a 3.4.0 e a 3.4.1
devolveram 480,6. Tampouco é contagem de threads: `n_jobs` de 1 a 16 devolve
sempre o mesmo valor.

Quem reproduzir com uma versão anterior à 3.3.0 deve esperar um valor entre
476,5 e 479,3 nessa linha, e apenas nela. A conclusão do capítulo não muda: o
XGBoost é o terceiro colocado nos dois casos, atrás de SVR e Random Forest.

A busca de hiperparâmetros é aleatória: reexecutá-la tende a eleger uma
configuração diferente, sem que a conclusão mude. O que ela decide com segurança
é **qual modelo vence**; a configuração exata, não — `06_confirma_busca.py`
reavalia o topo do ranking com 7.000 registros justamente para mostrar isso.

**Estudo do Pará** (os dados já estão em `pesquisa/dados/`, não é preciso recoletar)

```bash
cd pesquisa/04_analise_para
python 01_compara_mascara_controlada.py  # Tabela 5 e Figura 10
python 02_desempenho_base_completa.py    # Tabela 6 (cerca de 10 minutos)
python 02_gera_figuras.py
python 04_gera_fig6_aninhada.py          # Figura 11
python 05_natureza_da_repeticao.py       # números da subseção 6.4
python 08_nulo_com_dependencia_para.py   # teste de acaso com IAAFT e AR(1) (~30 s)
```

`02_desempenho_base_completa.py` roda os quatro algoritmos mais o modelo de
referência e reescreve `resultados_busca_aninhada.json`. Com `--conferir` ele
roda igual mas não grava: compara com o que está publicado e sai com código 1 se
alguma métrica divergir. Com `--tabela` apenas imprime a Tabela 6 já gravada,
sem recalcular.

Para buscar um algoritmo de cada vez — útil quando a busca é longa e convém
retomá-la —, `03_busca_hiperparametros.py` recebe um alvo por chamada. Os
comandos abaixo, exatamente assim, são os que reproduzem a Tabela 6, rodados de
dentro de `pesquisa/04_analise_para/` (cerca de 10 minutos no total). Cada um
acrescenta o seu modelo a `results/busca_hiperparametros.json`:

```bash
cd pesquisa/04_analise_para
python 03_busca_hiperparametros.py baseline          # 415,6 / 296,1 / R² 0,216
python 03_busca_hiperparametros.py "Random Forest" 9 # 431,9 / 308,6 / R² 0,153
python 03_busca_hiperparametros.py "XGBoost"         # 439,5 / 314,5 / R² 0,123
python 03_busca_hiperparametros.py "SVR"             # 417,6 / 294,8 / R² 0,208
python 03_busca_hiperparametros.py "MLP"             # 415,6 / 297,4 / R² 0,216
```

O segundo argumento é o número de configurações sorteadas, além da adotada na
dissertação, que sempre entra como candidata. Sem ele valem 15, e é assim que
XGBoost, SVR e MLP foram buscados. O Random Forest foi buscado com 9, e o
argumento é obrigatório para ele: com 10 o resultado já muda, para 433,3 /
309,4 / R² 0,148. `02_desempenho_base_completa.py` guarda esses orçamentos em
`ORCAMENTO`; sem eles a Tabela 6 não se reproduz.

**O que reproduz e o que não reproduz.** Modelo de referência, MLP, SVR e Random
Forest saem idênticos aos da Tabela 6, até a configuração modal e a frequência
com que ela foi eleita. O XGBoost também, mas depende da versão da biblioteca,
com a mesma fronteira da Tabela 3: com o `xgboost` 3.3.0 ou 3.4.1 e o
scikit-learn 1.8.0 os comandos acima devolvem os 439,5 / 314,5 / 0,123
publicados (conferido em 22/10/2026), e sob o 3.2.0 a busca interna elege outra
configuração e o resultado sai 433,2 / 310,6 / R² 0,148. É o único dos quatro
cujo treino não vem do scikit-learn.

A diferença é de ambiente, e não de código ou de semente: as dezesseis
candidatas sorteadas são as mesmas, e três execuções seguidas — uma delas com a
máquina disputada por outro processo — devolveram 433,2 / 310,6 / 0,148 sem
variar um decimal. O ordenamento dos modelos não muda, e a conclusão do
Capítulo 6 tampouco: em qualquer das duas leituras o XGBoost é o pior dos quatro
e fica bem abaixo do modelo de referência (R² 0,216). Quem rodar com o 3.2.0 e
obtiver 0,148 onde o texto traz 0,123 está vendo isto, e `--conferir` diz isso
na tela.

Os números de figura acima são os da versão atual da dissertação. Os nomes dos
scripts e os comentários dentro deles guardam a numeração de antes de a revisão
sistemática e o fluxograma ganharem as Figuras 1 a 6: a antiga Figura 2 é a 7, a
3 é a 8, a 4 é a 9, a 5 é a 10 e a 6 é a 11.

`01_compara_mascara_controlada.py` aborta com mensagem explícita se os baselines
dos dois cenários divergirem — isso indicaria que o controle da amostra falhou e
que o resultado não deve ser publicado.

**Recoleta dos dados do Pará** (opcional; exige conta no Google Earth Engine)

Os scripts de `pesquisa/01_coleta_dados/` foram escritos para o Google Colab. Registre um
projeto em <https://code.earthengine.google.com>, informe o ID na variável
`PROJETO_GEE` e execute. A coleta com máscara leva cerca de 20 minutos.

**Painel de estimativa** (produto técnico; ver `software/dashboard_web/README.md`)

Versão publicada: **<https://soja-para.streamlit.app>** — acessível de qualquer
dispositivo; no celular, use "Adicionar à tela inicial" para abrir como
aplicativo. No plano gratuito o app hiberna após alguns dias sem acesso:
basta clicar em "Yes, get this app back up" e aguardar cerca de um minuto.

Para executar localmente:

```bash
pip install -r software/dashboard_web/requirements.txt
streamlit run software/dashboard_web/app.py
```

Alternativa: `./run.sh` na raiz do repositório ativa o ambiente virtual
(`.venv/`) e inicia o painel automaticamente.

*Para republicar no Streamlit Community Cloud* (gratuito): acesse
<https://share.streamlit.io>, entre com a conta do GitHub, clique em
**Create app → Deploy a public app from GitHub** e informe:

- **Repository:** `engsoft7/agrointeligencia`
- **Branch:** `main`
- **Main file path:** `software/dashboard_web/app.py`

O serviço instala o `requirements.txt` da raiz e gera o link público.

**Revisão sistemática**

```bash
cd pesquisa/02_revisao_sistematica
python 02_recupera_autoria_crossref.py  # autoria via DOI
```

`01_busca_bases_abertas.py`, que regenera os números do PRISMA, foi escrito para
o **Google Colab** e começa com `!pip install` — não roda com `python` direto.
Cole-o em uma célula do Colab, como os scripts de `pesquisa/01_coleta_dados/`.

Os resultados variam conforme a data da busca, pois as bases são atualizadas
continuamente. A busca reportada na dissertação foi executada em 9 de julho de 2026.

---

## Atualização automática dos dados

O workflow `.github/workflows/atualiza-dados.yml` roda todo dia 15 (e pode ser
disparado manualmente na aba **Actions → Atualiza base de dados → Run workflow**).
Ele consulta a API do SIDRA/IBGE e:

- **Revisões:** se o IBGE revisou a produtividade de alguma safra já presente na
  base do painel, abre um **pull request** com o CSV atualizado (somente o campo
  revisado muda). O merge redeploya o painel publicado automaticamente.
- **Safra nova:** quando o SIDRA publica um ano que ainda não está na base:
  - com a coleta automática ativada (abaixo), o robô coleta as variáveis
    ambientais no Earth Engine (`software/automacao_github/coleta_gee_safra.py` — mesmas
    coleções e janelas de `pesquisa/01_coleta_dados/`) e inclui a safra completa no PR;
  - sem ela (ou se a coleta falhar), abre uma **issue** com o passo a passo
    manual via Google Colab.
- **Classificação climática:** consulta o Oceanic Niño Index do Climate
  Prediction Center (NOAA) e atualiza `pesquisa/dados/eventos_enso.json`, que o
  painel usa para a faixa de fase climática da safra alvo e para as barras de
  El Niño e La Niña do gráfico histórico. A classificação é por safra, e não
  por ano do calendário: a safra Y é El Niño ou La Niña quando o trimestre
  dezembro-fevereiro de Y pertence a um episódio da NOAA (5 ou mais trimestres
  seguidos com ONI ≥ +0,5 ou ≤ −0,5). Se a NOAA não responder, o arquivo
  existente é preservado e nenhum PR é aberto por isso.
- **Custos e preço da CONAB:** o levantamento de custos de produção da soja em
  Pedro Afonso (TO) é publicado a cada dois meses e alimenta o preço e o custo
  do simulador. O ciclo consolida os CSVs em
  `pesquisa/dados/conab/levantamento_atual.json` e propaga o resultado para o
  painel, a API e o aplicativo de uma vez — inclusive a praça, a data e a frase
  que diz onde o preço está na série histórica. Nada disso é literal no código:
  trocar o levantamento é trocar o CSV. O coletor **procura a fonte
  sozinho**: consulta o catálogo federal de
  dados abertos e a página do portal, e tenta as candidatas até uma delas
  ter o cabeçalho de uma planilha da CONAB — o que não for reconhecido é
  descartado, nunca gravado. `CONAB_CUSTOS_URL` continua valendo e vai na
  frente da fila, mas deixou de ser necessária. Se nada for encontrado, o
  workflow verifica quantos meses tem o levantamento em uso e abre uma
  **issue** quando ele passa de quatro meses.

  Os dois primeiros disparos reais, em 04/09/2026, disseram o que faltava
  saber. A página de custos do portal **não expõe link de arquivo algum** — é
  aplicação de painéis, e a varredura de links não tem o que encontrar. E o
  catálogo federal responde **HTTP 401**: passou a exigir chave de API. A chave
  é gratuita e sai em minutos no próprio <https://dados.gov.br>; guardada como
  secret `DADOS_GOV_API_KEY` do repositório, liga a descoberta pelo catálogo,
  que é o caminho mais estável dos dois. Sem ela, resta capturar o endereço da
  exportação pelo inspetor do navegador e defini-lo em `CONAB_CUSTOS_URL`.
- **O produto declara a própria idade.** A issue serve a quem mantém o
  repositório; o usuário do aplicativo não a vê. Por isso o painel e o
  aplicativo calculam, **a cada leitura**, quantos meses separam o levantamento
  em uso da data de hoje, e avisam em tela quando ele passa da cadência da
  CONAB. Passado um ano, o aviso muda de tom e pede que o preço seja tratado
  como referência histórica. A idade nunca é gravada em arquivo: um número
  congelado na geração já nasceria errado no dia seguinte. É o que impede este
  produto, aberto daqui a dois anos sem ninguém ter mantido nada, de exibir o
  preço de 2026 como se fosse o de hoje.
- **Cotação física diária, da praça mais próxima.** O padrão vem de
  levantamento bimestral e nunca chega em dia. A referência diária do produto
  é a cotação das praças do Pará na Agrolink: o aplicativo e o painel usam como
  padrão a da praça mais perto do município, quando há uma em dia, e o preço da
  CONAB quando não há. Até 14/11/2026 o produto também lia, como comparação, a
  cotação física por praça da Notícias Agrícolas. Desde 12/11/2026 o site exige
  um desafio do Cloudflare e barra acesso automático, e a fonte saiu do produto
  (issue #187).

  Desde o app 2.9.2 (16/11/2026), a tela Mercado e a legenda do preço no painel
  trazem também a referência oficial: o preço da soja em grão recebido pelo
  produtor no estado, média do mês, dos preços agropecuários que a CONAB
  levanta toda semana e publica abertos, sempre com o mês à vista. A coleta é
  diária (`precos-conab.yml`), com a verificação de certificado ligada, e
  grava em `pesquisa/dados/conab/` a soja dos cinco estados; a API só lê o
  arquivo (`precos_conab.py`). O preço padrão da simulação continua o do
  levantamento de custos, da mesma praça do custo.

  O primeiro diagnóstico real daquela fonte, em 04/09/2026, encontrou quatro praças e
  **nenhuma do Pará**: Sorriso (MT) a R$ 134,80, Rondonópolis (MT) a R$ 145,30,
  Paranaguá (PR) a R$ 162,00 e Rio Grande (RS) a R$ 161,00. Adotou-se Sorriso,
  a de interior mais bem posicionada na lista. O achado que importa é a
  distância para o padrão do produto: o levantamento da CONAB de março de 2026
  traz R$ 105,09, **28% abaixo** do interior do Centro-Oeste no mesmo dia — o
  que, numa lavoura de 55,3 sc/ha, são R$ 1.643 por hectare de diferença. É a
  medida concreta do que significa um preço de levantamento com seis meses, e a
  razão de o produto avisar a idade em tela e pedir o preço do produtor.
- **Os três números que decidem a margem são do produtor.** Produtividade,
  preço e custeio são o que o fazendeiro, o produtor rural e o técnico que usam
  este produto conhecem melhor que qualquer levantamento ou modelo: eles
  pesaram a carga, receberam o pagamento e pagaram as notas. Os três são
  editáveis no painel e no aplicativo, e o aplicativo os guarda com a data em
  que foram informados — digitar o próprio custeio e perdê-lo ao fechar o app é
  defeito, não economia de tela. O padrão existe para a tela abrir com algo
  plausível, e passa a ser exibido como comparação assim que houver número do
  produtor. A produtividade importa em especial: a estimativa sai da PAM, que
  esta pesquisa mostrou arredondar para sacas inteiras e travar em platôs, de
  modo que calcular a margem de quem colheu 65 sacas sobre as 55 registradas
  não serve a ninguém.
- **O preço é do produtor, e o aplicativo o guarda.** Custo é grandeza de
  levantamento; preço é grandeza de mercado. A CONAB publica a cada dois meses
  e o preço da soja muda todo dia, então nenhum padrão vindo de levantamento
  chega em dia, por melhor que seja a coleta. Quem sabe o preço é quem vendeu:
  o aplicativo guarda o valor informado com a data e passa a abrir com ele, e o
  padrão da CONAB vira ponto de partida. Passados 45 dias, pede confirmação —
  e o aviso de idade troca de assunto para o custo, que continua vindo do
  levantamento. A cotação do dia nas praças do Pará, da Agrolink, serve para o
  usuário julgar se o número no campo ainda faz sentido.

### Atualizar o levantamento da CONAB à mão (um comando)

Baixe as três planilhas em CSV do [Portal de Informações
Agropecuárias](https://portaldeinformacoes.conab.gov.br/custos-de-producao.html)
— série histórica de Pedro Afonso (TO), custo por município e produtividade por
município — e rode:

```bash
python software/automacao_github/atualiza_conab.py \
  --arquivo serie.csv --arquivo municipios.csv --arquivo produtividade.csv
```

O script identifica cada planilha pelo cabeçalho (o portal exporta tudo como
`dados.csv`), acrescenta o levantamento sem apagar a série, recusa conteúdo que
não seja planilha da CONAB, e chama
`software/automacao_github/gera_levantamento_conab.py`, que recalcula custo por
hectare, posição do preço na série e as legendas, e sincroniza as cópias de
emergência de `financas.py` e `app.py`. Não há número para editar à mão nem APK
para recompilar: as legendas do aplicativo vêm da API.

Duas regras que o gerador não deixa violar: preço e custo saem sempre do **mesmo
levantamento** (se a CONAB publicar custo sem divulgar preço, ele fica no último
com cotação em vez de misturar dois momentos), e as três planilhas têm de vir da
**mesma extração** (o custo variável por saca é conferido entre elas).

### Ativar a coleta automática no Earth Engine (configuração única)

1. Crie (ou reuse) um projeto no [Google Cloud](https://console.cloud.google.com)
   e registre-o para uso não comercial do Earth Engine em
   <https://code.earthengine.google.com/register> (gratuito para uso acadêmico).
2. No projeto, ative a API **Google Earth Engine** (APIs & Services → Enable APIs).
3. Crie uma *service account* (IAM & Admin → Service Accounts → Create service
   account) com o papel **Earth Engine Resource Writer**.
4. Gere uma chave JSON para essa conta (aba Keys → Add key → Create new key →
   JSON) e baixe o arquivo.
5. No GitHub: **Settings → Secrets and variables → Actions → New repository
   secret**, nome `GEE_SERVICE_ACCOUNT_JSON`, valor = todo o conteúdo do JSON.

Com o secret configurado o ciclo fica completo e **sem intervenção humana**: o
SIDRA é vigiado mensalmente, revisões e safras novas viram um PR que o próprio
robô mergeia na sequência, e o merge redeploya o painel publicado. O PR fica
como registro auditável de cada atualização; para desfazer uma, use
`git revert` no commit correspondente. Para voltar ao merge manual, remova o
passo "Mergeia o PR automaticamente" do workflow.

Antes do merge, o próprio workflow roda os testes do repositório com os dados
novos (o PR aberto pelo Actions não dispara o workflow de testes); se algum
falhar, o PR fica aberto e uma issue avisa. Desde 14/11/2026 não há mais
exceções ao merge automático: quando a revisão do IBGE muda as métricas de
validação da base do produto, ou a CONAB revisa um levantamento já publicado, o
PR entra do mesmo jeito e uma issue lembra de atualizar os números que a
subseção 4.9 da dissertação e o Anexo 01 citam. A base congelada da dissertação
(Tabela 6) não passa por este ciclo e não muda.

### O app vivo: o que roda sozinho

| O quê | Quando | Workflow |
|---|---|---|
| Base do IBGE dos cinco estados, satélite da safra nova, El Niño, CONAB | todo dia 15, com merge automático | `atualiza-dados.yml` |
| Janela de plantio: portaria do calendário de semeadura e tábua do ZARC. O calendário passa sozinho para a safra nova quando o Diário Oficial publica a portaria; a tábua do ZARC, quando o Ministério a publica (até lá, segue a anterior, e o app e o painel dizem isso). Uma portaria da mesma safra que altere o calendário vira issue para conferir | toda segunda-feira, com testes e merge automático; issue quando a coleta falha | `plantio.yml` |
| Conferência da safra nova (projeção e ONI) | todo dia 20, com merge automático | `confere-safra-nova.yml` |
| Preço da soja recebido pelo produtor, da CONAB: média do mês por estado e semana a semana por município, nos cinco estados | todo dia, com testes e merge automático quando há dado novo; issue quando a coleta falha | `precos-conab.yml` |
| Fontes externas (cotações, Agrolink, Open-Meteo, INMET, IBGE, API) e o certificado do portal da CONAB | todo dia; abre issue quando algo falha | `monitor-fontes.yml` |
| Release, APK e AAB assinados, DOI no Zenodo e envio à Google Play | a cada merge que sobe a versão do app (`versionName`) | `publica-versao.yml`, `publica-apk.yml`, `registra-doi.yml` |
| Imagens da ficha da loja: oito capturas de celular e a imagem de destaque, desenhadas com as telas reais da versão e as respostas da API do dia (testes `loja_*` de `CapturasDeTelaTest`), anexadas ao Release e enviadas à ficha da Google Play, com as imagens de antes guardadas no Release. Sem as 8 telas (uma fonte que não respondeu), a ficha fica com as imagens de antes; para refazer só as imagens de uma versão: **Actions → Publica APK assinado → Run workflow**, com a etiqueta e "só as imagens" | a cada versão nova, logo depois do envio do pacote | `publica-apk.yml` (job `imagens-da-loja`) |
| Análise de segurança do código (CodeQL), do Python e dos workflows | em cada pull request, num push na `main` e toda semana; os alertas ficam em Security → Code scanning | `codeql.yml` |
| Versões novas das actions dos workflows (Dependabot), num único pull request que roda os testes e o CodeQL; o merge é manual. Os workflows que rodam em push para qualquer branch ignoram as branches `dependabot/**`, porque nelas o GitHub não entrega os segredos; a conferência do painel, que não usa segredos, roda nelas também | uma vez por mês | `.github/dependabot.yml` |
| Vigia da API e do painel: mede em quanto tempo a API responde e visita o painel, acordando-o se estiver dormindo; deixa um aviso quando encontra um dos dois dormindo | pedidas a cada 10 min e a cada 4 h; na prática, 3 a 4 vezes por dia cada uma (ver abaixo) | `mantem-api-acordada.yml`, `mantem-painel-acordado.yml` |

A base nova chega ao aplicativo pela API, que o Render publica a cada merge na
`main`, sem versão nova do app. Versão nova só sai quando o código do app muda
e a versão sobe.

O GitHub não garante o horário das rotinas agendadas, e neste repositório elas
atrasam horas: de 6 a 16/11/2026, a rotina pedida a cada 10 minutos rodou 41
vezes em 10 dias, e a pedida a cada 4 horas, 3 vezes por dia. Para as coletas o horário não
importa. Para o painel importa, porque o Streamlit o põe para dormir depois de
horas sem visita: por isso as duas rotinas de vigia fazem a visita, cada uma no
seu agendamento, e antes de uma apresentação vale disparar à mão **Actions →
Mantém o painel acordado → Run workflow**.

**Envio à Google Play (configuração única):** no Google Cloud, crie uma conta de
serviço com uma chave JSON; no Play Console (**Usuários e permissões**), convide
o e-mail dessa conta com permissão para lançar versões do app; no GitHub
(**Settings → Secrets and variables → Actions**), crie o segredo
`PLAY_SERVICE_ACCOUNT_JSON` com o conteúdo do JSON. Sem o segredo, o `.aab` fica
anexado ao Release para o envio manual.

A versão nova vai para a faixa mais alta em que o app já tem versão lançada: no
teste fechado, enquanto o app está no teste fechado; em produção, depois da
primeira versão de produção. O envio nunca sobe de faixa sozinho: conta pessoal
nova não lança em produção antes de um teste fechado com 12 testadores por 14
dias, e a primeira versão de produção é lançada pelo Play Console. Para fixar
uma faixa, crie a variável `PLAY_FAIXA` (`internal`, `alpha`, `beta` ou
`production`).

Quando a loja recusa um envio, o log diz o que ela respondeu, quais faixas o app
tem e o que fazer. Para reenviar o `.aab` de um Release já publicado, sem
compilar de novo: **Actions → Envia à Google Play → Run workflow**, com a
etiqueta (por exemplo, `v2.6.0`) e, se quiser, a faixa. Sem a etiqueta, o
workflow só lista as faixas do app na loja.

A ficha da loja (nome, breve descrição e descrição completa em português) vem
de `software/aplicativo_mobile/loja/textos_da_loja.txt`. O merge na `main` que
muda esse arquivo atualiza a ficha sozinho; numa branch, o log do workflow
**Envia à Google Play** mostra o que mudaria. Edite a ficha no arquivo, não no
Play Console: uma edição feita só no Console é sobrescrita na próxima
atualização. Para conferir ou gravar na hora: o mesmo workflow, com a opção
**ficha** (`conferir` ou `atualizar`).

Para conferir a credencial na hora: **Actions → Atualiza base de dados →
Run workflow**, marque **"Testar a credencial do Earth Engine"** e rode. O log
deve terminar com "credencial e ativos do Earth Engine OK", sem alterar nada —
nesse modo os passos que consultam o SIDRA e a NOAA ficam desligados, para o
teste não abrir PR nem tocar na base.

### A base evolui; a dissertação não

O ciclo acima mantém `pesquisa/dados/` acompanhando as revisões do IBGE. Isso
significa que o `main` deste repositório pode divergir dos números impressos na
dissertação: se o IBGE revisar uma safra, a base muda e as métricas do painel
são recalculadas, enquanto as tabelas do texto continuam reportando o
levantamento vigente na época da escrita.

Para reproduzir exatamente os valores das tabelas da dissertação, use uma
**versão arquivada no Zenodo**, e não o `main`: o DOI de versão aponta para um
instantâneo imutável, enquanto o `main` é a versão viva do produto técnico. O
DOI do selo acima é o de conceito, que resolve sempre para a mais recente e
por isso não serve para fixar um estado; para isso use o DOI da versão — a
`v2.3.7` é `10.5281/zenodo.22343315`, e é a primeira a conter a base nacional
usada no artigo sobre a repetição na PAM.

Somente `pesquisa/dados/soja_para_painel.csv` (a base do painel e da API) é
atualizado, e safras posteriores a 2024 são acrescentadas a ele pela automação.
A base da dissertação, `pesquisa/dados/soja_para_mascarado_2001_2024.csv`, e a
base sem máscara permanecem congeladas: os scripts de `pesquisa/` leem delas, e
as Tabelas 5 e 6 se reproduzem também a partir do `main`. Até a separação, as
duas eram o mesmo arquivo, que crescia com a automação. Se o
MapBiomas ainda não tiver publicado a máscara do ano-alvo, usa-se a mais
recente disponível e o PR registra a aproximação.

*Atenção:* o GitHub pausa agendamentos de repositórios sem atividade por ~60
dias e envia um e-mail avisando; basta reativar na aba Actions.

---

## Testes automáticos

O workflow `.github/workflows/testes.yml` roda `pytest` a cada push e a cada
pull request. Para rodar localmente, da raiz do repositório:

```bash
pip install pytest pandas requests
python -m pytest software pesquisa/09_contagem_por_imagem/test_ciclo_retreino.py -q
```

São 113 testes em Python (14/11/2026), em `software/api_backend/` (preços,
mercado, tempo, avisos, estados, contador, validação das entradas),
`software/automacao_github/` (PAM, ENSO, CONAB, municípios, DOI),
`software/dashboard_web/` e `pesquisa/09_contagem_por_imagem/`. O mesmo
workflow compila o aplicativo e roda os testes de unidade em Kotlin. Dois
exemplos, cada um preso a um erro que já aconteceu:

- `software/automacao_github/test_atualiza_pam_paths.py` — os caminhos que a
  automação escreve são os que o painel lê.
- `software/dashboard_web/test_robustez_painel.py` — nenhum bloco `except` lê
  um nome que só o `try` cria (esse defeito derrubou o app publicado uma vez);
  a cópia do custo de referência no painel bate com a fonte da verdade em
  `financas.py`; e o `requirements.txt` do painel declara o que `financas.py`
  importa, em vez de depender de dependência transitiva.

---

## Metodologia, em resumo

- **Alvo:** produtividade municipal da soja (kg/ha), da PAM/IBGE (tabela 5457).
- **Janela:** novembro do ano anterior a maio do ano de colheita (ciclo da soja no Pará).
- **Máscara:** MapBiomas Coleção 10.1, classe 39 (soja), resolução 30 m.
- **Decomposição:** no recorte nacional, produtividade = tendência tecnológica +
  anomalia; os modelos preveem a anomalia, e a produtividade é reconstruída
  somando a tendência. No Pará, os modelos preveem o resíduo sobre o modelo de
  referência (subseção 6.2).
- **Validação:** *leave-one-year-out* — cada safra é prevista por um modelo treinado
  sem ela, simulando a previsão de um ano futuro e evitando vazamento temporal.
- **Baseline:** média histórica do município + tendência, sem clima nem NDVI.
  É o termo de comparação que revela se as variáveis ambientais agregam informação.

---

## Fontes de dados

| Fonte | Uso | Acesso |
|---|---|---|
| IBGE / PAM (SIDRA, tabela 5457) | produtividade municipal | aberto |
| MODIS MOD13Q1 | NDVI, EVI | aberto (GEE) |
| CHIRPS | precipitação | aberto (GEE) |
| ERA5-Land | temperatura, radiação, evapotranspiração | aberto (GEE) |
| MapBiomas Coleção 10.1 | máscara de soja e área plantada | aberto (GEE) |
| von Bloh *et al.* (2023) | base nacional | aberto (GitHub) |
| OpenAlex, Crossref | revisão sistemática | aberto |

---

## Uso de ferramentas de Inteligência Artificial

Conforme declarado no Apêndice A da dissertação, ferramentas de IA generativa
foram utilizadas como apoio na redação, na formatação e na implementação dos
scripts deste repositório. A concepção do tema, as decisões metodológicas, a
coleta dos dados e a interpretação dos resultados são de responsabilidade do
autor, que revisou e validou todo o material aqui publicado.

---

## Segurança

Como avisar de uma falha e como o projeto se protege estão em [`SECURITY.md`](SECURITY.md): os segredos (chave de assinatura, conta de serviço da Google Play, token do Zenodo) ficam nos segredos do GitHub Actions, cada workflow declara as permissões de que precisa, toda conexão confere o certificado do servidor, e o CodeQL (`codeql.yml`) analisa o Python e os workflows em cada pull request e toda semana, e o Dependabot abre por mês um pull request com as versões novas das actions.

## Licença

Código sob licença MIT. Os dados derivados de fontes públicas mantêm as
licenças de origem; cite as fontes originais ao reutilizá-los.

---

## Como citar o código e os dados

SANTOS, Maycon Lima dos. **Aplicação da Inteligência Artificial na Previsão da
Produtividade da Soja: códigos e dados**. Zenodo, 2026. Software.
DOI: 10.5281/zenodo.21285918. Disponível em: https://doi.org/10.5281/zenodo.21285918.
Esse DOI representa todas as versões e resolve sempre para a mais recente.
Para citar o estado exato usado no artigo sobre a repetição na PAM, use a
versão v2.3.7: DOI: 10.5281/zenodo.22343315.

## Notas das primeiras versões do produto

Registro do que as versões 2.0 do painel e 2.1.1 do aplicativo trouxeram. O
estado atual de cada um está em `software/dashboard_web/README.md` e em
`software/aplicativo_mobile/README.md`.

**Aplicativo 2.1.1**
- **API própria:** a previsão roda num servidor (FastAPI, no Render), e o aplicativo a consulta.
- **Interface nativa:** Android em Kotlin com Jetpack Compose, com animações e resposta tátil nos cartões.
- **Mapa:** interativo (Folium), enquadrado no recorte da base, com destaque do município selecionado e do comparado. O desenho usa apenas geometrias versionadas no repositório — contorno do estado (malha do IBGE) e rios (Natural Earth) —, sem camada de terceiros em tempo de execução e sem imagem de satélite: MODIS, CHIRPS, ERA5-Land e MapBiomas alimentam o modelo, não o fundo do mapa.
- **Sem conexão:** a estimativa e o resumo financeiro continuam disponíveis; cotações, tempo e mapa pedem Internet.

**Painel 2.0**
- **Navegação:** uma barra lateral leva às telas, sem abas, e a página se ajusta à largura do celular.
- **Código em módulos:** leitura dos dados, gráficos e temas em arquivos separados (`data/`, `ui/`). A cotação física (Notícias Agrícolas) aparece como comparação; a referência da simulação é o preço recebido pelo produtor no levantamento da CONAB, que é preço de porteira.
- **Parâmetros econômicos com fonte declarada:** o custo operacional vem do levantamento da CONAB para Pedro Afonso (TO), de março de 2026, e o Valor da Terra Nua da tabela da Receita Federal do exercício 2026, classe lavoura de aptidão boa. O preço recebido no mesmo levantamento, R$ 105,09 por saca, é o menor dos 13 levantamentos da praça desde março de 2023 (mediana R$ 116,91); o produto informa essa posição na série, para o padrão ser lido como cenário conservador e não como previsão de preço. São tabelas estáticas versionadas em `pesquisa/dados/`, não coleta em tempo real. Preço e custo são editáveis na interface, porque entram na conta da margem; o Valor da Terra Nua não, porque é referência fiscal (base de cálculo do ITR) e não preço de mercado — aparece como nota de contexto. A Receita Federal publica VTN para 13 dos 38 municípios; nos demais o painel informa que não há valor oficial.
- **Gráficos:** em Plotly, com as safras de El Niño e de La Niña marcadas no histórico e a tendência sobre a série de produtividade.
- **Resultado em palavras:** frases escritas por regras a partir do cálculo (lucro, prejuízo ou resultado indeterminado, com a faixa e o motivo). Não há modelo de linguagem no produto.
