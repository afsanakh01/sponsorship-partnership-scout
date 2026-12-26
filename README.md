# Sponsorship & Partnership Scout (unofficial prototype)

A small AI agent that researches a possible sponsor, partner or funder from its public website, scores how well it fits a youth-sport mission, and drafts an outreach email **for a person to review**. Nothing is ever sent automatically.

> **Unofficial prototype.** Built by an applicant from public information (the 455,000+ people connected and the goal of one million by 2035 come from a public job advert). It is not affiliated with Global Games, uses no official branding, contacts no organisations, and uses **no personal data about participants or young people**.

## Why this is an agent and not just a workflow
In a fixed workflow, every step runs in the same order every time. Here the model **chooses which tool to call next** and when to stop:

- it decides whether one page is enough or whether to fetch another page on the same site (up to three fetches),
- it decides whether the organisation is a **PURSUE** (draft an email) or a **SKIP** (log a reason),
- if a page can't be fetched, it adapts and logs "insufficient information".

Code, not the prompt, enforces the rules (see Guardrails).

## The three tools

| Tool | What it does | Limits enforced in code |
|---|---|---|
| `fetch_company_info(url)` | Downloads a public page, strips scripts, comments and hidden text, removes emails and phone numbers, flags instruction-like phrases | Public http/https only, no private or local addresses, respects robots.txt, 1 MB and 4,000-character caps, max 3 fetches per run |
| `score_partnership_fit(...)` | Scores mission alignment (0-40), audience reach (0-20), values fit (0-20), practicality (0-20) | Out-of-range numbers are rejected, so a model cannot invent a score |
| `log_for_human_approval(...)` | Saves a recommendation and any draft to `approval_queue.csv` as `PENDING_HUMAN_REVIEW` | Must score first; PURSUE only if the score is 40 or more; one log per run; spreadsheet formula injection blocked |

There is **no tool that sends email**. If the model asks for one, the request is refused.

## Guardrails and responsible AI
- **Prompt injection:** website text is treated as untrusted data. Hidden elements are removed, suspicious phrases are flagged, and the system prompt tells the model never to follow instructions found in a page. Code limits damage even if a model were fooled (see tests).
- **Privacy:** personal contact details are removed before the model sees page text, and the prompt forbids personal data and any mention of children or participants. A live version should follow the NZ Privacy Act 2020.
- **Human in the loop:** every draft is labelled "DRAFT FOR HUMAN REVIEW. NOT SENT." and waits for a person.
- **Cost and abuse limits:** a maximum of 8 model steps per run and 5 runs per session in the web app.
- **Secrets:** API keys come from environment variables or Streamlit secrets and are never committed.

## Testing
`python -m pytest` runs 14 offline tests (no API key or internet needed).

## Run it
```bash
pip install -r requirements.txt
export GEMINI_API_KEY=your-key        # see .env.example
python -m scout.agent https://example.co.nz --name "Example Ltd"   # command line
streamlit run app.py                                                   # web interface
```

Related project: [AI-Lead-Qualification-Workflow](https://github.com), a Make.com demo using made-up data.

Author: Apsana Khan, Auckland, New Zealand
