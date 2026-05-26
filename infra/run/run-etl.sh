#!/bin/bash
PROJECT_ROOT="$( cd "$( dirname "${BASH_SOURCE[0]}" )/../.." &> /dev/null && pwd )"
cd "$PROJECT_ROOT" && docker compose -f infra/docker/docker-compose.yml run --rm cbf-etl bash
