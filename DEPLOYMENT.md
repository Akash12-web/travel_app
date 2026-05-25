# Deployment

This project is now prepared to deploy as a single Docker web service:

- FastAPI serves the API under `/api/v1/*`.
- FastAPI serves the built React/Vite frontend from `/`.
- `/api/health` is the deployment health check.
- API keys are environment variables, not code defaults.

## Local Production Check

Build and run the same container used in production:

```bash
docker build -t jatayuvai-travel-planner .
docker run --rm -p 8000:8000 --env-file .env jatayuvai-travel-planner
```

Then open:

- UI: `http://localhost:8000`
- API health: `http://localhost:8000/api/health`
- API docs: `http://localhost:8000/docs`

## Render One-Click Style Deployment

1. Push this repository to GitHub.
2. In Render, create a new Blueprint from the repository.
3. Render will read `render.yaml` and create the `jatayuvai-travel-planner` Docker web service.
4. When the deploy finishes, Render gives you a public `https://...onrender.com` URL.

## Production Environment Variables

Required for a live mock/demo deployment:

```text
ENV=production
LOG_LEVEL=INFO
```

Optional for real AI and live place data:

```text
GEMINI_API_KEY=your_gemini_key
GOOGLE_MAPS_API_KEY=your_google_maps_key
WEATHER_API_KEY=your_weather_key
```

Optional infrastructure:

```text
REDIS_URL=your_redis_url
DATABASE_URL=your_postgres_asyncpg_url
```

The app intentionally works without Redis, Postgres, Gemini, or Google Maps by falling back to in-memory cache and curated mock data.

## Separate Frontend Deployment

Only use this path if you deploy React separately from FastAPI. Set this variable in the frontend host before running `npm run build`:

```text
VITE_API_BASE_URL=https://your-api-host.example.com
```

Do not put secret API keys in `VITE_*` variables because Vite bundles those values into client-side JavaScript.
