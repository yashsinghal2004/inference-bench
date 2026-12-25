"""Run every dashboard query against a live Prometheus and report errors and empty results."""

import sys
from pathlib import Path

import httpx
import yaml


def main(url: str = "http://127.0.0.1:9090") -> int:
    queries = yaml.safe_load((Path(__file__).parents[1] / "ops" / "queries.yaml").read_text())
    failed = 0
    with httpx.Client(base_url=url, trust_env=False, timeout=10) as client:
        for name, query in queries.items():
            body = client.get("/api/v1/query", params={"query": query}).json()
            if body.get("status") != "success":
                failed += 1
                print(f"ERROR {name}: {body.get('error')}")
            else:
                print(f"{'OK   ' if body['data']['result'] else 'EMPTY'} {name}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
