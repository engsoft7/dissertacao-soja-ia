# AgroInteligência

**Inteligência agrícola baseada em dados, pesquisa científica e tecnologia.**

Plataforma de pesquisa e apoio à decisão para a cultura da soja, desenvolvida no contexto do Mestrado Profissional em Computação Aplicada (PPCA/UFPA). Integra dados agrícolas, sensoriamento remoto e variáveis meteorológicas para estudar e estimar a produtividade municipal.

<p align="left">
  <a href="https://agro.engsoft7.com.br/"><img alt="Painel web" src="https://img.shields.io/badge/Painel-Web-238B57?style=for-the-badge&logo=react&logoColor=white"></a>
  <a href="https://api.engsoft7.com.br/docs"><img alt="API FastAPI" src="https://img.shields.io/badge/API-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white"></a>
  <a href="https://play.google.com/store/apps/details?id=com.agrointeligencia.app&hl=pt"><img alt="Google Play" src="https://img.shields.io/badge/Android-Google_Play-34A853?style=for-the-badge&logo=googleplay&logoColor=white"></a>
  <a href="https://doi.org/10.5281/zenodo.21285918"><img alt="DOI" src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.21285918-2563EB?style=for-the-badge&logo=doi&logoColor=white"></a>
</p>

## Produtos

| Produto | Tecnologia | Acesso |
|---|---|---|
| Painel principal | React, TypeScript, Vite e Recharts | [agro.engsoft7.com.br](https://agro.engsoft7.com.br/) |
| API | Python e FastAPI | [Documentação interativa](https://api.engsoft7.com.br/docs) |
| Aplicativo | Android nativo, Kotlin e Jetpack Compose | [Google Play](https://play.google.com/store/apps/details?id=com.agrointeligencia.app&hl=pt) |
| Painel complementar | Streamlit | [soja-para.streamlit.app](https://soja-para.streamlit.app/) |

O painel React é a interface principal publicada. O Streamlit permanece como ambiente complementar de pesquisa, conferência e contingência.

## Funcionalidades

- Consulta de produtividade observada e estimativas experimentais por município.
- Histórico de safras e indicadores de validação dos modelos.
- Análises econômicas com referências de preço e custo identificadas.
- Mapas, informações meteorológicas, alertas e calendário de plantio.
- Consulta a informações do ZARC e simulação de cenários.
- Recursos móveis para planejamento e registros de campo.

**Limites de uso:** estimativas e cenários são experimentais e não substituem assistência técnica, dados oficiais atualizados ou avaliação agronômica local. Associação estatística não demonstra causalidade. Consulte no painel a fonte, a data e a incerteza de cada indicador.

## Dados e metodologia

O projeto integra fontes públicas e produtos documentados no repositório, incluindo:

- **IBGE/PAM:** produção, área colhida e rendimento municipal.
- **MODIS e MapBiomas:** sensoriamento remoto e uso e cobertura da terra.
- **CHIRPS e ERA5-Land:** precipitação e variáveis meteorológicas.
- **CONAB, INMET e MAPA:** referências de mercado, avisos e informações de plantio/zoneamento.

As bases têm calendários e níveis geográficos diferentes. Consulte os metadados, scripts e documentação antes de combinar ou interpretar séries. Preços regionais não devem ser tratados como cotações municipais.

## Estrutura do repositório

```text
.github/workflows/          automação, testes, auditorias e publicações
docs/                       documentação geral
pesquisa/                   dados, análises e materiais científicos
software/
  api_backend/              API FastAPI e serviços de dados
  dashboard_frontend/       painel web principal (React/TypeScript)
  dashboard_web/            painel complementar (Streamlit)
  aplicativo_mobile/        aplicativo Android (Kotlin/Compose)
  automacao_github/         scripts de automação e auditoria
CITATION.cff                metadados para citação
LICENSE                     licença do código
render.yaml                 configuração de implantação
requirements.txt            dependências Python compartilhadas
```

## Executar localmente

### Painel web

Requisitos: Node.js 22 ou superior e npm.

```bash
cd software/dashboard_frontend
npm install
npm run dev
```

Validar o build de produção:

```bash
npm run build
npm run preview
```

O build usa a API de produção por padrão. Para apontar a outro ambiente, configure `VITE_API_URL`.

### API e painel Streamlit

Requisitos: Python 3.11 e pip. Na raiz do repositório:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r software/api_backend/requirements.txt
```

O XGBoost fica separado das dependências da API: a versão 3.3+ reproduz os
resultados publicados, mas exige Python 3.12; a API de produção permanece em
Python 3.11 e não depende desse pacote. Para os experimentos que usam XGBoost,
crie um ambiente separado:

```bash
python3.12 -m venv .venv-pesquisa
source .venv-pesquisa/bin/activate
pip install -r requirements.txt -r requirements-pesquisa.txt
```

Iniciar a API:

```bash
cd software/api_backend
uvicorn api:app --reload
```

Iniciar o painel Streamlit (em outro terminal, com o ambiente virtual ativado):

```bash
cd software/dashboard_web
streamlit run app.py
```

A documentação interativa da API local fica em `http://127.0.0.1:8000/docs`; o Streamlit abre em `http://localhost:8501`.

### Android

Abra `software/aplicativo_mobile/` no Android Studio. Os workflows também compilam o aplicativo e executam os testes automatizados.

## Qualidade, publicação e segurança

- Os workflows em [GitHub Actions](https://github.com/engsoft7/agrointeligencia/actions) executam testes, análise estática e rotinas de atualização.
- O CodeQL analisa Python, GitHub Actions e Kotlin/Android; consulte os alertas na aba **Security**.
- Não publique tokens, chaves de assinatura, credenciais ou arquivos de ambiente.
- Para comunicar vulnerabilidades de forma responsável, siga [SECURITY.md](SECURITY.md).
- Consulte a [política de privacidade do aplicativo](https://engsoft7.com.br/agrointeligencia/politica-de-privacidade/).

Um workflow aprovado não substitui a validação funcional do serviço publicado. Após alterações, confira os testes, o deploy e os dados exibidos em produção.

## Citação e licença

Para citar o software e os materiais de pesquisa, use os metadados de [CITATION.cff](CITATION.cff) e o registro persistente: [10.5281/zenodo.21285918](https://doi.org/10.5281/zenodo.21285918).

O código é distribuído sob a licença [MIT](LICENSE). Dados, modelos, bibliotecas e materiais de terceiros permanecem sujeitos às respectivas licenças e condições de uso.

---

Desenvolvido por **Engsoft7** · [Site institucional](https://engsoft7.com.br/) · [Repositório](https://github.com/engsoft7/agrointeligencia)
