# Public Data Proxy (FastAPI + WSO2 API Manager)

A lightweight Python service that fetches the latest weather, briefly stores it to speed up repeat visits, and makes it available at a clean, consistent link using WSO2. It works like a friendly middle-person: when someone requests the weather, it checks a trusted public source, keeps a copy for about 30 seconds so the next person gets an instant response, and shares it through one steady web address. With WSO2 managing the front door, the link stays reliable and well-organized even when lots of people check at once, it can gently slow things down to keep everything smooth. In short: faster results, one simple place to find them, and a better experience for everyone.

**Gateway base (local):** `https://localhost:8243/pdp/1.0.0`  
**Publisher / Dev Portal:** `https://localhost:9443` (user/pass: `admin / admin`)

> **Note:** These URLs are local. They work after you run `docker compose up` on your machine.

---

## Prerequisites

- Docker Desktop (Windows/macOS) or Docker Engine (Linux)
- PowerShell / terminal with `curl` (Windows users: use `curl.exe`)
- Python 3.11+ - to run tests locally

---

## Quick start

```bash
docker compose up -d --build
```

- FastAPI app: **http://localhost:8000**
- APIM Publisher & Dev Portal: **https://localhost:9443**
- APIM Gateway (invoke APIs): **https://localhost:8243**

---

## Configure the API in WSO2 API Manager

1. Open **https://localhost:9443/publisher** (user/pass: `admin / admin`)

2. **Create API → REST → Import OpenAPI** → upload `openapi.yaml`

   - **Name:** `public-data-proxy`
   - **Context:** `/pdp`
   - **Version:** `1.0.0` (or your current version)

3. **Endpoints** → set **Production** = `http://proxy-app:8000` → **Save**

   > Use the Docker service name **`proxy-app`**, not `localhost`

4. **Resources** → expand **GET /data**

   - **Rate limiting policy:** e.g., `20PerMin` (or `2PerMin` for a demo)
   - **GET /health:** set **Unlimited**
   - **Save**

5. **Deployments** → **Deploy Changes**

6. **Lifecycle** → **Publish**

---

## Test the API (through the APIM Gateway)

### Health

```powershell
curl.exe -k https://localhost:8243/pdp/1.0.0/health
```

### Data (see the cache flip)

```powershell
# First call (usually "cached": false)
curl.exe -k https://localhost:8243/pdp/1.0.0/data

# Call again within ~30s (now "cached": true)
curl.exe -k https://localhost:8243/pdp/1.0.0/data
```

### Throttling demo (adjust to your policy)

```powershell
# For a 2-per-minute policy, expect something like 200:2, 429:8
1..10 | % { curl.exe -sk -o NUL -w "%{http_code}`n" https://localhost:8243/pdp/1.0.0/data } |
  Group-Object | % { "$($_.Name): $($_.Count)" }
```

---

## How it works

- **FastAPI app (`main.py`)**

  - `GET /health` → `{"ok": true}`
  - `GET /data` → fetches Open-Meteo JSON, caches it in memory for ~30s, returns:
    ```json
    { "cached": true|false, "payload": { ... } }
    ```

- **Docker Compose (`docker-compose.yaml`)** runs:

  - `proxy-app` (FastAPI) on **port 8000**
  - `wso2apim` (WSO2 API Manager) on **9443** (web UIs) and **8243** (gateway)
  - Both on one Docker network → APIM calls `http://proxy-app:8000`

- **WSO2 API Manager** sits in front:
  - Stable, versioned URL: `https://localhost:8243/pdp/<version>/...`
  - Enforces throttling (429 on excess) without changing the app

---

## Evidence (screenshots)

> Tip: put screenshots in an `evidence/` folder and use relative paths.

1. Publisher → **Overview** (`public-data-proxy : 1.0.0`)  
   ![Publisher Overview](evidence/wso2APIM_Overview.png)

2. **Endpoints** page showing `http://proxy-app:8000`  
   ![Endpoints](evidence/wso2APIM_Endpoints.png)

3. **Resources**: `GET /data` with your **Rate limiting policy**  
   ![Resources / Throttling](evidence/wso2APIM_Resources.png)

4. **Deployments**: Deployed to **Production and Sandbox**  
   ![Deployments](evidence/wso2APIM_Deployments.png)

5. **Lifecycle**: **Published**  
   ![Lifecycle](evidence/wso2APIM_Lifecycle.png)

6. Terminal:
   - `/data` → `"cached": false`, then within 30s → `"cached": true`  
     ![Cache Flip 1](evidence/1st_request_for_data.png)  
     ![Cache Flip 2](evidence/2nd_request_for_data.png)
   - Exceeding the number of requests per minute
     ![Cache Flip 3](evidence/3rd_request_within_minute.png)

---

## Stop / start

```bash
# Stop everything
docker compose down

# Start again (rebuild only if code changed)
docker compose up -d

# Or just rebuild + restart the app after code changes
docker compose up -d --build proxy-app
```
