# Plano de evolução técnica — AgroInteligência

Este plano orienta a evolução conjunta do aplicativo Android, dashboard, API,
dados e modelos. A branch de evolução não altera a publicação em produção.
Cada entrega deve ser pequena, rastreável e acompanhada de teste automatizado.

## Diagnóstico e prioridades

### P0 — confiabilidade dos resultados e segurança agronômica

- **Contador de vagens:** o modelo embutido deriva do YOLO POD e ainda não tem
  validação representativa em lavouras do Pará. Manter a conferência humana
  obrigatória. Só liberar contagem automática após conjunto de teste regional
  independente, protocolo documentado, número mínimo de fotos por condição e
  métricas de erro por imagem/planta; medir também desempenho em fotos escuras,
  borradas e diferentes cultivares. Não usar fotos de treino no teste.
- **Previsão de produtividade:** preservar a validação temporal por safra e a
  comparação explícita com o baseline histórico municipal + tendência. Os
  resultados atuais não demonstram ganho consistente das variáveis ambientais
  no Pará. Não promover outro modelo nem alegar maior precisão sem validação
  temporal aninhada e avaliação externa/espacial.
- **Convergência do MLP no deploy — corrigida e coberta por CI:** o aviso
  observado em 02/12/2026 ocorria em uma dobra da validação temporal do
  Maranhão. O diagnóstico comparou `max_iter=800` e `1600` nos cinco estados.
  Com 1600, os avisos caíram de 1 para 0; Pará, Mato Grosso, Tocantins e
  Rondônia mantiveram as mesmas métricas. No Maranhão, o RMSE mudou de
  411,0646 para 411,1589 kg/ha (+0,0943) e o R² de 0,326775 para 0,326466,
  diferença pequena, registrada para transparência. O ajuste preserva
  `early_stopping` e a semente. O workflow de testes agora reprova se voltar
  a ocorrer aviso com 1600 iterações.
- **Qualidade da variável-alvo:** sinalizar repetição de produtividade PAM/IBGE
  e sua influência na avaliação. Não tratar R² ou RMSE como prova de utilidade
  agronômica isoladamente.
- **Dados de entrada:** validar esquema, unidade, cobertura temporal, códigos
  IBGE, duplicatas, valores ausentes e datas antes de publicar uma base. Falha
  de coleta deve preservar a última base válida e gerar alerta observável.

### P1 — operação da API e do dashboard

- Adotar verificações de saúde para dependências externas, idade dos dados,
  disponibilidade dos cinco estados e tempo de resposta dos endpoints críticos.
- Distinguir indisponibilidade temporária, dado desatualizado e ausência real de
  cobertura; nunca substituir silenciosamente um dado ausente por zero.
- Manter cache com limites explícitos e fallback para último dado válido, com
  timestamp/fonte visíveis ao usuário.
- Alinhar documentação, OpenAPI, dashboard e aplicativo com a lista oficial de
  estados configurada em `software/api_backend/estados.py`.
- Testar endpoints por estado, idioma, ausência de arquivos e falhas de
  provedores, além dos testes unitários já existentes.

### P1 — continuidade dos dados do produtor no Android

- O Caderno da Safra permanece local e sem backup automático, em respeito à
  política de privacidade atual.
- **Implementado nesta branch:** exportação de backup JSON pelo seletor de
  documentos do Android e restauração escolhida pelo usuário; validação
  estrutural dos campos antes da desserialização, versão, aplicativo, data,
  limites de tamanho/quantidade, datas, valores finitos e IDs duplicados;
  confirmação explícita antes de substituir os lançamentos atuais. A gravação
  local usa arquivo temporário sincronizado e substituição atômica, sem ignorar
  falha de gravação. O CSV continua disponível para planilhas. O backup
  permanece local e não é enviado à nuvem.
- **Testes adicionados:** ida e volta preservando campos, versão desconhecida,
  IDs duplicados, arquivo incompatível, limite de tamanho, campos ausentes ou
  com tipo incorreto e gravação/substituição do arquivo com Robolectric.
  O workflow Android já concluiu com sucesso na revisão anterior; a nova rodada
  que inclui estas correções deve concluir antes de fechar a entrega.
- **Ainda pendente:** testes instrumentados em aparelho real, migração de
  versões antigas do JSON e recuperação assistida de arquivo corrompido.
  Fotos e preferências não fazem parte deste backup.

### P2 — evolução analítica

- Avaliar séries intra-safra, fenologia, Sentinel-1/2 e umidade do solo como
  hipóteses de pesquisa, não como melhorias presumidas.
- Comparar modelos com o baseline em validação temporal e espacial, ablação de
  variáveis, intervalos de incerteza e análise por estado/município.
- Publicar métricas, tamanho/amostragem do conjunto de teste, limitações e
  versão dos dados junto de cada modelo.

## Portões obrigatórios antes de produção

1. Testes Python: `python -m pytest software pesquisa/09_contagem_por_imagem/test_ciclo_retreino.py -q`.
2. Android: `./gradlew --no-daemon testDebugUnitTest assembleDebug` em
   `software/aplicativo_mobile`.
3. CodeQL e verificações de dependências/workflows sem alertas novos críticos.
4. Testes de contrato e smoke tests da API para PA, MT, MA, TO e RO.
5. Verificação visual e funcional do dashboard em desktop e celular.
6. Conferência de fontes, datas, unidades, mensagens de incerteza e idioma.
7. Revisão humana do Pull Request. Nenhuma publicação ou envio à Google Play
   deve ocorrer automaticamente a partir desta branch.

## Critério de conclusão

Uma melhoria só é considerada concluída quando existe implementação, teste que
falha antes e passa depois, evidência do resultado do CI e documentação
atualizada. Melhorias que dependam de dados de campo ou credenciais de produção
ficam explicitamente como pendência, sem simular validação que não ocorreu.
