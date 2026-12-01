# AgroInteligência

**Inteligência agrícola baseada em dados, pesquisa científica e tecnologia.**

Projeto de pesquisa e desenvolvimento vinculado à dissertação de Mestrado Profissional em Computação Aplicada (PPCA/UFPA), sobre previsão da produtividade municipal da soja com Aprendizado de Máquina. Integra dados públicos de produção agrícola, sensoriamento remoto, precipitação, temperatura e uso e cobertura da terra.

<p align="left">
  <a href="https://agro.engsoft7.com.br/"><img alt="Plataforma web" src="https://img.shields.io/badge/Plataforma-AgroIntelig%C3%AAncia-238B57?style=for-the-badge&logo=react&logoColor=white"></a>
  <a href="https://play.google.com/store/apps/details?id=com.agrointeligencia.app&hl=pt"><img alt="Google Play" src="https://img.shields.io/badge/Android-Google_Play-34A853?style=for-the-badge&logo=googleplay&logoColor=white"></a>
  <a href="https://api.engsoft7.com.br/docs"><img alt="API" src="https://img.shields.io/badge/API-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white"></a>
  <a href="https://doi.org/10.5281/zenodo.21285918"><img alt="DOI" src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.21285918-2563EB?style=for-the-badge&logo=doi&logoColor=white"></a>
</p>

**Endereços oficiais:** [Plataforma](https://agro.engsoft7.com.br/) · [API e documentação interativa](https://api.engsoft7.com.br/docs) · [Aplicativo Android](https://play.google.com/store/apps/details?id=com.agrointeligencia.app&hl=pt) · [Engsoft7](https://engsoft7.com.br/)

---

## Visão geral

O projeto reúne três componentes de produção:

| Componente | Tecnologia | Acesso |
|---|---|---|
| Painel web | React, TypeScript, Vite e Recharts | [agro.engsoft7.com.br](https://agro.engsoft7.com.br/) |
| API REST | Python e FastAPI | [api.engsoft7.com.br/docs](https://api.engsoft7.com.br/docs) |
| Aplicativo | Android nativo, Kotlin e Jetpack Compose | [Google Play](https://play.google.com/store/apps/details?id=com.agrointeligencia.app&hl=pt) |

O repositório também mantém o painel Streamlit de apoio à pesquisa e contingência, os dados e scripts de processamento, os materiais de auditoria e os artefatos científicos.

## Funcionalidades

- Consulta de produtividade observada e estimativas experimentais por município.
- Indicadores de validação do modelo e histórico de safras.
- Análises econômicas e referências de mercado.
- Visualização geográfica, informações meteorológicas e alertas.
- Calendário de plantio e consulta ao Zoneamento Agrícola de Risco Climático (ZARC).
- Simulação de cenários com base nas relações encontradas nos dados.
- Recursos móveis para planejamento, registros de campo e estimativa por componentes de rendimento.

As estimativas são ferramentas experimentais de apoio à decisão. Não substituem assistência técnica, dados oficiais atualizados, previsão meteorológica ou avaliação agronômica local. Resultados de simulação não demonstram causalidade.

## Dados e pesquisa

A pesquisa integra, entre outras fontes documentadas no projeto:

- **IBGE/PAM:** produção, área colhida e rendimento municipal.
- **MODIS:** observações por sensoriamento remoto.
- **CHIRPS:** precipitação.
- **ERA5-Land:** variáveis meteorológicas.
- **MapBiomas:** uso e cobertura da terra.
- **CONAB, INMET e MAPA:** referências econômicas, avisos meteorológicos e informações de calendário/zoneamento.

Os procedimentos, scripts, referências, critérios de validação e limitações devem ser consultados nos diretórios de pesquisa e nos documentos citados. A disponibilidade e a atualização de cada fonte dependem do respectivo provedor.

## Estrutura do repositório

```text
.
├── .github/workflows/          # Testes, auditorias, coleta e publicação
├── docs/                       # Documentação do projeto
├── pesquisa/                   # Dados, análises, referências e materiais científicos
├── software/
│   ├── api_backend/            # API FastAPI e serviços de dados
│   ├── dashboard_frontend/     # Painel web oficial (React/TypeScript)
│   ├── dashboard_web/          # Painel Streamlit de apoio/contingência
│   ├── aplicativo_mobile/      # Aplicativo Android (Kotlin/Compose)
│   └── automacao_github/       # Scripts de automação e auditoria
├── CITATION.cff                # Metadados para citação
├── LICENSE                     # Licença do código
├── render.yaml                 # Configuração de implantação da API
└── requirements.txt            # Dependências Python do projeto
```

## Executar localmente

### Painel web

Requisitos: Node.js 22 ou superior e npm.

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

O painel usa por padrão `https://api.engsoft7.com.br`. Para apontar a uma API de desenvolvimento, configure `VITE_API_URL` antes do build ou da execução.

### API

Requisitos: Python 3.11 e pip. Na raiz do repositório:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r software/api_backend/requirements.txt
cd software/api_backend
uvicorn api:app --reload
```

A documentação interativa do FastAPI fica em `/docs` na instância local. A preparação dos dados e modelos pode exigir tempo e recursos adicionais, conforme as instruções dos scripts e a disponibilidade das fontes.

### Aplicativo Android

Abra `software/aplicativo_mobile/` no Android Studio. A compilação e os testes automatizados também são executados pelos workflows do GitHub Actions.

## Qualidade e automação

Os workflows em `.github/workflows/` automatizam testes, análise estática, auditorias de dados e referências, verificação do painel, geração de artefatos Android e publicações. Consulte a aba [Actions](https://github.com/engsoft7/agrointeligencia/actions) para verificar o resultado mais recente de cada execução.

Antes de publicar alterações, valide ao menos o build do frontend e os testes correspondentes ao componente modificado. Não considere um deploy concluído apenas porque o commit foi enviado.

## Segurança e privacidade

- Não envie chaves, tokens, arquivos de assinatura ou credenciais para o repositório.
- Consulte [SECURITY.md](SECURITY.md) para comunicar vulnerabilidades de forma responsável.
- Leia a [política de privacidade do aplicativo](https://engsoft7.com.br/agrointeligencia/politica-de-privacidade/).
- Os dados locais do aplicativo e o tratamento realizado pela API estão descritos na documentação específica de cada componente.

## Citação acadêmica

Se utilizar o código, os dados ou os métodos deste projeto, consulte [CITATION.cff](CITATION.cff) e o registro persistente:

**DOI:** [10.5281/zenodo.21285918](https://doi.org/10.5281/zenodo.21285918)

## Licença

O código deste repositório é distribuído sob a licença [MIT](LICENSE), respeitadas as licenças e condições próprias dos dados, modelos, bibliotecas e materiais de terceiros utilizados.

---

Desenvolvido por **Engsoft7** · [Site institucional](https://engsoft7.com.br/) · [Repositório](https://github.com/engsoft7/agrointeligencia)
