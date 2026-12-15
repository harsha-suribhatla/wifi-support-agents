## Project Documentation

- Product Design Document - [Link](./Product_Design_Document.pdf)
- System Design Document - [Link](./System%20Design%20Document.pdf)
- Helpdesk Prototype Outputs - [Link](./Helpdesk%20Prototype%20Outputs.pdf)
- Scaling Note - [Link](./Scaling%20Note%20-%20WiFi%20Support%20Agents.docx)
- Workflow Diagram - [Link](./workflow.png)

# WiFi & Network Troubleshooting: Multi-Agent Support System

Team Diversity prototype. Employees describe a WiFi problem in a chat; four agents classify it, walk the employee through
steps from an **approved IT guide** one at a time, and create a support ticket (via an **MCP** tool) when the problem
can't be solved. Design docs are in [Product Design Document](./Product_Design_Document.pdf).

[Helpdesk Prototype Outputs](./Helpdesk%20Prototype%20Outputs.pdf) shows screenshots from two runs of the WiFi helpdesk. In the first, the employee restores their connection after two troubleshooting steps. In the second, all six steps fail, and the prototype creates a mock support ticket with a record of what the employee tried.

[Scaling Note](./Scaling%20Note%20-%20WiFi%20Support%20Agents.docx) explains how the WiFi helpdesk prototype can scale into an enterprise-wide IT support system. It outlines how the multi-agent architecture supports expansion into other IT issues, improvements to RAG, integration with enterprise ticketing systems through MCP, and upgrades to infrastructure and security.

## Agents (orchestrated with LangGraph, see `src/graph.py`)

| Agent | File | Job |
|---|---|---|
| Intake | `src/agents/intake.py` | Asks follow-ups (device/OS, location, others affected, start time), classifies into the 4 supported issues |
| Knowledge | `src/agents/knowledge.py` | RAG over the guide; gives one step at a time, never repeats a step, never invents one |
| Escalation | `src/agents/escalation.py` | Outage detection, priority, handoff summary |
| Workflow | `src/agents/workflow.py` | Creates the ticket through the MCP server; on failure tells the employee and shows helpdesk contact |

![Workflow](./workflow.png)

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then edit .env (it is git-ignored)
python -m src.rag.ingest      # build the vector index from data/wifi_guide.md
python chat.py                # terminal chat
python -m evaluation.run_eval # score against the success metrics
python -m pytest              # unit tests
```

It runs with **no API keys at all** in offline mode (rule-based language understanding + mock tickets), so you can try it immediately.
Set `ANTHROPIC_API_KEY` in `.env` to use Claude for understanding the employee's messages, and set `TICKET_BACKEND=github`
plus `GITHUB_TOKEN` / `GITHUB_REPO` to create real GitHub Issues.

## Keeping API keys secret

- Keys live only in environment variables or a local `.env` file. `.env` is in `.gitignore`; only `.env.example` (blank values) is committed.
- Keys are read in `src/config.py` and never printed or logged. Error messages pass through `config.scrub()`, which masks secret values.
- The GitHub token reaches the MCP server through its process environment, not command-line arguments.
- `tests/test_system.py` fails if a key-shaped string is found in the repo or if `.env` is not git-ignored.
- GitHub token tip: use a fine-grained personal access token limited to the one ticket repo with "Issues: read and write" only.
- If you ever commit a key by accident, revoke it immediately; deleting the commit is not enough.

## How it works

1. `data/wifi_guide.md` is split into sections (one per issue type, plus an out-of-scope section). Each section is embedded and stored in a local vector index (`src/rag/`). Default embedder is TF-IDF so it needs no downloads; set `EMBEDDING_BACKEND=sentence-transformers` for semantic embeddings.
2. If no section scores above `MIN_RETRIEVAL_SCORE`, or the best match is the out-of-scope section, the system escalates instead of guessing.
3. The Knowledge Agent only outputs step text copied verbatim from the guide, so every instruction is supported by the guide.
4. Escalation triggers: steps exhausted, no guide match, out-of-scope (passwords, accounts, hardware), employee asks for a human, or several people affected (checked at intake and during troubleshooting).
5. The ticket (name, email, description, device, location, errors, steps attempted, priority) is created by `src/mcp_server/ticket_server.py` (`create_ticket` tool). Backends: `mock` (JSON files in `tickets_mock/`) or `github`.

## Evaluation

`evaluation/scenarios.json` holds 20 scenarios (10 solvable, 5 outage/escalation, 5 unresolved) covering all four issue types.
`python -m evaluation.run_eval` runs each through the full graph with a scripted employee and scores the metrics from the Product Design Document
(classification, retrieval, supported instructions, resolution, escalation, ticket completeness, response time). The report is written to `evaluation/results/`.

Caveats: offline-mode results mainly prove the plumbing works, because the scenarios were written alongside the rules.
Run with a real `ANTHROPIC_API_KEY` for meaningful classification numbers, and add harder, messier scenarios. User satisfaction needs real testers.

## Layout

```
chat.py  data/wifi_guide.md  evaluation/  tests/  docs/
src/{config,state,llm,graph}.py  src/agents/  src/rag/  src/mcp_server/
```

## Known limitations

- In-memory conversation state (no persistence across restarts); no authentication; text only.
- The guide is a starting draft written for this project. Replace it with your organization's approved guide (keep the `## [ID] Title`, `Symptoms:`, and `1. **ID-01**: text` format).
- `HELPDESK_CONTACT` in `.env` is a placeholder.
