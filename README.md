# Pencil Production Line (Advanced Programming Project)

Simulation of a 4-station pencil production line.

- **Backend (Python):** stations, quality control, state machine, fault handling
- **Frontend (HMI):** Flask web page with Start / Stop / Reset, state, errors, defect reasons
- **Database:** InfluxDB 2.x
- **Dashboard:** Grafana (provisioned automatically)
- **Docker Compose:** runs everything together

## Run everything (Docker)

```
docker compose up --build
```

| What | URL | Login |
|---|---|---|
| HMI | http://localhost:5000 | - |
| Grafana dashboard | http://localhost:3001/d/pencil-line | admin / admin |
| InfluxDB | http://localhost:8087 | admin / adminpassword |

Stop with `Ctrl+C`, then `docker compose down` (add `-v` to delete stored data).
Settings (passwords, token, speed) are in `.env` (copy of `.env.example`).

## Run without Docker (HMI only)

```
pip install -r requirements.txt
python app.py
```
Console-only test: `python main.py --no-influx --count 50 --speed 10`

## Project structure

| File | Purpose |
|---|---|
| `config.py` | all settings (variants, timing, limits, InfluxDB) |
| `models.py` | Pencil, Defect, MachineState |
| `stations.py` | the 4 assembly stations and simulated measurements |
| `quality_control.py` | tolerances and defect reasons |
| `production_line.py` | state machine, temperature, faults |
| `influx_writer.py` | writes data to InfluxDB |
| `app.py`, `templates/index.html` | HMI |
| `main.py` | console runner |
| `grafana/` | datasource + dashboard provisioning |
| `docs/` | website for GitHub Pages |

## Publish the website (GitHub Pages)

1. Push the repository to GitHub.
2. Settings > Pages > Source: "Deploy from a branch", branch `main`, folder `/docs`.
3. Your site will be at `https://YOUR-USERNAME.github.io/REPOSITORY-NAME/`.
4. Add screenshots as `docs/images/hmi.png` and `docs/images/grafana.png`.

## AI usage

Parts of this code were created with an AI assistant (Claude). See the appendix of the project report.
