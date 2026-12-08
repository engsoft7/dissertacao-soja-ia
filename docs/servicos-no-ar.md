# Como a API e o painel ficam no ar

Os dois serviços estão em planos gratuitos que desligam o app quando ele fica
sem uso. Cada um é mantido acordado por uma coisa diferente:

| Serviço | Endereço | Dorme depois de | Quem mantém acordado | Quem só vigia |
|---|---|---|---|---|
| API (Render) | api.engsoft7.com.br, agrointeligencia-api.onrender.com | 15 min sem acesso | **UptimeRobot**, monitor `agrointeligencia-api.onrender.com`, a cada 10 min | `mantem-api-acordada.yml` ("Vigia a API e o painel"), que mede o tempo de resposta |
| Painel (Streamlit Community Cloud) | soja-para.streamlit.app | algumas horas sem visita | **GitHub Actions**: `mantem-painel-acordado.yml`, com um navegador sem tela, mais a mesma visita chamada por `mantem-api-acordada.yml` | monitor `soja-para.streamlit.app` do UptimeRobot (ver abaixo) |

O UptimeRobot fica na conta mayconlimasan@gmail.com (entrar com o Google).

## O que não fazer

- **Não apagar o monitor da API no UptimeRobot.** O agendamento do GitHub
  Actions pede uma execução a cada 10 minutos, mas o GitHub só entrega de 6 em
  6 a 15 em 15 horas. Sem o UptimeRobot, a API volta a dormir e a primeira
  consulta depois disso espera de 30 a 60 segundos.
- **Não confiar no "100% no ar" do UptimeRobot para o painel.** O Streamlit só
  conta como visita uma sessão com o JavaScript rodando, e a tela de "app
  dormindo" também responde HTTP 200. Esse monitor não mantém o painel
  acordado nem percebe quando ele dorme. Quem avisa é o `mantem-painel-acordado.yml`,
  que deixa um aviso na execução quando encontra o painel dormindo.

## Antes de uma apresentação

Dispare à mão: Actions > "Mantém o painel acordado" > Run workflow. A API não
precisa: o UptimeRobot já a mantém acordada.
