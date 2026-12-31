#!/usr/bin/env python3
"""Stage 2: list pending approvals and (optionally) decide one.

Approval decisions are an admin/dashboard action by design -- see
the docstring of the guardrails tools in the Nexus source,
src/okto_nexus/adapters/inbound/mcp/tools/guardrails.py ("Agents must not receive schemas that can mutate or inspect those
controls"). This script exercises the same REST surface the dashboard's
approve/reject buttons use, so the whole scenario is scriptable end to end
without a human clicking through a UI, but it deliberately requires an
explicit `--decision` flag -- nothing auto-approves.

Usage:
    # list what's pending
    python3 scripts/04_list_and_approve.py --url http://127.0.0.1:8202 --workspace <workspace_id>

    # read one in full: the reasoning and the SQL are in request_payload
    python3 scripts/04_list_and_approve.py --url http://127.0.0.1:8202 \\
        --workspace <workspace_id> --approval-id apr_...

    # approve one
    python3 scripts/04_list_and_approve.py --url http://127.0.0.1:8202 \\
        --workspace <workspace_id> --approval-id apr_... --decision approve \\
        --note "SQL looks right, FK is nullable so it won't break existing rows"

Confirmed live: `GET /api/v1/approvals?workspace=<id>` lists items
without their content; `GET /api/v1/approvals/{id}` returns the full request;
`POST /api/v1/approvals/{id}/decision` with `{"decision": "approve"|"reject"}`
and an optional `justification` (the `--note` text) decides one. Get
`<workspace_id>` from `GET /api/v1/workspaces` or the dashboard URL.

Auth: if OPERATOR_API_KEY is set in your environment, it's sent as a Bearer
token -- see 01_register_agents.py's docstring for why this isn't assumed
unnecessary just because the instance these scripts were built against
didn't require it.
"""
from __future__ import annotations

import argparse
import json
import os

import httpx


def _auth_headers() -> dict:
    key = os.environ.get("OPERATOR_API_KEY")
    return {"Authorization": f"Bearer {key}"} if key else {}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8202")
    parser.add_argument("--workspace", required=True, help="workspace_id from GET /api/v1/workspaces")
    parser.add_argument("--approval-id", default=None)
    parser.add_argument("--decision", choices=["approve", "reject"], default=None)
    parser.add_argument("--note", default=None)
    args = parser.parse_args()

    with httpx.Client(base_url=args.url, timeout=10, headers=_auth_headers()) as client:
        if args.approval_id and args.decision:
            payload = {"decision": args.decision}
            if args.note:
                payload["justification"] = args.note
            resp = client.post(f"/api/v1/approvals/{args.approval_id}/decision", json=payload)
            resp.raise_for_status()
            print(json.dumps(resp.json(), indent=2))
            return

        if args.approval_id:
            resp = client.get(f"/api/v1/approvals/{args.approval_id}")
            resp.raise_for_status()
            print(json.dumps(resp.json(), indent=2))
            return

        resp = client.get("/api/v1/approvals", params={"workspace": args.workspace})
        resp.raise_for_status()
        data = resp.json()
        print(json.dumps(data, indent=2))
        print(
            "\nRe-run with --approval-id <id> to read the full request, then add "
            "--decision approve|reject (and optionally --note) to act on it."
        )


if __name__ == "__main__":
    main()
