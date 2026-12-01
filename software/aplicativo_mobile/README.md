# AgroInteligência

Aplicativo Android nativo, desenvolvido em Kotlin e Jetpack Compose, integrado à API REST FastAPI em `https://api.engsoft7.com.br`. As funções de campo, o caderno da safra e o contador de vagens mantêm recursos locais; as consultas agrícolas e os serviços online usam a API e suas fontes oficiais.

## Funcionalidades
- **Escolha do município:** o app reabre no último município escolhido; na primeira abertura pergunta qual é. A escolha é feita numa lista com busca (sem acento: "maraba" acha Marabá) ou pelo botão de localização, que acha a sede mais próxima entre os municípios da lista. Essa conta é feita no celular, e a posição não é guardada nem enviada (`Municipio.kt`, `Localizacao.kt`).
- **Resumo Agronômico:** Visualize as expectativas de rendimento por hectare e estimativas de performance (em sacas) para o município selecionado.
- **Simulador Climático:** Altere fatores de temperatura e precipitação para explorar cenários baseados nas associações observadas nos dados; os resultados não representam causalidade nem previsão meteorológica.
- **Viabilidade Financeira:** Projeções financeiras como margem de lucro por hectare e retorno sobre o custo com base em cotações e custos de produção.
- **Estimativa no campo:** O produtor fotografa uma linha da lavoura e algumas plantas arrancadas, toca em cada planta e vagem para contar, e o app calcula a produtividade do talhão por componentes de rendimento (plantas/m² × vagens/planta × grãos/vagem × peso de mil grãos), em sacas e em reais. A área pode ser digitada ou medida marcando os cantos do talhão com o GPS. Na foto das vagens, o botão **Contar sozinho (teste)** roda no próprio celular, sem Internet, um contador treinado com a base YOLO POD (Xiang et al., 2023, *Plant Methods* 19:8, CC BY 4.0): um modelo dá o número de vagens e outro sugere as marcas, que o produtor confere tocando na foto. O contador foi treinado com fotos da China e ainda não foi conferido em lavouras do Pará, e a tela diz isso. As fotos e as marcas servem só à contagem: o app não guarda cópia delas. Até a 2.10.0, ele guardava cada foto marcada para o produtor exportar num .zip e ajudar a treinar o contador; a 2.10.1 tirou essa função, que servia mais a quem desenvolve o contador do que ao produtor, e apaga as fotos que tinham ficado guardadas. Os modelos ficam em `app/src/main/assets` e saem de `pesquisa/09_contagem_por_imagem/converte_para_celular.py`.
- **Tempo na lavoura:** No alto do Resumo, a temperatura de agora e se a hora é boa para pulverizar; o toque abre a tela completa, para a sede do município ou para a posição do GPS (arredondada a cerca de 1 km). Mostra o tempo agora (temperatura, sensação, umidade, vento e rajadas, índice UV pela escala da OMS, nascer e pôr do sol), os avisos meteorológicos do INMET que atingem o lugar, a janela de pulverização hora a hora nas próximas 24 h com a próxima janela boa, a previsão de 7 dias e a chuva dos últimos 7 dias contra a evapotranspiração de referência. A janela segue os critérios da Embrapa Soja (Adegas e Gazziero, 2020, *Tecnologias de produção de soja*, cap. 12): até 30 °C, umidade acima de 60%, vento de 3 a 8 km/h (até 10 km/h só com ponta antideriva) e sem chuva nas 2 horas seguintes, com o vento de 10 m reduzido a 2 m pelo perfil da FAO-56. A previsão vem direto do Open-Meteo (CC BY 4.0), sem depender da API acordar; os avisos passam pela API (`/api/avisos`), que reduz a lista do INMET do país inteiro aos do lugar. Sem rede, a tela mostra a última previsão baixada, com a hora. A previsão do tempo não entra na estimativa de produtividade, que usa o clima observado das safras. As contas estão em `TempoCalculo.kt`.
- **Janela de plantio:** No Resumo, um cartão diz até quando a semeadura é permitida e o risco do ZARC hoje; o toque abre a tela completa. O calendário de semeadura e o vazio sanitário vêm da portaria da SDA/MAPA em uso (em novembro de 2026, a nº 1.579/2026), na região do estado em que o município fica (no Pará e no Maranhão o estado se divide em regiões, pelas listas de municípios da portaria). O risco climático vem da tábua de risco do Zoneamento Agrícola de Risco Climático (ZARC), dado aberto do Ministério da Agricultura: para o grupo de cultivar (I, II ou III) e a classe de água disponível no solo (AD1 a AD6) que o produtor escolhe, as janelas de 20, 30 e 40% de risco, decêndio a decêndio, numa linha do tempo de julho a junho, com o que fica fora do calendário marcado. Fora do calendário, plantar soja é proibido; fora do ZARC, é permitido, mas sem o Proagro e sem boa parte do crédito rural, e a tela mostra as duas regras sem decidir pelo produtor. Os dados vêm da API (`/api/plantio`), que os lê de `pesquisa/dados/plantio/` (conferidos toda semana por `coleta_plantio.py`, que passa para a portaria e a tábua novas quando elas saem); a escolha do grupo e do solo fica no aparelho e vale sem rede. As contas estão em `PlantioCalculo.kt`; os textos, em `res/values/strings.xml`.
- **Caderno da safra:** no Resumo, o caderno onde o produtor anota o plantio (cultivar e área), os insumos e as operações com o custo, a colheita e as vendas, por safra. O resumo mostra o custo por hectare e por saca colhida, a produtividade colhida ao lado da estimativa do app para o município, o preço médio de venda, o que falta vender e o resultado (vendas menos custos lançados). Cada data de plantio é conferida com o calendário de semeadura da portaria e com o ZARC do grupo e do solo escolhidos na janela de plantio. Os lançamentos ficam só no celular (arquivo na pasta do app, sem backup) e saem apenas se o produtor exportar a planilha (.csv, com ponto e vírgula e vírgula decimal, que o Excel em português abre direto). As contas estão em `CadernoCalculo.kt`, com testes.
- **Resumo para compartilhar:** no Resumo, o botão de compartilhar gera uma página com a produtividade esperada e o último dado do IBGE, o preço da praça e o resultado estimado por hectare (com os números do produtor quando ele os informou), a janela de plantio e o caderno da safra, e a entrega ao compartilhamento do Android: como imagem de 1080 × 1350 (o WhatsApp a mostra inteira) ou como PDF de uma página A4. A mesma função desenha as duas (`Relatorio.kt`), com as fontes e a ressalva de apoio à decisão no rodapé; o arquivo fica no cache do app e só sai pelo compartilhamento.
- **Leitura em voz alta:** os botões "Ouvir o resumo" e "Ouvir o tempo" leem a tela com a voz do próprio Android (TextToSpeech), no idioma do aparelho, para quem está na lavoura com as mãos ocupadas ou lê com dificuldade. As frases trocam as abreviações (kg/ha, °C, 7h) por palavras; a leitura para ao trocar de tela, e o app avisa quando o aparelho não tem voz instalada. O texto não sai do celular pelo app. Está em `Fala.kt`, com testes.
- **Preço da soja (Mercado):** a cotação do dia nas praças do estado e Chicago em reais por saca, num gráfico de velas de 1 dia a 6 meses que funciona como o das ferramentas de bolsa: dois dedos aproximam e afastam, um dedo arrasta pelo período, dois toques (ou o botão "Período inteiro") voltam ao período inteiro, e tocar e segurar mostra uma cruz com a abertura, a máxima, a mínima e o fechamento da vela e o preço sob o dedo. A escala acompanha o que está na tela. As médias móveis de 9 e de 21 velas se ligam por um botão, e a escolha fica guardada; cada média usa as velas do período que a API manda, e a de 21 só começa na 21ª vela. O leitor de tela tem as mesmas ações (aproximar, afastar, período inteiro, vela anterior e seguinte). As contas estão em `GraficoVelasCalculo.kt`, com testes.
- **Alertas no celular:** pelo sino no alto da tela, o produtor liga o que quer receber por notificação: os avisos do INMET para o lugar da previsão, a próxima janela boa de pulverização (no máximo uma por dia, de dia, com ao menos 2 horas boas pelos critérios da Embrapa Soja) e o preço da saca numa praça do estado, quando a cotação do dia chega ao preço-alvo (avisa de novo só depois de a cotação cair abaixo dele). O próprio Android (JobScheduler) chama a conferência a cada 3 horas, com internet, mesmo com o app fechado; com tudo desligado, nada é agendado. A conferência usa as mesmas fontes das telas Tempo e Mercado e manda só o lugar da previsão (arredondado a ~1 km quando é o GPS) e o estado. O toque na notificação abre a aba do assunto. As regras de quando notificar estão em `AlertasCalculo.kt`, com testes; a conferência ponta a ponta é testada com Robolectric (`AlertasTest`).
- **Idioma do aparelho:** o app segue o idioma do celular, em português (o padrão) ou em inglês, com números e datas no formato de cada um ("1.234,5" e "14/11"; "1,234.5" e "Nov 14"); do Android 13 em diante, também dá para escolher o idioma só do app, nas configurações do sistema. Num aparelho em outro idioma, o app abre em português, a menos que o inglês esteja na lista de idiomas do aparelho. As frases que a API monta (fonte e avisos do preço e do custo, observação do plantio, legenda do mapa) vêm no mesmo idioma, pelo cabeçalho `Accept-Language` (`api_backend/idioma.py`); os avisos do INMET e a nota de um modelo do contador baixado seguem como as fontes publicam, em português. Preço em reais por saca de 60 kg nos dois idiomas. Os textos estão em `res/values/strings.xml` (português) e `res/values-en/strings.xml` (inglês), e os testes rodam com o português fixo (`qualifiers = "pt-rBR"` no Robolectric), mais os de `TempoTextosTest` e três capturas em inglês.
- **Integração Real-Time:** Conexão direta com modelo preditivo em FastAPI hospedado no Render, com dados atualizados pelas fontes MapBiomas, CHIRPS e ERA5-Land.

## Organização do código

Em `app/src/main/java/com/agrointeligencia/app/`, um arquivo por tela ou assunto:

| Arquivo | O que tem |
|---|---|
| `MainActivity.kt` | a atividade, o tema e o painel (`AgroDashboard`): abas, carga dos dados, cache, puxar para atualizar |
| `Resumo.kt` | atalho da Estimativa no campo, produtividade esperada da safra e simulador climático |
| `Viabilidade.kt` | receita, custo e margem com os números do produtor; resultado pelos dois rateios do custo |
| `Historico.kt` | gráfico da série do IBGE com a projeção e cartão por safra |
| `Mercado.kt`, `GraficoVelasCalculo.kt` | cotação do dia nas praças do estado, Chicago em reais num gráfico de velas com zoom, cruz e médias móveis (as contas no segundo arquivo) e, no Pará, a média estimada e a base mensal |
| `Estados.kt` | os cinco estados do produto: o Pará como sempre, e `?uf=` para os outros |
| `Sobre.kt` | aviso de não afiliação, fontes, preço e custo, métricas da validação |
| `Tempo.kt`, `TempoCalculo.kt` | tela Tempo na lavoura e as contas da janela de pulverização |
| `Caderno.kt`, `CadernoCalculo.kt` | caderno da safra: lançamentos, resumo, conferência do plantio e planilha |
| `Fala.kt` | leitura em voz alta: a voz do Android e as frases faladas do resumo e do tempo |
| `Relatorio.kt` | resumo para compartilhar: texto, desenho da página, PDF e imagem |
| `Alertas.kt`, `AlertasCalculo.kt` | alertas no celular: tela, agenda, conferência em segundo plano e notificações |
| `Plantio.kt`, `PlantioCalculo.kt` | janela de plantio: calendário da portaria, ZARC e as contas das janelas |
| `EstimativaCampo.kt`, `CampoCalculo.kt`, `ContadorVagens.kt`, `AmostrasTreino.kt`, `AtualizaContador.kt` | Estimativa no campo e contador de vagens |
| `Municipio.kt`, `Localizacao.kt` | escolha do município (lista e GPS) e leitura da posição |
| `Safra.kt`, `Pracas.kt` | qual safra mostrar e qual praça do Pará oferecer como preço |
| `Comum.kt`, `FontesOficiais.kt`, `ApiService.kt` | formatos e peças comuns, fontes com link, cliente da API |

## Requisitos
- Android 8.0 (API 26) ou superior.
- Conexão de Internet (a Estimativa no campo funciona sem ela).
- Localização só para medir a área com o GPS e, se o produtor pedir, para a previsão do tempo no lugar dele, com a tela aberta; a câmera é a do próprio celular, sem permissão de câmera. Para a previsão, a posição sai do celular arredondada a cerca de 1 km, para o Open-Meteo e para a API do produto (avisos do INMET); o rascunho da política de privacidade está publicada em [agrointeligencia/politica-de-privacidade](https://engsoft7.github.io/agrointeligencia/politica-de-privacidade/), e seu texto-fonte é [`loja/politica_de_privacidade.md`](loja/politica_de_privacidade.md).

## Publicação na Play Store
1. No Android Studio, vá em **Build > Generate Signed Bundle / APK**.
2. Crie ou selecione um **Keystore** com senha segura.
3. Gere um **Android App Bundle (AAB)** para upload.
4. Acesse o **Google Play Console**, crie uma nova aplicação ou selecione a existente.
5. Faça upload do AAB, preencha as informações de listagem (descrição, screenshots, classificação indicativa, política de privacidade, etc.). O ícone de 512 × 512 px que a loja pede está em `loja/icone_512.png`, desenhado com as mesmas camadas do ícone adaptativo (`res/drawable/ic_launcher_*.xml`); as capturas de tela atuais ficam na branch `capturas-de-tela`, geradas pelo workflow `capturas.yml`.
6. Defina a versão (versãoCode e versionName já atualizadas) e envie para revisão.
7. Após aprovação, o app estará disponível na Play Store.

## Compilação e Lançamento
1. Clone o repositório ou abra o projeto (diretório raiz do gradle).
2. Utilize o Android Studio para abrir o projeto.
3. Para compilar Release na Play Store, garanta as configurações de *Keystore* em seu `build.gradle` (Build > Generate Signed Bundle / APK).

AgroInteligência © 2026. Todos os direitos reservados.

## Arquivos de manutenção

Os scripts `patch_offline_flag.py`, `patch_system_bars.py` e `patch_theme.py`,
nesta pasta, e os de `ferramentas/` são edições pontuais em `MainActivity.kt` que
já foram aplicadas; não fazem parte da compilação e não devem ser rodados de
novo. Os três `patch_*.py` ficam aqui, e não em `ferramentas/`, porque constam
da tabela de hashes do depósito no INPI. O que cada um fez está em
[`ferramentas/README.md`](ferramentas/README.md).
