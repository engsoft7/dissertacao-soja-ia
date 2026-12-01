# Novo painel AgroInteligência

Frontend independente em React + TypeScript + Vite, integrado à API FastAPI existente. O painel Streamlit permanece intacto durante a validação e migração.

```bash
cd software/dashboard_frontend
npm install
npm run dev
npm run build
```

API padrão: `https://agrointeligencia-api.onrender.com`. Para trocar, configure `VITE_API_URL`. O build gera arquivos estáticos em `dist/`.
