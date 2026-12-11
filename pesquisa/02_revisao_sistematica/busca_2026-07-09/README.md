# Busca de 9 de julho de 2026

Estes são os arquivos da busca que deu origem ao fluxograma PRISMA da revisão. Estavam no Google Drive do autor, gravados no dia da busca, e foram trazidos para o repositório em 10 de dezembro de 2026.

| Arquivo | Gravado em (UTC) | O que é |
|---|---|---|
| `Triagem_2026-07-09.ipynb` | 09/07/2026 07:58 | Notebook executado no Colab, com a saída da execução |
| `prisma_numeros.json` | 09/07/2026 07:57 | Totais gravados pelo notebook |
| `triagem_rsl.csv` | 09/07/2026 07:58 | Os 1.182 registros que passaram na triagem automática |
| `triagem_refinada.csv` | 09/07/2026 08:02 | Os 70 estudos que seguiram para a leitura do resumo |

SHA-256 dos arquivos de dados:

```
f0c40b254acae07a6b9afc2bb6eefb6102ffc7efc8fb73375f434589fd782aef  prisma_numeros.json
a5e6280bae728a2550fed8e12408e158d7ed5e7897e396091f28f3e6b146a566  triagem_rsl.csv
cee7fdad3afaf7e5f7a954721cd31145fa15a17eb5094bf1f75b689cd5c9493c  triagem_refinada.csv
```

Os três arquivos de dados são cópias exatas dos originais. O notebook tem uma única mudança: o e-mail do autor, que o código passava ao OpenAlex e ao Crossref como `mailto`, foi retirado; a identificação de autoria do Colab (`authorship_tag`) também saiu dos metadados. O código e a saída da execução estão como foram gravados. O original, no Drive, tem SHA-256 `86826cd7da39e4287e58b4b5680ca82c144ef53a35caf3d1da84db4dabab259a`.

## O que os arquivos mostram

| Etapa | Registros | Fonte |
|---|---|---|
| Identificados | 4.000 | 4 consultas × 600 no OpenAlex + 4 × 400 no Crossref; o Semantic Scholar devolveu 0 nas quatro |
| Duplicatas removidas | 1.278 | por DOI e depois por título normalizado |
| Triados por título e resumo | 2.722 | 1.694 do OpenAlex e 1.028 do Crossref |
| Excluídos na triagem automática | 1.540 | 742 sem resumo e 798 sem termos de aprendizado de máquina, produtividade e cultura agrícola |
| Elegíveis | 1.182 | `triagem_rsl.csv` |
| Selecionados pelos critérios de escopo | 70 | `triagem_refinada.csv`, todos do OpenAlex |

Os 4.000 são o teto do próprio notebook: ele para em 600 registros por consulta no OpenAlex e em 400 no Crossref. O Semantic Scholar foi consultado, mas não devolveu nenhum registro; o código pula a página quando a API responde 429, por excesso de pedidos.

## Dos 1.182 aos 70

O código que gerou `triagem_refinada.csv` não foi guardado. A regra abaixo foi reconstruída em 10 de dezembro de 2026 e reproduz os 70 estudos sem sobra nem falta. Um estudo segue quando:

- cita soja (`soy`) no título ou no resumo;
- tem `yield` no título;
- tem `predict`, `forecast` ou `estimat` no título;
- nomeia no título uma técnica de aprendizado de máquina (machine learning, deep learning, neural, random forest, XGBoost, LSTM, CNN, artificial intelligence, support vector ou boost).

A prioridade da planilha também se reproduz: ALTA quando a soja está no título (47 estudos) e MEDIA quando está só no resumo (23). Os 70 são os mesmos de `../estudos_triados.csv`.

## Como conferir

```
python pesquisa/02_revisao_sistematica/busca_2026-07-09/confere_busca.py
```

O script confere a aritmética do fluxograma, a saída impressa pelo notebook, a regra de escopo e os números do artigo enviado ao NDAE. Ele sai com código 1 se algo não conferir. O fluxo `auditoria-rastreabilidade` o executa a cada mudança na pasta da revisão.

## Diferenças em relação a `../01_busca_bases_abertas.py`

O script da pasta de cima é outra versão do mesmo código, com as mesmas quatro consultas e o mesmo teto por consulta. O que foi executado em 9 de julho é o notebook desta pasta. Há duas diferenças: o notebook descarta registros sem ano antes de contar os identificados, e trata registros do OpenAlex sem fonte, que fariam o script de cima parar com erro.
