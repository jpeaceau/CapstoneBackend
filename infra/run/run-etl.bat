@echo off
cd /d "%~dp0..\.."
docker compose -f infra\docker\docker-compose.yml run --rm cbf-etl bash
pause
