# CloudWise AI Frontend

React 19 + TypeScript + Vite SPA for the CloudWise AI FinOps platform.

## Tech Stack

- **React 19** with TypeScript 6
- **Vite 8** for build tooling
- **Tailwind CSS 4** with custom dark theme
- **Recharts** for data visualization
- **Lucide React** for icons

## Development

```bash
npm install
npm run dev
```

The dev server runs on port 3000. Set `VITE_API_BASE_URL` to point to your backend.

## Build

```bash
npm run build
```

Output goes to `dist/` and is served by Nginx in production.

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | Backend API URL |
