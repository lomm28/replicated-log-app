## Run the app using UV package manager locally:

1. Install uv package manager:

https://docs.astral.sh/uv/getting-started/installation/

2. Create venv

```bash
uv venv
```

3. Install dependencies

```
uv sync
```

4. Run the application:

```bash
uv run main.py --port 5001 --type main
uv run main.py --type secondary --port 5002 --main-host localhost --main-port 5001
uv run main.py --type secondary --port 5003 --main-host localhost --main-port 5001

printf 'POST /messages\r\nContent-Length: 11\r\n\r\nHello World' | nc localhost 5000
printf 'GET /messages\r\n\r\n' | nc localhost 5000
```

## Run the app in docker containers using docker compose:

```bash
docker compose up --scale secondary-socket=2
```