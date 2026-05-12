# Hermes Task Module

Async task queue and inference dispatch module for Hermes LLM.

## Quick Start

```bash
cd hermes-task
cp .env.example .env   # edit with your API key
pip install -r requirements.txt
python main.py
```

## API

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/tasks` | Submit a task |
| `GET` | `/tasks/{id}` | Get task status/result |
| `DELETE` | `/tasks/{id}` | Cancel a task |
| `GET` | `/tasks` | List all tasks |
| `GET` | `/stats` | Queue statistics |
| `GET` | `/health` | Health check |

Interactive docs at `http://localhost:8000/docs`.

## Configuration

All via environment variables (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `HERMES_API_BASE_URL` | `https://api.together.xyz/v1` | API endpoint |
| `HERMES_API_KEY` | — | API key |
| `HERMES_MODEL` | `nousresearch/hermes-3-llama-3.1-405b` | Model name |
| `REDIS_URL` | — (uses memory queue) | Redis URL |
| `MAX_CONCURRENT_TASKS` | `5` | Worker concurrency |
| `TASK_TIMEOUT` | `120` | Timeout in seconds |
| `MAX_RETRIES` | `3` | Retry limit |
| `SERVER_PORT` | `8000` | HTTP port |

## Usage

```bash
# Submit
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Explain quantum computing"}'

# Check result
curl http://localhost:8000/tasks/<task_id>
```

## Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
```
