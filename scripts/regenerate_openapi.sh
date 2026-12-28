#!/usr/bin/env bash
set -euo pipefail

bunx openapi-typescript \
  "${1:-http://127.0.0.1:8000/openapi.json}" \
  -o ./web/src/lib/api/v2.d.ts

cp ./web/src/lib/api/v2.d.ts ./ios/src/api/v2.d.ts

echo "Successfully copied generated OpenAPI schema to ios/ and web/!"