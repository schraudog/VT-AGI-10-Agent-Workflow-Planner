# Startup accelerator workflow planner

Enter a startup domain to generate a 12-slide pitch outline. To see the feedback loop immediately, open [the healthcare report](examples/healthcare/pitch.html) locally in a browser. Expand **Agent handoffs** and compare the two Pitch entries and their reviews.

## Quick start

From the extracted project folder on Linux with Python 3.12 installed, run

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m unittest -v
    python planner.py manufacturing

The default demo uses templates and deliberately leaves out pilot evidence on the first pass. It needs no credentials. The eight automated tests run without paid inference and simulate both model interfaces.

Each run writes to a new folder under `runs/`. Open `pitch.html` for the final outline and expandable history, `pitch.pptx` for editable slides, or `trace.jsonl` for one JSON record per step. Speaker notes retain the original slide text. The offline manufacturing deck has edited display copy. To regenerate a deck from a completed trace, run `python deck.py examples/healthcare/trace.jsonl`. This replaces the adjacent deck.

## Live Azure examples

| Domain | Calls | Drafts | Input tokens | Output tokens | Total | Review |
|---|---:|---:|---:|---:|---:|---|
| [Manufacturing](examples/manufacturing/) | 4 | 1 | 1,583 | 574 | 2,157 | Approved on first pass |
| [Rural healthcare](examples/healthcare/) | 6 | 2 | 3,631 | 1,131 | 4,762 | Approved after revision |

Both runs used the gpt-6.2-sol deployment. Manufacturing paired machine alarms with operator notes to test whether supervisors could classify stops sooner. In healthcare, the reviewer asked who could authorize spending. The revised ask added a spending approver. The pilot now compares phone calls with opt-in SMS for one appointment type and tracks staff calls per cancellation alongside the rebooking rate. These are proposed experiments. Neither run establishes business results.

## Design

LangGraph keeps handoffs and the revision limit explicit. The three roles share one typed state. The Research Agent also performs the review, so a separate supervisor model is unnecessary.

```mermaid
flowchart TD
    A[Domain] --> B[Research Agent]
    B --> C[Funding Advisor]
    C --> D[Pitch Coach]
    D --> E{Research review}
    E -->|First revision request| D
    E -->|Approved| F[Export]
    E -->|Second failed review| G[Flag for human review]
    G --> F
```

1. Research retrieves the closest of four illustrative notes using character TF-IDF vectors and cosine similarity. Scores below 0.15 select a general note. The agent identifies a buyer, problem, hypothesis and metric.
2. Funding uses that context to suggest two leads and a use of funds.
3. The coach combines both outputs and receives the previous draft and feedback on revision.
4. Review checks the exact metric on the pilot slide. Azure also evaluates buyer fit, claims, funding rationale and pilot design. A failed second review produces a flagged draft. The trace records decisions and state changes for each step.

## Optional model setup

For Azure, create a private `.env` beside planner.py with AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY and AZURE_OPENAI_DEPLOYMENT. Use the resource root or /openai/v1/ URL. The deployment must support the Responses API, strict JSON schemas and low reasoning effort. Azure receives the workflow context and bills for usage. Use synthetic inputs and keep credentials out of submissions.

    python planner.py manufacturing --azure
    python planner.py "healthtech for rural hospitals with limited IT resources" --azure

For local generation, start Ollama on port 11434 and substitute an installed JSON-capable model name in `python planner.py fintech --model llama3.2`. Ollama uses the rule-based review. Live outputs and routing may vary.

## Challenges and trade-offs

The small in-memory index is easy to inspect but can miss synonyms. There is no live web search or persistent founder memory. Verify market claims and funding eligibility independently. Exact metric matching can reject equivalent phrasing. Limiting revisions controls cost but can leave issues for a human. The two examples differ in domain and prompt length, so their token difference cannot isolate the cost of revision.
