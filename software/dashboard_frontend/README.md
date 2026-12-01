# Painel web AgroInteligência

Frontend oficial em React, TypeScript e Vite, integrado à API REST em FastAPI. O painel Streamlit permanece no repositório como implementação complementar para pesquisa e auditoria; não é o endereço principal da plataforma publicada.

## Requisitos

- Node.js 22 ou superior
- npm

## Desenvolvimento

```bash
cd software/dashboard_frontend
npm install
npm run dev
```

## Build e pré-visualização

```bash
npm run build
npm run preview
```

O build gera os arquivos estáticos em `dist/`. A publicação de produção é feita pelo serviço estático do Render.

## API

O endereço padrão é [https://api.engsoft7.com.br](https://api.engsoft7.com.br). Para desenvolvimento, homologação ou testes contra outra instância, configure a variável `VITE_API_URL`.

As consultas da API não são armazenadas pelo service worker. O cache offline cobre apenas a estrutura estática do painel; previsões, mercado, clima e demais dados dinâmicos exigem conexão.
