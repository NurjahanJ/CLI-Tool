# Architecture

SOLID CLI follows **Uncle Bob's Clean Architecture** — a layered design where dependencies always point inward, from concrete infrastructure toward stable abstractions.

## Layers

```
┌─────────────────────────────────────────────────┐
│                  main.py                        │  ← Composition Root
│              (wires everything)                  │
├─────────────────────────────────────────────────┤
│               commands/                         │  ← Interface Adapters
│   search, research, review, feedback, etc.      │
├─────────────────────────────────────────────────┤
│               adapters/                         │  ← Infrastructure
│   OpenAI, Gemini, filesystem writers            │
├─────────────────────────────────────────────────┤
│                 core/                           │  ← Business Logic
│   interfaces, abstractions, research engine     │
│         (ZERO external dependencies)            │
└─────────────────────────────────────────────────┘
```

### Core (innermost ring)

The `core/` package contains only abstractions and business logic. It has **no imports** from OpenAI, Gemini, or the filesystem. Everything external is represented by an abstract base class.

**Files:**
- `interfaces.py` — `Command` and `OutputPort` ABCs
- `search_service.py` — `WebSearchService`, `LLMService`, `DocumentWriter`, `SearchDepth`, `Citation`, `SearchResult`, `ResearchDocument`
- `review_service.py` — `ReviewService`, `FeedbackWriter`, `MediaType`, `ReviewRequest`, `ReviewResult`, `FeedbackDocument`
- `research_engine.py` — `ResearchEngine` use-case (orchestrates search, gap analysis, document creation)
- `registry.py` — `CommandRegistry` (maps names to command instances)
- `executor.py` — `CommandExecutor` (resolves and runs commands)

### Adapters (outer ring)

Concrete implementations of core abstractions. Each adapter knows about one external system.

**Files:**
- `console_output.py` — `ConsoleOutput` implements `OutputPort` via stdout/stderr
- `openai_search.py` — `OpenAIWebSearchService` implements `WebSearchService` via OpenAI Responses API
- `openai_llm.py` — `OpenAILLMService` implements `LLMService` via OpenAI Chat Completions
- `gemini_review.py` — `GeminiReviewService` implements `ReviewService` via Google Gemini Files API
- `file_document_writer.py` — `FileDocumentWriter` implements `DocumentWriter` via filesystem
- `file_feedback_writer.py` — `FileFeedbackWriter` implements `FeedbackWriter` via filesystem

### Commands (interface adapters)

Each command is a thin adapter between CLI arguments and core logic. Commands depend on abstractions, never on concrete adapters.

### Composition Root (`main.py`)

The **only** module that knows about every concrete class. It:
1. Loads environment variables
2. Instantiates adapters
3. Injects them into commands
4. Registers commands with the registry
5. Returns a configured `CommandExecutor`

## SOLID Principles

### Single Responsibility

Each class has exactly one reason to change:
- `ResearchEngine` only orchestrates research sessions
- `FileDocumentWriter` only writes files to disk
- `GeminiReviewService` only talks to the Gemini API

### Open/Closed

Adding a new command requires:
1. One new file in `commands/`
2. One `registry.register()` call in `main.py`

No existing code is modified.

### Liskov Substitution

Every `Command` subclass is fully interchangeable. The `CommandExecutor` doesn't know or care which command it's running. Similarly, `FakeSearchService` can replace `OpenAIWebSearchService` in tests without any code changes.

### Interface Segregation

Abstractions are small and focused:
- `WebSearchService` — only `search(query, depth)`
- `LLMService` — only `generate(system_prompt, user_prompt)`
- `ReviewService` — only `review(request)`
- `DocumentWriter` — only `write`, `list_existing`, `read_document`, `list_topics`
- `FeedbackWriter` — only `write`, `list_existing`, `read_document`, `list_categories`

No client is forced to depend on methods it doesn't use.

### Dependency Inversion

The core depends on abstractions. Concrete implementations (OpenAI, Gemini, filesystem) depend on those same abstractions. Dependencies always point inward.

```
ResearchCommand → WebSearchService (abstract)
                         ↑
              OpenAIWebSearchService (concrete, injected at runtime)
```

## Project Structure

```
tools/
├── src/solid_cli/
│   ├── __init__.py
│   ├── main.py                    # Composition Root
│   ├── core/
│   │   ├── interfaces.py
│   │   ├── search_service.py
│   │   ├── review_service.py
│   │   ├── research_engine.py
│   │   ├── registry.py
│   │   └── executor.py
│   ├── adapters/
│   │   ├── console_output.py
│   │   ├── openai_search.py
│   │   ├── openai_llm.py
│   │   ├── gemini_review.py
│   │   ├── file_document_writer.py
│   │   └── file_feedback_writer.py
│   └── commands/
│       ├── search.py
│       ├── research.py
│       ├── summarize.py
│       ├── read.py
│       ├── knowledge.py
│       ├── review.py
│       ├── feedback.py
│       ├── download.py
│       ├── agent_help.py
│       ├── greet.py
│       ├── version.py
│       └── help.py
├── tests/
│   └── test_cli.py               # 69 tests with test doubles
├── docs/                          # Documentation
├── research/                      # Generated research (gitignored)
├── feedback/                      # Generated feedback (gitignored)
├── samples/                       # Downloaded test media (gitignored)
├── pyproject.toml
├── .env
└── .gitignore
```

## Data Flow

### Research Flow

```
User → ResearchCommand → LLMService.generate() → queries
                       → ResearchEngine.run()
                           → WebSearchService.search() (per query)
                           → DocumentWriter.write() (per result)
                           → LLMService.generate() (gap analysis, if --follow-up)
                           → DocumentWriter.write() (index)
```

### Review Flow

```
User → ReviewCommand → ReviewService.review()
                         → Gemini Files API upload (if media)
                         → Gemini generate_content()
                     → FeedbackWriter.write()
```
