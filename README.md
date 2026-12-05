# AgroInteligência

**Inteligência agrícola baseada em dados, pesquisa científica e tecnologia.**

Plataforma de pesquisa e apoio à decisão para a cultura da soja. Desenvolvida no Mestrado Profissional em Computação Aplicada (PPCA/UFPA), integra dados agrícolas, sensoriamento remoto e informações meteorológicas para analisar e estimar a produtividade municipal.

<p align="left">
  <a href="https://agro.engsoft7.com.br/"><img alt="Painel web" src="https://img.shields.io/badge/Painel-Web-238B57?style=for-the-badge&logo=react&logoColor=white"></a>
  <a href="https://api.engsoft7.com.br/docs"><img alt="API FastAPI" src="https://img.shields.io/badge/API-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white"></a>
  <a href="https://play.google.com/store/apps/details?id=com.agrointeligencia.app&hl=pt"><img alt="Android-Google Play" src="https://img.shields.io/badge/Android-Google_Play-34A853?style=for-the-badge&logo=googleplay&logoColor=white"></a>
  <a href="https://soja-para.streamlit.app/"><img alt="Painel Streamlit" src="https://img.shields.io/badge/Painel-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white"></a>
  <a href="https://doi.org/10.5281/zenodo.21285918"><img alt="DOI" src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.21285918-2563EB?style=for-the-badge&logo=doi&logoColor=white"></a>
</p>

## Produtos

| Produto | Tecnologia |
|---|---|
| Painel principal | React, TypeScript, Vite e Recharts |
| API | Python e FastAPI |
| Aplicativo | Android nativo, Kotlin e Jetpack Compose |
| Painel complementar | Streamlit |

O painel web é a interface principal. O Streamlit oferece um ambiente complementar para pesquisa e conferência.

## Funcionalidades

- Consulta de produtividade observada e estimativas por município.
- Histórico de safras e indicadores de validação dos modelos.
- Análises econômicas com referências de preços e custos.
- Mapas, dados meteorológicos, alertas e calendário de plantio.
- Informações do ZARC e simulação de cenários.
- Recursos móveis para planejamento e registros de campo.

**Limitações:** estimativas e cenários são experimentais e não substituem assistência técnica ou avaliação agronômica local. Associação estatística não comprova causalidade. Consulte no painel a fonte, a data e a incerteza de cada indicador.

## Dados e metodologia

O projeto utiliza fontes públicas, incluindo:

- **IBGE/PAM:** produção, área colhida e rendimento municipal.
- **MODIS e MapBiomas:** sensoriamento remoto e uso e cobertura da terra.
- **CHIRPS e ERA5-Land:** precipitação e variáveis meteorológicas.
- **CONAB, INMET e MAPA:** mercado, avisos meteorológicos e informações de plantio e zoneamento.

As bases possuem calendários e escalas geográficas diferentes. Consulte os metadados e a documentação antes de combinar séries; preços regionais não representam necessariamente cotações municipais.

## Estrutura do repositório

```text
.github/workflows/          automações, testes e publicações
docs/                       documentação
pesquisa/                   dados e materiais científicos
software/
  api_backend/              API FastAPI
  dashboard_frontend/       painel web (React/TypeScript)
  dashboard_web/            painel complementar (Streamlit)
  aplicativo_mobile/        aplicativo Android (Kotlin/Compose)
  automacao_github/         scripts de automação
CITATION.cff                metadados para citação
LICENSE                     licença do código
render.yaml                 configuração de implantação
requirements.txt            dependências Python compartilhadas
```

## Executar localmente

### Painel web

Requisitos: Node.js 22+ e npm.

```bash
cd software/dashboard_frontend
npm install
npm run dev
```

Para validar a versão de produção: `npm run build` e `npm run preview`. Por padrão, o build utiliza a API de produção; configure `VITE_API_URL` para outro ambiente.

### API e Streamlit

Requisitos: Python 3.11 e pip.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r software/api_backend/requirements.txt
```

Inicie a API:

```bash
cd software/api_backend
uvicorn api:app --reload
```

Em outro terminal, com o ambiente virtual ativado, inicie o Streamlit:

```bash
cd software/dashboard_web
streamlit run app.py
```

A API local fica em `http://127.0.0.1:8000/docs` e o Streamlit em `http://localhost:8501`.

**Experimentos com XGBoost:** a versão 3.3+ exige Python 3.12 e ambiente separado. Na raiz do repositório:

```bash
python3.12 -m venv .venv-pesquisa
source .venv-pesquisa/bin/activate
pip install -r requirements.txt -r requirements-pesquisa.txt
```

### Android

Abra `software/aplicativo_mobile/` no Android Studio. Os workflows do GitHub também compilam o aplicativo e executam testes automatizados.

## Qualidade e segurança

- [GitHub Actions](https://github.com/engsoft7/dissertacao-soja-ia/actions) executa testes, análises e automações.
- [CodeQL](https://github.com/engsoft7/dissertacao-soja-ia/security/code-scanning) analisa Python, GitHub Actions e Kotlin/Android.
- Não publique tokens, credenciais, chaves de assinatura ou arquivos de ambiente.
- Para reportar vulnerabilidades, consulte [SECURITY.md](SECURITY.md).
- Consulte a [política de privacidade do aplicativo](https://engsoft7.com.br/agrointeligencia/politica-de-privacidade/).

A aprovação dos workflows não garante, isoladamente, o funcionamento correto em produção; confira também o deploy e os serviços publicados.

## Citação e licença

Para citar o projeto, utilize [CITATION.cff](CITATION.cff) e o registro persistente [10.5281/zenodo.21285918](https://doi.org/10.5281/zenodo.21285918).

O código é distribuído sob a licença [MIT](LICENSE). Dados, modelos, bibliotecas e materiais de terceiros seguem suas próprias licenças e condições de uso.

---

Desenvolvido por **Engsoft7** · [Site institucional](https://engsoft7.com.br/)
