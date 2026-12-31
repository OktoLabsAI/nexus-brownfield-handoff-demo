# Quick look - see the finished run without doing anything

This directory is a real, bundled snapshot of a Nexus workspace after every
stage in the main README's table actually ran - the gated proposal, the
human approval, a genuinely concurrent claim race, the dependency denial,
the completed migration, the recovered session, all of it. Point Nexus at
it and open the dashboard; you're looking at the real history, not a mockup.

## See it

```bash
pip install "okto-nexus[serve]"   # if you haven't already
cp -R demo-state/nexus-home /tmp/nexus-demo-home   # a copy: Nexus upgrades the database that it opens
okto-nexus serve --port 8210 \
  --project-root /absolute/path/to/this/repo \
  --home /tmp/nexus-demo-home
```

Open **http://127.0.0.1:8210** in a browser. No login, no API key - Nexus's
local dashboard/REST surface doesn't require one on `127.0.0.1`. In Nexus
0.6.1 the record is under **Advanced**: **Rules → Approvals**, **Handoffs** and
**History → Events**. Events opens on the last 24 hours, so set **From** to a
date before 19 August 2026. You should see:

- Two agents: `schema-agent`, `api-agent`
- One approval, `status: approved`, without a reviewer's note. Its request is
  empty (`payload: null`): the script of that run sent the SQL and the reasoning
  in fields that Nexus does not keep. The current scripts are corrected. The
  migration SQL is in the artifact `migration.sql`, under **Files**
- Two handoffs, both `COMPLETED`, with the claim race's real winner,
  `api-agent`. The loser's `HANDOFF_ALREADY_CLAIMED` is not in the event
  history: Nexus returns a refusal to the caller and writes no event
- The dependency of the second handoff on the first, and the
  `handoff.unblocked` event when the first completed. The early denied claim
  (`DEPENDENCY_NOT_MET`) is not in the event history either
- Full event timeline - `approval.requested` → `handoff.created` →
  `approval.granted` → `handoff.claimed` → `handoff.completed` → `handoff.unblocked`

`closeout-result.json` in this folder is the real close-out numbers from
this exact run (claim latency, time-to-approval), for reference -
`docs/prompts/closeout.py` regenerates the same shape from whatever's live.

Port `8210` here is deliberately different from `scripts/00_setup_nexus.sh`'s
default `8202`, so you can have this "quick look" instance and a
from-scratch run (see the main README) up at the same time without a
collision.

## What this ISN'T for

This bundled `nexus.db` has two agent identities with real API keys already
issued to them - but Nexus never stores plaintext keys, only their hashes,
so there's no key here for anyone (including us) to hand you back. That's
deliberate, not an oversight: baking a working credential into a public repo
is a bad idea even when, as here, it would only ever unlock a disposable
local SQLite file. If you want to actually **act** as an agent - call
`handoff_claim`, drive the scenario further, connect an MCP client - use the
[Quickstart](../README.md#quickstart) in the main README instead: it registers brand-new
agent identities on a fresh instance and gives you keys nobody else has ever
seen. `.mcp.json.example` at the repo root shows the config shape once you
have those.

## Seeing real data in the admin endpoint

`GET /api/admin/metrics` only reports activity from the last 60 seconds -
see the comment in `admin.controller.ts`. A static data dump would always be
stale by the time you restored it, so instead:

```bash
psql "$DATABASE_URL" -f demo-state/seed-recent-rate-limit-events.sql
# then, within the next ~60 seconds:
curl -H "Authorization: Token <a real JWT>" http://localhost:3000/api/admin/metrics
```

This requires the app's schema to already exist (`npx prisma migrate deploy`
in `app/`, per the main README) and the app server itself running
(`npm start` in `app/`) to actually hit the endpoint.
