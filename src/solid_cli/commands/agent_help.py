"""
AgentHelpCommand — comprehensive onboarding guide for AI agents.

Usage:
    solid-cli agent-help                    # full onboarding guide
    solid-cli agent-help research           # help for research workflow
    solid-cli agent-help review             # help for review workflow
    solid-cli agent-help commands           # list all commands with details

This command outputs structured documentation that any AI agent can
parse to understand how to use the CLI autonomously.
"""

from __future__ import annotations

from typing import Sequence

from solid_cli.core.interfaces import Command, OutputPort

_FULL_GUIDE = '''
================================================================================
  SOLID-CLI — AI AGENT ONBOARDING GUIDE
================================================================================

You are interacting with solid-cli, an autonomous research and review tool.
Below is everything you need to operate it independently.

## ENVIRONMENT

- The CLI is invoked as: solid-cli <command> [args] [--flags]
- API keys are loaded from .env (OPENAI_API_KEY, GEMINI_API_KEY)
- Research output goes to: ./research/<topic-slug>/
- Feedback output goes to: ./feedback/<category>/
- Sample media files go to: ./samples/

## CORE WORKFLOWS

### 1. Web Research Workflow

Step 1: Research a topic (generates sub-queries, searches, saves docs)
  $ solid-cli research "Your Topic" --queries 5 --follow-up 2

Step 2: Browse what was saved
  $ solid-cli knowledge "Your Topic"

Step 3: Read a specific document
  $ solid-cli read "Your Topic" --doc 1

Step 4: Generate an executive summary
  $ solid-cli summarize "Your Topic"

Step 5: Read the summary
  $ solid-cli read "Your Topic" --summary

### 2. Content Review Workflow (Gemini)

Step 1: Download sample test files (optional, for testing)
  $ solid-cli download samples

Step 2: Review content
  $ solid-cli review text "Review this for clarity" --file path/to/file.txt
  $ solid-cli review text "Review this code" --input "def foo(): pass"
  $ solid-cli review image "Describe what you see" --file path/to/image.png
  $ solid-cli review video "Summarize this video" --file path/to/video.mp4
  $ solid-cli review audio "Transcribe this" --file path/to/audio.mp3

Step 3: Browse feedback
  $ solid-cli feedback
  $ solid-cli feedback image
  $ solid-cli feedback image --read 1

### 3. Quick Search

  $ solid-cli search "your question here"
  $ solid-cli search --depth agentic "complex question"
  $ solid-cli search --depth deep "thorough investigation"

## ALL COMMANDS REFERENCE

  help          Show basic help
  agent-help    This onboarding guide (agent-help [topic])
  search        Web search (--depth fast|agentic|deep)
  research      Autonomous research (--queries N --depth X --follow-up N)
  summarize     Executive summary of a researched topic
  read          Display a research document (--doc N, --summary)
  knowledge     Browse the research knowledge base
  review        Gemini multimodal review (review <type> <prompt> --file <path>)
  feedback      Browse feedback artifacts (feedback [category] [--read N])
  download      Download sample test files (download samples|image|video|audio|text)
  greet         Greet someone by name
  version       Display CLI version

## REVIEW MEDIA TYPES

  text      Plain text or code files (.txt, .py, .md, etc.)
  image     Images (.png, .jpg, .gif, .webp, etc.)
  video     Video files (.mp4, .webm, .mov, etc.)
  audio     Audio files (.mp3, .ogg, .wav, .flac, etc.)
  doc       Documents (.pdf)

## SEARCH DEPTH LEVELS

  fast      gpt-4o-mini, single-pass, cheapest and fastest
  agentic   gpt-4o with reasoning, multi-step autonomous search
  deep      gpt-4o with high reasoning effort, extended investigation

## OUTPUT STRUCTURE

  research/<topic-slug>/
    <topic>_INDEX.md           Master index with all document links + sources
    <topic>_SUMMARY.md         Executive summary (after running summarize)
    <topic>_01_<query>.md      Per-query research documents
    <topic>_02_<query>.md      Each has YAML frontmatter + citations

  feedback/<category>/
    review_<timestamp>_<type>_<source>.md   Per-review feedback documents
                                            Each has YAML frontmatter + review text

  samples/
    sample_image.png           Sample image for testing
    sample_audio.ogg           Sample audio for testing
    sample_video.webm          Sample video for testing
    sample_text.txt            Sample text for testing

## TIPS FOR AUTONOMOUS OPERATION

1. Always start with 'solid-cli agent-help' to understand capabilities
2. Use 'solid-cli download samples' to get test media before reviewing
3. Use --follow-up with research for deeper, gap-filling investigation
4. Use 'solid-cli feedback' to track all review artifacts
5. Use 'solid-cli knowledge' to see all research topics
6. Chain commands: research -> summarize -> read --summary
7. Review your own generated code with: solid-cli review text "Review for bugs" --file code.py
8. Organize reviews by category with --category flag

================================================================================
'''

_TOPIC_GUIDES = {
    "research": '''
## RESEARCH WORKFLOW GUIDE

### Basic Research
  $ solid-cli research "Topic Name" --queries 4

### Deep Research with Follow-up
  $ solid-cli research "Topic Name" --queries 5 --depth agentic --follow-up 2

### Browse Results
  $ solid-cli knowledge "Topic Name"
  $ solid-cli read "Topic Name"
  $ solid-cli read "Topic Name" --doc 2

### Summarize
  $ solid-cli summarize "Topic Name"
  $ solid-cli read "Topic Name" --summary

### Flags
  --queries N       Number of sub-queries to generate (default: 4)
  --depth X         Search depth: fast (default), agentic, deep
  --follow-up N     Rounds of iterative gap-analysis deepening
''',
    "review": '''
## REVIEW WORKFLOW GUIDE

### Review Text
  $ solid-cli review text "Check for clarity and grammar" --file essay.txt
  $ solid-cli review text "Review this Python code for bugs" --file app.py
  $ solid-cli review text "Analyze this" --input "inline text here"

### Review Images
  $ solid-cli review image "Describe this image in detail" --file photo.png
  $ solid-cli review image "Is this UI design accessible?" --file mockup.png

### Review Video
  $ solid-cli review video "Summarize key events with timestamps" --file clip.mp4

### Review Audio
  $ solid-cli review audio "Transcribe and summarize" --file recording.mp3

### Browse Feedback
  $ solid-cli feedback                    # list all categories
  $ solid-cli feedback text               # list text reviews
  $ solid-cli feedback text --read 1      # read specific feedback

### Custom Categories
  $ solid-cli review text "Review" --file code.py --category code-reviews
''',
    "commands": '''
## FULL COMMAND REFERENCE

  solid-cli help
  solid-cli agent-help [research|review|commands]
  solid-cli version
  solid-cli greet [name]

  solid-cli search "<query>" [--depth fast|agentic|deep]

  solid-cli research "<topic>" [--queries N] [--depth fast|agentic|deep] [--follow-up N]
  solid-cli summarize "<topic>"
  solid-cli read "<topic>" [--doc N] [--summary]
  solid-cli knowledge ["<topic>"]

  solid-cli download <samples|image|video|audio|text>
  solid-cli review <text|image|video|audio|doc> "<prompt>" [--file <path>] [--input <text>] [--category <name>]
  solid-cli feedback [<category>] [--read N]
''',
}


class AgentHelpCommand(Command):
    """Comprehensive onboarding guide for AI agents using this CLI."""

    @property
    def name(self) -> str:
        return "agent-help"

    @property
    def description(self) -> str:
        return "AI agent onboarding guide (agent-help [research|review|commands])"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        if args:
            topic = args[0].lower()
            if topic in _TOPIC_GUIDES:
                output.display(_TOPIC_GUIDES[topic])
                return 0
            else:
                output.display_error(
                    f"Unknown topic '{topic}'. Choose: research, review, commands"
                )
                return 1

        output.display(_FULL_GUIDE)
        return 0
