# AI Agent Guide

This document explains how any AI agent can use SOLID CLI autonomously for research and content review.

## Quick Onboarding

Run this command first to get the full onboarding guide:

```bash
solid-cli agent-help
```

For topic-specific help:

```bash
solid-cli agent-help research    # research workflow
solid-cli agent-help review      # review workflow
solid-cli agent-help commands    # all commands
```

## Environment

- The CLI is invoked as: `solid-cli <command> [args] [--flags]`
- API keys are loaded from `.env` in the project root
- Research output: `./research/<topic-slug>/`
- Feedback output: `./feedback/<category>/`
- Sample media: `./samples/`

## Workflow 1: Autonomous Research

Use this workflow to research any topic and build a knowledge base.

```bash
# Step 1: Research a topic
solid-cli research "Your Topic" --queries 5 --follow-up 2

# Step 2: See what was saved
solid-cli knowledge "Your Topic"

# Step 3: Read specific documents
solid-cli read "Your Topic" --doc 1

# Step 4: Generate a summary
solid-cli summarize "Your Topic"

# Step 5: Read the summary
solid-cli read "Your Topic" --summary
```

### Research flags

| Flag | Description |
|---|---|
| `--queries N` | Number of sub-queries (default: 4) |
| `--depth fast\|agentic\|deep` | Search thoroughness |
| `--follow-up N` | Rounds of iterative gap-analysis deepening |

### Search depth

| Level | Model | Behavior |
|---|---|---|
| `fast` | gpt-4o-mini | Single-pass, cheapest |
| `agentic` | gpt-4o + reasoning | Multi-step autonomous search |
| `deep` | gpt-4o + high reasoning | Extended investigation |

## Workflow 2: Content Review via Gemini

Use this workflow to review any content (text, images, video, audio) through Gemini.

```bash
# Step 1: Download test samples (optional)
solid-cli download samples

# Step 2: Review content
solid-cli review text "Review for clarity" --file path/to/file.txt
solid-cli review text "Review this code" --input "def foo(): pass"
solid-cli review image "Describe this" --file path/to/image.png
solid-cli review video "Summarize this" --file path/to/video.mp4
solid-cli review audio "Transcribe this" --file path/to/audio.mp3

# Step 3: Browse feedback
solid-cli feedback
solid-cli feedback text --read 1
```

### Review types

| Type | File required | Example extensions |
|---|---|---|
| `text` | Optional (can use `--input`) | `.txt`, `.py`, `.md`, `.js` |
| `image` | Yes | `.png`, `.jpg`, `.gif`, `.webp` |
| `video` | Yes | `.mp4`, `.webm`, `.mov` |
| `audio` | Yes | `.mp3`, `.ogg`, `.wav`, `.flac` |
| `doc` | Yes | `.pdf` |

### Custom categories

Organize reviews into custom categories:

```bash
solid-cli review text "Review" --file app.py --category code-reviews
solid-cli feedback code-reviews --read 1
```

## Workflow 3: Quick Search

For one-off questions:

```bash
solid-cli search "your question here"
solid-cli search --depth agentic "complex question"
```

## Output Structure

```
research/<topic-slug>/
  <topic>_INDEX.md           # Master index linking all documents
  <topic>_SUMMARY.md         # Executive summary (after summarize)
  <topic>_01_<query>.md      # Per-query documents with YAML frontmatter
  <topic>_02_<query>.md

feedback/<category>/
  review_<timestamp>_<type>_<source>.md   # Per-review feedback with YAML frontmatter

samples/
  sample_image.png
  sample_audio.mp3
  sample_video.mp4
  sample_text.txt
```

## Tips for Autonomous Operation

1. Start with `solid-cli agent-help` to understand all capabilities
2. Use `solid-cli download samples` to get test media before reviewing
3. Use `--follow-up 2` with research for thorough coverage
4. Use `solid-cli feedback` to track all review artifacts
5. Chain commands: `research` → `summarize` → `read --summary`
6. Review your own code: `solid-cli review text "Review for bugs" --file code.py`
7. Use `--category` to organize reviews by purpose
8. Use `solid-cli knowledge` to check what topics already exist before researching

## Error Handling

- Commands return exit code `0` on success, `1` on failure
- Error messages are printed to stderr
- API rate limits (429) are reported clearly — retry after a short wait
- Missing files are reported with the path that was not found
- Missing API keys cause related commands to be hidden from `help`
