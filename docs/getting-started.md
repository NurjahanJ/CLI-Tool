# Getting Started

## Prerequisites

- **Python 3.10+**
- **OpenAI API key** — for web search and research features
- **Google Gemini API key** — for multimodal content review features

## Installation

Clone the repository and install in editable mode:

```bash
git clone <repo-url>
cd tools
pip install -e .
```

For production use:

```bash
pip install .
```

## Configuration

Create a `.env` file in the project root with your API keys:

```
OPENAI_API_KEY=sk-your-openai-key-here
GEMINI_API_KEY=your-gemini-key-here
```

The CLI automatically finds and loads this file from the current directory or any parent directory.

**Note:** Both keys are optional. If only one is provided, the commands for that provider will be available while the others are gracefully hidden.

## First Commands

### See what's available

```bash
solid-cli help
```

### Run a quick web search

```bash
solid-cli search "What is WebAssembly?"
```

### Research a topic autonomously

```bash
solid-cli research "Quantum Computing" --queries 4
```

This generates 4 sub-queries using an LLM, searches each one, and saves organized markdown documents to `research/quantum-computing/`.

### Review an image with Gemini

```bash
solid-cli download samples
solid-cli review image "Describe this image in detail" --file samples/sample_image.png
```

### Browse your knowledge base

```bash
solid-cli knowledge
solid-cli read "Quantum Computing"
```

### Get the AI agent onboarding guide

```bash
solid-cli agent-help
```

## What Gets Created

After using the tool, your project directory will contain:

```
research/          # Web research documents (gitignored)
feedback/          # Gemini review feedback (gitignored)
samples/           # Downloaded test media (gitignored)
```

Each is organized into subdirectories by topic or category, with all documents in markdown format including YAML frontmatter metadata.

## Next Steps

- Read the [Commands Reference](commands.md) for full details on every command
- Read [Architecture](architecture.md) to understand how the code is structured
- Read [Contributing](contributing.md) to learn how to add your own commands
