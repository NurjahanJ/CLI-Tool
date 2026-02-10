# How This Project Was Created

## Origin

SOLID CLI was built as a demonstration of **Uncle Bob's Clean Architecture** and **SOLID design principles** applied to a real-world Python CLI tool. The goal was to create a practical, redistributable package that could autonomously research topics and review content — while maintaining a codebase that is easy to extend, test, and understand.

## Design Philosophy

The project was designed around a few core beliefs:

1. **Abstractions before implementations** — Every external service (OpenAI, Gemini, filesystem) is hidden behind an interface. The core business logic never knows which provider it's talking to.

2. **Commands are plugins** — Adding a new command requires creating one file and adding one line to the composition root. Nothing else changes.

3. **Test doubles over mocks** — Every test uses hand-written fakes (FakeSearchService, FakeLLMService, FakeReviewService) rather than mock libraries. This keeps tests readable and decoupled from implementation details.

4. **No framework, just patterns** — There's no CLI framework (no Click, no Typer). The argument parsing is intentionally simple. The architecture itself provides the structure.

## Build Process

### Phase 1: Core Framework

The project started with the foundational Clean Architecture scaffolding:

- **`interfaces.py`** — Defined the `Command` and `OutputPort` abstract base classes
- **`registry.py`** — A simple dictionary mapping command names to command instances
- **`executor.py`** — Resolves a command name and delegates execution
- **`main.py`** — The composition root where all concrete classes are instantiated and wired together

Three starter commands were created: `greet`, `version`, and `help`.

### Phase 2: Web Search & Research

The OpenAI Responses API was integrated for web search:

- **`WebSearchService`** abstraction in core, `OpenAIWebSearchService` adapter
- **`SearchCommand`** for single queries
- **`ResearchEngine`** — the core use-case that orchestrates multi-query research sessions
- **`ResearchCommand`** — generates sub-queries via LLM, delegates to the engine
- **`DocumentWriter`** abstraction, `FileDocumentWriter` adapter for saving markdown
- **`KnowledgeCommand`** for browsing saved documents

### Phase 3: Advanced Research Features

The research system was upgraded with:

- **`SearchDepth` enum** — `fast`, `agentic`, and `deep` modes with different models and reasoning effort
- **`LLMService` abstraction** — decoupled text generation from any specific provider
- **Iterative deepening** — the engine uses the LLM to analyze gaps in existing research and generate follow-up queries
- **YAML frontmatter** — every document includes structured metadata (topic, query, date, depth, source count)
- **`SummarizeCommand`** — reads all documents for a topic and produces an executive summary
- **`ReadCommand`** — displays specific documents in the terminal

### Phase 4: Gemini Multimodal Review

Google Gemini was integrated for content review:

- **`ReviewService`** and **`FeedbackWriter`** abstractions in core
- **`GeminiReviewService`** adapter — uses the Gemini Files API to upload images, video, and audio, then generates content analysis
- **`FileFeedbackWriter`** adapter — saves feedback as organized markdown
- **`ReviewCommand`** — supports text, image, video, audio, and document review
- **`FeedbackCommand`** — browse and read feedback artifacts
- **`DownloadCommand`** — fetches sample test media for development and testing

### Phase 5: AI Agent Onboarding

The `agent-help` command was created to make the tool self-documenting for AI agents:

- Full onboarding guide with environment info, workflows, and tips
- Topic-specific guides for research and review workflows
- Complete command reference

## Technology Choices

| Choice | Reasoning |
|---|---|
| **Python 3.10+** | Modern type hints, dataclasses, enums |
| **setuptools + pyproject.toml** | Standard Python packaging, easy redistribution |
| **OpenAI Responses API** | Built-in web search tool with citations |
| **OpenAI Chat Completions** | Query generation and gap analysis |
| **Google Gemini (google-genai)** | Multimodal file upload and analysis |
| **No CLI framework** | Keeps dependencies minimal, architecture provides structure |
| **pytest** | Simple, powerful, no boilerplate |

## Testing Strategy

All 69 tests use test doubles — no real API calls are ever made during testing:

- **`FakeOutput`** — captures display/error messages for assertions
- **`FakeSearchService`** / **`FailingSearchService`** — canned search results
- **`FakeLLMService`** — canned text generation responses
- **`FakeReviewService`** / **`FailingReviewService`** — canned review results
- **`tempfile.TemporaryDirectory`** — isolated filesystem for each test

This approach means tests are fast, deterministic, and free.

## Lessons Learned

- **Dependency Inversion pays off immediately** — swapping OpenAI for another search provider would require one new adapter file and one line change in `main.py`.
- **The composition root is the dirtiest module** — and that's by design. It's the only place that knows about every concrete class.
- **YAML frontmatter on documents** makes them both human-readable and machine-parseable, which is critical for an AI-agent-friendly tool.
- **Rate limiting is real** — the Gemini API has strict quotas. The tool handles 429 errors gracefully and reports them clearly.
