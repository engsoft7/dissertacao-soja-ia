# Auditoria de rastreabilidade dos artigos submetidos

**Escopo:** confronto entre os quatro manuscritos submetidos à conferência e os arquivos atualmente versionados neste repositório.  
**Regra de preservação:** os PDFs e DOCX submetidos não são alterados por esta auditoria.

## 1. Revisão sistemática

### O que foi conferido
- A planilha `pesquisa/02_revisao_sistematica/estudos_triados.csv` contém 70 registros triados e 53 decisões de inclusão (`DECISAO=S`).
- A distribuição agregada de 2023 a 2025 soma 32 estudos entre os 53 incluídos.
- A codificação reexecutável está em `03_codifica_estudos.py`; ela lê título e resumo, não substitui a codificação original feita nos textos completos.
- As contagens reproduzíveis por essa codificação incluem: recorrentes 42%, CNN 38%, Random Forest 34%, variáveis climáticas 43%, RMSE 34% e MAE 19%. Os percentuais são arredondados para o inteiro mais próximo.

### Limitação metodológica que permanece registrada
O script de busca atualmente versionado consulta **quatro fontes**: OpenAlex, Crossref, Semantic Scholar e arXiv. A descrição do manuscrito submetido menciona OpenAlex e Crossref. O repositório não contém o arquivo bruto integral de resultados da busca original que permita comprovar quais fontes efetivamente produziram os totais do fluxograma PRISMA (4.000 identificados, 1.278 duplicatas e etapas subsequentes).

Por isso, não se declara que o script atual reproduz a busca original. A diferença fica registrada para transparência; não se altera o manuscrito já submetido nem se inventa uma origem para os números. Para fechar essa lacuna em uma versão futura, seria necessário recuperar os arquivos brutos e o registro da execução original.

### Arquivos relacionados
- `02_revisao_sistematica/01_busca_bases_abertas.py`: implementação atualmente versionada da busca em quatro fontes.
- `02_revisao_sistematica/03_codifica_estudos.py`: recodificação reprodutível por título e resumo.
- `02_revisao_sistematica/04_confere_anos_crossref.py`: conferência de anos; contém séries históricas de comparação da dissertação, que não devem ser confundidas com uma nova contagem do artigo.
- `02_revisao_sistematica/estudos_triados.csv`: base versionada dos 70 registros triados.

## 2. Artigo AgroInteligência

Os principais resultados confrontados com a documentação e os scripts do repositório incluem:
- projeção estadual de 4,29 Mt comparada à PAM/IBGE de 4,37 Mt;
- avaliação de preços, janela meteorológica e contador de vagens;
- avaliação do contador em 218 imagens, com erro médio de contagem de 5,6%, precisão das marcas de 85% e revocação de 60%.

No código do aplicativo havia um comentário antigo que dizia 84% para as marcas, enquanto a documentação e a avaliação mais recente registravam 85% de precisão e 60% de revocação. O comentário foi alinhado à avaliação mais recente. A redação tecnicamente mais precisa é distinguir **precisão** de **revocação**, em vez de chamar ambos genericamente de “acerto”.

A conferência aqui é de consistência documental e de código; não equivale à reprodução integral de todos os experimentos e métricas.

## 3. Ajustes realizados no repositório

- Removido do script de busca um endereço de e-mail pessoal fixado no código. Se necessário, o contato do OpenAlex pode ser informado pela variável de ambiente `OPENALEX_MAILTO`.
- Atualizados os valores de comparação de Random Forest (34%) e MAE (19%) no script de codificação para refletir os percentuais do artigo e a recodificação atual.
- Corrigido o comentário legado de 84% no contador para 85%.
- Adicionado um validador automatizado para os números que podem ser recalculados com a planilha versionada.

## 4. O que esta auditoria não afirma

- Não afirma que os totais intermediários do PRISMA foram reproduzidos a partir de dados brutos, pois esses dados não estão versionados.
- Não afirma que todos os valores, tabelas, figuras, referências ou classificações geográficas dos artigos foram auditados linha a linha.
- Não altera nem substitui os artigos submetidos.
- Não presume que o método atual do repositório foi exatamente o método executado na preparação do manuscrito.

## 5. Integridade dos documentos submetidos

Os arquivos PDF/DOCX originais usados na comparação permanecem fora do escopo de edição. As alterações descritas neste documento são restritas a scripts, comentários, documentação e validação do repositório.

## 6. Conferência de 10 de dezembro de 2026 (artigos enviados ao NDAE em 9 de dezembro)

Os dois artigos enviados ao V Simpósio Internacional do NDAE, a revisão sistemática e o AgroInteligência, foram conferidos número a número contra o repositório. As 45 referências estão citadas no texto e cada citação tem a sua referência; os 32 DOIs abrem a obra certa (28 no Crossref e 4 no DataCite).

### Números que passaram a ter arquivo e script

| Número dos artigos | Onde está |
|---|---|
| Tabela 1 e Figura 3 da revisão: os 15 R² do melhor modelo e o desenho de validação de cada um | `02_revisao_sistematica/revisao_dez2026/r2_melhor_modelo.csv` e `tabela1_e_geografia.py`; bloco `tabela1_e_geografia` de `resultados.json` |
| Cobertura geográfica dos 44 estudos | o mesmo script, a partir da coluna `pais` de `leitura_integral_48.csv` |
| Tabela 2 do AgroInteligência, repetição por estado da Amazônia Legal (PA 40,1%; MA 9,5%; MT 12,1%; RO 35,3%; TO 21,0%; juntos 17,9%) | `10_trabalhos_futuros/11_repeticao_amazonia_legal.py` e `repeticao_amazonia_legal.json` |
| Contador de vagens no celular: 218 fotos, erro relativo médio de 5,6%, precisão das marcas de 85% e revocação de 60% | ramo `modelo-contagem-vagens`, commit `1adb2a9b`, arquivo `celular/conferencia_no_celular.json`; é desse commit que o aplicativo baixa o modelo |

O fluxo `auditoria-rastreabilidade` refaz a Tabela 1, a Figura 3 e a cobertura geográfica a cada mudança na pasta da revisão e falha se o resultado mudar.

### Divergências encontradas

- **Revisão, Tabela 1.** Fathi et al. (2023) estava em "não informado", mas o resumo diz que o modelo foi treinado com 2019 e 2020 e avaliado em 2021. O estudo vai para "anos não vistos": não informado passa a 6 (0,63–0,88; mediana 0,73) e anos não vistos a 2 (0,79–0,82; mediana 0,81). O total (15 estudos; 0,63–0,96; mediana 0,79) não muda.
- **Revisão, cobertura geográfica.** O artigo diz que 18 estudos tratam só dos Estados Unidos. Esse número vinha de uma codificação por resumo que não ficou versionada e não se reproduz. Na leitura integral versionada são 22 só dos Estados Unidos, 3 dos Estados Unidos com outro país (Brasil, Índia e Uruguai) e 6 só do Brasil; o Brasil aparece em 8 estudos, e não em seis.
- **AgroInteligência, previsão do tempo.** O erro médio no vento vai de 2,6 a 4,6 km/h nas 12 estações (`10_trabalhos_futuros/valida_tempo_inmet.json`), e não de 3 a 4,5 km/h.

As versões corrigidas dos dois artigos ficam com o autor, e o reenvio ao simpósio depende dele. Os arquivos enviados em 9 de dezembro não foram alterados.

### O que continua sem prova no repositório

- Os totais do fluxograma PRISMA (4.000 identificados e as etapas seguintes), porque os dados brutos da busca original não estão versionados (seção 1).
- O artigo descreve duas bases (OpenAlex e Crossref), e o script de busca versionado consulta quatro.
- Na referência de Oikonomidis et al. (2022), o Crossref registra o número de artigo 2031822, e o artigo cita e2031823, que é o fim do DOI. A página da editora não abriu daqui, então a dúvida fica registrada sem correção.

### Registro do programa no INPI

O pedido nº 512026011767-4, de 1º de dezembro de 2026, declara o SHA-256 `6e0c757a…` do pacote `AgroInteligencia-INPI-d684c8818894.zip`. O hash confere com o pacote guardado pelo titular, e os 241 arquivos do pacote são idênticos aos do commit `d684c88`. A nota no início de `REGISTRO_INPI.md` registra esses valores.
