# SOLID CLI

An autonomous research and content review tool for the command line, powered by **OpenAI** and **Google Gemini**.

SOLID CLI can research any topic across the web, build an organized knowledge base of markdown documents, review text/images/video/audio through Gemini's multimodal AI, and onboard other AI agents to use it autonomously.

## What It Does

- **Web Research** — Autonomously generates sub-queries, searches the web at multiple depth levels, and saves structured markdown documents with citations.
- **Iterative Deepening** — Uses LLM gap analysis to identify missing perspectives and automatically runs follow-up research rounds.
- **Executive Summaries** — Combines all research documents into a single summary with key findings and takeaways.
- **Multimodal Review** — Uploads text, images, video, and audio to Google Gemini for quality review and detailed feedback.
- **Organized Output** — All research and feedback is saved as markdown with YAML frontmatter, organized by topic and category.
- **AI Agent Onboarding** — A built-in `agent-help` command that teaches any AI agent how to use the tool autonomously.

## Quick Start

```bash
pip install -e .
```

Create a `.env` file:
```
OPENAI_API_KEY=sk-your-key-here
GEMINI_API_KEY=your-gemini-key-here
```

```bash
solid-cli help                                              # see all commands
solid-cli search "latest AI news"                           # quick web search
solid-cli research "Quantum Computing" --queries 5          # autonomous research
solid-cli review image "Describe this" --file photo.png     # Gemini review
solid-cli agent-help                                        # AI agent onboarding
```

## Commands

| Command | Description |
|---|---|
| `search` | Web search with `--depth fast\|agentic\|deep` |
| `research` | Autonomous multi-query research with `--queries N`, `--depth`, `--follow-up N` |
| `summarize` | Executive summary of a researched topic |
| `read` | Display a research document (`--doc N`, `--summary`) |
| `knowledge` | Browse the research knowledge base |
| `review` | Gemini multimodal review (`text\|image\|video\|audio\|doc`) |
| `feedback` | Browse feedback artifacts (`--read N`) |
| `download` | Download sample test media for review testing |
| `agent-help` | AI agent onboarding guide (`research\|review\|commands`) |

## Documentation

Detailed documentation is in the [`docs/`](docs/) folder:

- [**Getting Started**](docs/getting-started.md) — Installation, setup, and first commands
- [**How This Project Was Created**](docs/how-it-was-created.md) — Design decisions, build process, and history
- [**Architecture**](docs/architecture.md) — Clean Architecture, SOLID principles, and project structure
- [**Commands Reference**](docs/commands.md) — Full reference for every command and flag
- [**Contributing**](docs/contributing.md) — How to add commands, write tests, and submit changes
- [**AI Agent Guide**](docs/ai-agent-guide.md) — How other AI agents can use this tool autonomously

## Running Tests

```bash
python -m pytest tests/ -v    # 69 tests, no API calls needed
```

## License

MIT
