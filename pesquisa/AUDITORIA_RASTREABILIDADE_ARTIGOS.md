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
