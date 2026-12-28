# Run on a server

Runs the images that CI pushes to the container registry. The server needs Docker and this folder, not the repo. The images are built for x86 Linux.

## Setup

1. Copy this folder to the server, from the repo root:

   ```bash
   scp -r deploy user@server:tilaajavastuu
   ```

2. On the server, in `tilaajavastuu/`, create the settings file and fill it in:

   ```bash
   cp .example.env .env
   ```

   `REGISTRY` is the registry address without `https://`. `ANTHROPIC_API_KEY`, `FEATHERLESS_API_KEY`, `SITE_PASSWORD` and `RAG_API_TOKEN` are needed too. Make the token with `openssl rand -hex 32`. Without it the chat can't search the law.

3. Log in to the registry, once:

   ```bash
   docker login <registry address>
   ```

4. Start the app. The images appear in the registry after the first successful push to `main`.

   ```bash
   ./update.sh
   ```

5. Load the law, the first time only:

   ```bash
   docker compose exec rag python -m loader
   ```

6. Pull new images every 2 minutes. Add this with `crontab -e`, as the same user:

   ```text
   */2 * * * * flock -n /tmp/tilaajavastuu.lock $HOME/tilaajavastuu/update.sh >> $HOME/update.log 2>&1
   ```

nginx serves the site at `/`, passes `/api/` to the backend and `/rag/` to the law search, for example `/rag/api/v1/health`. The site and `/api/` ask for the password. `/rag/` asks for `Authorization: Bearer <RAG_API_TOKEN>` instead. Its Swagger docs are at `/rag/docs`, behind the site password. Paste the token into **Authorize** to call a route from there. nginx limits it to 2 requests a second with bursts of 10, and answers `429` above that. Behind a proxy on the host, such as Tailscale, all callers share that limit.

The site listens on 127.0.0.1:8080 only. [Tailscale Funnel](https://tailscale.com/kb/1223/funnel) puts it on the web over HTTPS, at the server's `ts.net` address:

```bash
sudo tailscale funnel --bg 8080
```

That opens the website and `/rag/`. The backend and the database are not opened: the backend has no port of its own and answers only through `/api/`, behind the password.

A new version of the code arrives by itself. A change to `docker-compose.yml`, `nginx.conf` or `update.sh` has to be copied to the server again. After a new `nginx.conf`, run `docker compose restart frontend`.
