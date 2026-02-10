# Commands Reference

Complete reference for every command in SOLID CLI.

---

## `help`

Show all available commands.

```bash
solid-cli help
```

---

## `agent-help`

Comprehensive onboarding guide for AI agents. Outputs structured documentation that any AI agent can parse to operate the CLI autonomously.

```bash
solid-cli agent-help                # full onboarding guide
solid-cli agent-help research       # research workflow details
solid-cli agent-help review         # review workflow details
solid-cli agent-help commands       # full command reference
```

---

## `search`

Perform a single web search via OpenAI.

```bash
solid-cli search "your query here"
solid-cli search --depth agentic "complex question"
solid-cli search --depth deep "thorough investigation"
```

**Flags:**

| Flag | Values | Default | Description |
|---|---|---|---|
| `--depth` | `fast`, `agentic`, `deep` | `fast` | Search thoroughness |

**Depth levels:**
- **`fast`** — Uses gpt-4o-mini, single-pass search. Cheapest and fastest.
- **`agentic`** — Uses gpt-4o with reasoning. The model autonomously decides how many searches to run.
- **`deep`** — Uses gpt-4o with high reasoning effort. Extended multi-step investigation.

---

## `research`

Autonomously research a topic. Generates sub-queries via LLM, searches each one, and saves organized markdown documents.

```bash
solid-cli research "Topic Name" --queries 5
solid-cli research "Topic Name" --queries 4 --depth agentic
solid-cli research "Topic Name" --queries 3 --follow-up 2
solid-cli research "Topic Name" --queries 5 --depth agentic --follow-up 2
```

**Flags:**

| Flag | Values | Default | Description |
|---|---|---|---|
| `--queries` | integer | `4` | Number of sub-queries to generate |
| `--depth` | `fast`, `agentic`, `deep` | `fast` | Search depth per query |
| `--follow-up` | integer | `0` | Rounds of iterative deepening via gap analysis |

**How it works:**
1. LLM generates N targeted sub-queries from your topic
2. Each query is searched at the chosen depth
3. Results are saved as markdown with YAML frontmatter and citations
4. If `--follow-up` is set, the LLM analyzes all results for gaps and generates new queries
5. Follow-up queries are searched and saved
6. A master INDEX document links everything together

**Output:** `research/<topic-slug>/`

---

## `summarize`

Create an executive summary of all research documents for a topic.

```bash
solid-cli summarize "Topic Name"
```

Reads every document in the topic's research folder and uses the LLM to produce a consolidated summary with key findings, trends, contradictions, and takeaways.

**Output:** `research/<topic-slug>/<topic>_SUMMARY.md`

---

## `read`

Display a research document in the terminal.

```bash
solid-cli read "Topic Name"              # reads the INDEX (default)
solid-cli read "Topic Name" --doc 3      # reads document #3
solid-cli read "Topic Name" --summary    # reads the executive summary
```

**Flags:**

| Flag | Values | Description |
|---|---|---|
| `--doc` | integer | Read a specific numbered document |
| `--summary` | (no value) | Read the executive summary |

---

## `knowledge`

Browse the research knowledge base.

```bash
solid-cli knowledge                       # list all topics and documents
solid-cli knowledge "Topic Name"          # list documents for a specific topic
```

---

## `review`

Send content to Google Gemini for multimodal quality review.

```bash
solid-cli review text "Check for clarity" --file essay.txt
solid-cli review text "Review this code" --input "def foo(): pass"
solid-cli review image "Describe this image" --file photo.png
solid-cli review video "Summarize key events" --file clip.mp4
solid-cli review audio "Transcribe this" --file recording.mp3
solid-cli review doc "Summarize this PDF" --file report.pdf
solid-cli review text "Review code" --file app.py --category code-reviews
```

**Arguments:**

| Position | Required | Description |
|---|---|---|
| 1st | Yes | Media type: `text`, `image`, `video`, `audio`, `doc` |
| 2nd+ | Yes | Prompt / instructions for the review |

**Flags:**

| Flag | Description |
|---|---|
| `--file <path>` | Path to the file to review (required for non-text types) |
| `--input <text>` | Inline text to review (text type only) |
| `--category <name>` | Custom category for organizing feedback (default: media type) |

**Supported formats:**
- **text** — `.txt`, `.py`, `.md`, `.js`, `.html`, or any text file
- **image** — `.png`, `.jpg`, `.gif`, `.webp`, `.svg`
- **video** — `.mp4`, `.webm`, `.mov`, `.avi`
- **audio** — `.mp3`, `.ogg`, `.wav`, `.flac`, `.m4a`
- **doc** — `.pdf`

**Output:** `feedback/<category>/review_<timestamp>_<type>_<source>.md`

---

## `feedback`

Browse and read feedback artifacts from Gemini reviews.

```bash
solid-cli feedback                        # list all feedback categories
solid-cli feedback image                  # list all image review documents
solid-cli feedback image --read 1         # read feedback document #1
```

**Flags:**

| Flag | Values | Description |
|---|---|---|
| `--read` | integer | Read a specific numbered document |

---

## `download`

Download sample test media files for use with the review command.

```bash
solid-cli download samples                # download all types
solid-cli download image                  # just a sample image
solid-cli download video                  # just a sample video
solid-cli download audio                  # just sample audio
solid-cli download text                   # just sample text
```

Files are saved to `samples/`. If a file already exists, it is skipped.

---

## `greet`

Greet someone by name.

```bash
solid-cli greet              # Hello, World!
solid-cli greet Alice        # Hello, Alice!
```

---

## `version`

Display the CLI version.

```bash
solid-cli version
```
