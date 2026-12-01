# Painel de estimativa da produtividade da soja — cinco estados

Produto técnico da dissertação *Aplicação da Inteligência Artificial na previsão
da produtividade da soja* (PPCA/UFPA).

## Acessar

Painel Streamlit de contingência: **<https://soja-para.streamlit.app>**.\n\n**Novo painel principal (React): <https://agrointeligencia-dashboard.onrender.com>**

Para executar localmente:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Abre em `http://localhost:8501`.

## O que o painel faz

- Estima a produtividade municipal da soja para a próxima safra, **sempre com a
  margem de erro** da validação temporal. No Pará ela é de ± 413 kg/ha (13,6% da
  média) na base do produto, que vai até a safra de 2025 e é a que o painel
  mostra; na base congelada da dissertação, até 2024, é de ± 416 kg/ha (13,9%).
- O estado se escolhe na barra lateral: o **Pará**, que é o recorte da
  dissertação, e, como extensão, **Mato Grosso**, **Maranhão**, **Tocantins** e
  **Rondônia**, cada um com sua base e série oficial (`software/api_backend/estados.py`).
  Preço e custo usam as praças da CONAB documentadas para cada estado; em
  Rondônia, a praça de referência é Sorriso (MT), sempre identificada na tela.
- Exibe os valores em **kg/ha** ou em **sacas de 60 kg por hectare (sc/ha)**,
  à escolha do usuário; a conversão é apenas de exibição, o modelo opera em kg/ha.
- Permite **simular cenários climáticos** (chuva e temperatura da safra). O
  cenário sai do efeito medido na base do estado: o quanto a produtividade fugiu
  da referência por 1% de chuva e por 1 °C, e só conta o que tem intervalo de
  confiança sem o zero. No Pará e em Mato Grosso nenhum dos dois passa, e o
  cenário não move a estimativa: é o achado da dissertação aparecendo no
  produto, e o painel diz isso ao usuário. No Maranhão a chuva passa.
- Mostra a **evolução da área de soja** do município (máscara MapBiomas) e
  oferece **download em CSV** da série do município e da base completa.
- Exibe o **mapa do estado selecionado**, com contorno do IBGE quando a malha
  está disponível. No Pará, também mostra os principais rios (Natural Earth).
  Cada município produtor é um ponto **dimensionado pela área plantada** e
  **colorido pela produtividade média** recente, com o selecionado destacado.
  O mapa é responsivo e a seleção pode ser feita pelo menu ou pelo ponto no mapa.
- Usa a **grafia oficial acentuada** dos nomes de município (IBGE) — a base
  bruta vem do GAUL, sem acentos.
- Na tela **Tempo na lavoura**, mostra o tempo agora, os avisos do INMET, a
  **janela de pulverização** das próximas 24 horas (critérios da Embrapa Soja,
  as mesmas regras do aplicativo, em `software/api_backend/tempo.py`), a
  previsão de 7 dias e a chuva contra a evapotranspiração dos últimos 7 dias.
  A previsão vem do Open-Meteo e não entra na estimativa de produtividade.
- Na tela **Janela de plantio**, mostra o calendário de semeadura e o vazio
  sanitário da portaria da SDA/MAPA em vigor para a região do município e as janelas do ZARC para o grupo de
  cultivar e o solo escolhidos, com as mesmas contas do aplicativo
  (`software/api_backend/plantio.py`). A coleta semanal troca de portaria e de
  tábua quando saem as novas, e o painel acompanha, inclusive no texto das fontes.
- Traz um **panorama ordenável dos municípios da base do estado selecionado**
  (produtividade recente, área e repetição na PAM) e um bloco **"Sobre este
  painel"** com metodologia, autoria, DOI e instrução de citação.
- Estima a **produção total** (toneladas e sacas = produtividade × área da base)
  e faz a **análise econômica** (receita, custo e margem por hectare). O custo operacional e o preço CONAB de fallback são vinculados à praça
  definida para o estado:
  Pedro Afonso (TO) como referência regional do Pará; Sorriso ou Primavera do
  Leste para Mato Grosso, conforme proximidade; Balsas para Maranhão; Pedro
  Afonso para Tocantins; e Sorriso (MT) como referência regional para Rondônia.
  Quando há cotação Agrolink da praça mais próxima atualizada nos últimos sete
  dias, ela é o preço padrão; sem cotação válida, o painel usa o preço recebido
  pela CONAB no levantamento da praça de referência. A fonte e a data aparecem
  na tela. O custo vem do levantamento CONAB, não de uma cotação diária. Ambos
  os campos são editáveis e devem ser ajustados ao orçamento real da fazenda. A margem operacional não desconta
  terra, impostos ou financiamento. O painel avisa quando o levantamento está
  envelhecido. Chicago aparece apenas como comparação de bolsa, nunca como
  preço recebido pelo produtor. O Valor da Terra Nua só é exibido onde há dado
  fiscal municipal oficial disponível; não é estimado nem entra na margem.
- Mostra a série histórica oficial (PAM/IBGE), destacando em vermelho as safras
  cuja produtividade repete exatamente o valor do ano anterior.
- Compara a repetição da série municipal com a média do próprio estado
  selecionado, sinalizando quando o dado oficial merece cautela.

## O que o painel deliberadamente NÃO faz

**Não projeta produtividade para dez anos à frente.** Uma projeção decenal exigiria
prever o clima de cada safra futura, o que os dados não permitem. Extrapolações
desse tipo, comuns em painéis agrícolas, produzem uma reta de crescimento de área
multiplicada por uma média fixa de produtividade — não uma previsão.

**Não usa amostragem aleatória para validar.** Como cada município aparece em
várias safras, um `train_test_split` aleatório coloca o mesmo município no treino
e no teste; o modelo memoriza sua média histórica e a métrica resultante é
otimista e inválida. Nos dados desta base, o split aleatório eleva o R² de −0,02
para 0,12 sem qualquer ganho real de capacidade preditiva. A validação aqui é
**leave-one-year-out**: cada safra é prevista por um modelo treinado sem ela.

## Limitação central

No recorte do **Pará**, as variáveis climáticas e espectrais não superam o modelo
de referência (histórico municipal + tendência): R² de 0,216 em ambos os casos.
A causa está documentada na seção 6.4 da dissertação — cerca de 40% das
transições interanuais da PAM nos municípios paraenses são valores repetidos, e
nenhum modelo recupera variação que não existe na variável-alvo. Esse resultado
não deve ser generalizado automaticamente para as outras quatro UFs: cada uma
tem base, validação e associação climática próprias.

Por isso o painel é honesto quanto ao que entrega: uma estimativa útil, com
incerteza declarada, e um diagnóstico da qualidade do dado que a sustenta.

## Estrutura

```
model.py   núcleo: baseline, correção climática, validação temporal, diagnóstico da PAM
app.py     interface Streamlit
```

Para atualizar a base com a safra corrente, use as rotinas de `../01_coleta_dados/`.
