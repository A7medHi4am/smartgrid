# Smart Grid & Utility Meter Telemetry (Case Study #8)

Mock prototype for ECE4307. Client (simulator + dashboard), Server (FastAPI in Docker), Database (PostgreSQL).

## Run locally (do this first, takes 2 minutes)

```bash
docker compose up -d --build
python3 tests/smoke_test.py http://localhost:8000      # should print SMOKE TEST PASSED
python3 simulator/simulate.py --meters 30 --rounds 5   # fake meters, some leaks
# open http://localhost:8000  -> live dashboard with leak alerts
```

API: `GET /health`, `POST /readings`, `GET /alerts`, `GET /stats`, `GET /bill/{meter_id}`.
Leak rule: water > 5 m3/h; surge rule: power > 10 kWh/h (env vars `WATER_LEAK_THRESHOLD`, `POWER_SURGE_THRESHOLD`).

## Deploy on AWS (Step 2)

```bash
cd terraform/aws
terraform init
terraform apply -var key_name=<your-keypair> -var my_ip_cidr=<your-ip>/32
terraform destroy      # clean-up evidence for Step 5
```
This creates a VPC, a jump server (SSH from your IP only), an app VM (port 8000 public, SSH only via jump) and a private DB VM (Postgres only from the app).
To use the separate DB VM, run Postgres in Docker on the DB VM (through the jump) and set `DATABASE_URL` on the app VM to the DB private IP.
For a quick first demo you can keep Postgres in the same compose file on the app VM.

## GitHub Actions (Step 3)

`.github/workflows/deploy.yml` runs on push to `main` and on merged PRs: build, smoke test, then deploy through the jump server.
Add repo secrets: `DEPLOY_SSH_KEY`, `JUMP_HOST`, `APP_HOST` (private IP), `DEPLOY_USER` (`ubuntu`), `APP_PUBLIC_URL` (`<app-ip>:8000`).

## Still to do by hand (needs your accounts)

| Step | What |
|---|---|
| 1 | IAM groups/users (Frontend, Backend, DBA, DevOps) with scoped policies, AWS Budget alert, allowed/denied screenshots |
| 4 | Cloudflare: put a domain behind it, enable WAF managed rules, DDoS (on by default), Cloudflare Tunnel/agent; test with a blocked request |
| 5 | Run the simulator, screenshot CloudWatch metrics and `docker logs`, then `terraform destroy` and screenshot the empty console |
| Bonus | Azure/GCP: copy `terraform/aws` and swap the provider resources; reuse `install_docker.sh` and the same compose file |
