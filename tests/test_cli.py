"""Tests for the SOLID CLI framework.

Uses test doubles (FakeOutput, FakeSearchService, FakeLLMService)
to verify behaviour without touching stdout/stderr or making real API
calls — exactly the kind of seam Clean Architecture enables.
"""

import os
import tempfile
from typing import List

import solid_cli
from solid_cli.core.interfaces import OutputPort
from solid_cli.core.registry import CommandRegistry
from solid_cli.core.executor import CommandExecutor
from solid_cli.core.search_service import (
    Citation,
    LLMService,
    ResearchDocument,
    SearchDepth,
    SearchResult,
    WebSearchService,
)
from solid_cli.core.review_service import (
    FeedbackDocument,
    ReviewRequest,
    ReviewResult,
    ReviewService,
)
from solid_cli.core.research_engine import ResearchEngine
from solid_cli.commands.greet import GreetCommand
from solid_cli.commands.version import VersionCommand
from solid_cli.commands.help import HelpCommand
from solid_cli.commands.search import SearchCommand
from solid_cli.commands.knowledge import KnowledgeCommand
from solid_cli.commands.read import ReadCommand
from solid_cli.commands.summarize import SummarizeCommand
from solid_cli.commands.research import ResearchCommand
from solid_cli.commands.review import ReviewCommand
from solid_cli.commands.feedback import FeedbackCommand
from solid_cli.commands.download import DownloadCommand
from solid_cli.commands.agent_help import AgentHelpCommand
from solid_cli.adapters.file_document_writer import FileDocumentWriter
from solid_cli.adapters.file_feedback_writer import FileFeedbackWriter
from solid_cli.main import main


# ── Test Doubles ─────────────────────────────────────────────────────

class FakeOutput(OutputPort):
    """Captures output for assertions instead of writing to the console."""

    def __init__(self) -> None:
        self.messages: List[str] = []
        self.errors: List[str] = []

    def display(self, message: str) -> None:
        self.messages.append(message)

    def display_error(self, message: str) -> None:
        self.errors.append(message)


class FakeSearchService(WebSearchService):
    """Returns canned results without hitting any real API."""

    def __init__(self, content: str = "Fake result", citations: List[Citation] | None = None) -> None:
        self._content = content
        self._citations = citations or [Citation(url="https://example.com", title="Example")]

    def search(self, query: str, depth: SearchDepth = SearchDepth.FAST) -> SearchResult:
        return SearchResult(query=query, content=self._content, citations=self._citations, depth=depth)


class FailingSearchService(WebSearchService):
    """Always raises an exception."""

    def search(self, query: str, depth: SearchDepth = SearchDepth.FAST) -> SearchResult:
        raise RuntimeError("Network error")


class FakeLLMService(LLMService):
    """Returns canned LLM responses."""

    def __init__(self, response: str = "query one\nquery two\nquery three") -> None:
        self._response = response

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        return self._response


class FakeReviewService(ReviewService):
    """Returns canned review results without hitting Gemini."""

    def __init__(self, review_text: str = "Looks good. No issues found.") -> None:
        self._review_text = review_text

    def review(self, request: ReviewRequest) -> ReviewResult:
        source = request.file_path or "<inline>"
        return ReviewResult(
            media_type=request.media_type,
            source=source,
            review_text=self._review_text,
            prompt_used=request.prompt,
        )


class FailingReviewService(ReviewService):
    """Always raises an exception."""

    def review(self, request: ReviewRequest) -> ReviewResult:
        raise RuntimeError("Gemini API error")


# ── Registry Tests ───────────────────────────────────────────────────

class TestCommandRegistry:

    def test_register_and_retrieve(self) -> None:
        registry = CommandRegistry()
        cmd = GreetCommand()
        registry.register(cmd)
        assert registry.get("greet") is cmd

    def test_get_returns_none_for_unknown(self) -> None:
        registry = CommandRegistry()
        assert registry.get("nope") is None

    def test_duplicate_registration_raises(self) -> None:
        registry = CommandRegistry()
        registry.register(GreetCommand())
        try:
            registry.register(GreetCommand())
            assert False, "Expected ValueError"
        except ValueError:
            pass

    def test_all_commands_sorted(self) -> None:
        registry = CommandRegistry()
        registry.register(VersionCommand())
        registry.register(GreetCommand())
        names = [c.name for c in registry.all_commands()]
        assert names == ["greet", "version"]


# ── Executor Tests ───────────────────────────────────────────────────

class TestCommandExecutor:

    def test_executes_known_command(self) -> None:
        output = FakeOutput()
        registry = CommandRegistry()
        registry.register(GreetCommand())
        executor = CommandExecutor(registry, output)

        code = executor.execute("greet", ["Alice"])
        assert code == 0
        assert "Hello, Alice!" in output.messages

    def test_unknown_command_returns_error(self) -> None:
        output = FakeOutput()
        registry = CommandRegistry()
        executor = CommandExecutor(registry, output)

        code = executor.execute("bogus", [])
        assert code == 1
        assert len(output.errors) == 1


# ── Command Tests ────────────────────────────────────────────────────

class TestGreetCommand:

    def test_default_greeting(self) -> None:
        output = FakeOutput()
        code = GreetCommand().execute([], output)
        assert code == 0
        assert "Hello, World!" in output.messages

    def test_named_greeting(self) -> None:
        output = FakeOutput()
        code = GreetCommand().execute(["Bob"], output)
        assert code == 0
        assert "Hello, Bob!" in output.messages


class TestVersionCommand:

    def test_displays_version(self) -> None:
        output = FakeOutput()
        code = VersionCommand().execute([], output)
        assert code == 0
        assert f"solid-cli v{solid_cli.__version__}" in output.messages


class TestHelpCommand:

    def test_lists_all_commands(self) -> None:
        output = FakeOutput()
        registry = CommandRegistry()
        registry.register(GreetCommand())
        registry.register(VersionCommand())
        registry.register(HelpCommand(registry))

        code = HelpCommand(registry).execute([], output)
        assert code == 0
        text = "\n".join(output.messages)
        assert "greet" in text
        assert "version" in text
        assert "help" in text


# ── SearchCommand Tests ──────────────────────────────────────────────

class TestSearchCommand:

    def test_successful_search(self) -> None:
        output = FakeOutput()
        service = FakeSearchService(content="AI is evolving fast.")
        cmd = SearchCommand(service)
        code = cmd.execute(["latest AI news"], output)
        assert code == 0
        text = "\n".join(output.messages)
        assert "AI is evolving fast." in text
        assert "Example" in text

    def test_no_query_returns_error(self) -> None:
        output = FakeOutput()
        service = FakeSearchService()
        cmd = SearchCommand(service)
        code = cmd.execute([], output)
        assert code == 1
        assert len(output.errors) == 1

    def test_search_failure_returns_error(self) -> None:
        output = FakeOutput()
        service = FailingSearchService()
        cmd = SearchCommand(service)
        code = cmd.execute(["anything"], output)
        assert code == 1
        assert any("Search failed" in e for e in output.errors)


# ── KnowledgeCommand Tests ──────────────────────────────────────────

class TestKnowledgeCommand:

    def test_empty_knowledge_base(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            cmd = KnowledgeCommand(writer)
            code = cmd.execute([], output)
            assert code == 0
            text = "\n".join(output.messages)
            assert "empty" in text.lower() or "Empty" in text

    def test_lists_existing_documents(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            doc = ResearchDocument(
                topic="test topic",
                filename="test_01_query.md",
                content="# Test",
            )
            writer.write(doc)
            cmd = KnowledgeCommand(writer)
            code = cmd.execute([], output)
            assert code == 0
            text = "\n".join(output.messages)
            assert "test_01_query.md" in text
            assert "1 document" in text


# ── ResearchEngine Tests ────────────────────────────────────────────

class TestResearchEngine:

    def test_full_research_pipeline(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeSearchService(content="Research content here.")
            writer = FileDocumentWriter(base_dir=tmpdir)
            engine = ResearchEngine(service, writer, output)

            code = engine.run("Test Topic", ["query one", "query two"])
            assert code == 0

            docs = writer.list_existing("Test Topic")
            assert len(docs) == 3  # 2 query docs + 1 index

            index_docs = [d for d in docs if "INDEX" in d]
            assert len(index_docs) == 1

    def test_all_searches_fail(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FailingSearchService()
            writer = FileDocumentWriter(base_dir=tmpdir)
            engine = ResearchEngine(service, writer, output)

            code = engine.run("Failing Topic", ["q1", "q2"])
            assert code == 1

    def test_with_depth_parameter(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeSearchService(content="Deep content.")
            writer = FileDocumentWriter(base_dir=tmpdir)
            engine = ResearchEngine(service, writer, output)

            code = engine.run("Deep Topic", ["q1"], depth=SearchDepth.AGENTIC)
            assert code == 0
            text = "\n".join(output.messages)
            assert "agentic" in text.lower()

    def test_follow_up_rounds_with_llm(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeSearchService(content="Initial research.")
            writer = FileDocumentWriter(base_dir=tmpdir)
            llm = FakeLLMService(response="follow up query one\nfollow up query two")
            engine = ResearchEngine(service, writer, output, llm=llm)

            code = engine.run("Topic", ["initial query"], follow_up_rounds=1)
            assert code == 0

            docs = writer.list_existing("Topic")
            # 1 initial + 2 follow-up + 1 index = 4
            assert len(docs) == 4

    def test_follow_up_stops_when_complete(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeSearchService(content="Thorough content.")
            writer = FileDocumentWriter(base_dir=tmpdir)
            llm = FakeLLMService(response="COMPLETE")
            engine = ResearchEngine(service, writer, output, llm=llm)

            code = engine.run("Topic", ["q1"], follow_up_rounds=3)
            assert code == 0
            text = "\n".join(output.messages)
            assert "thorough" in text.lower()

    def test_follow_up_skipped_without_llm(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeSearchService(content="Content.")
            writer = FileDocumentWriter(base_dir=tmpdir)
            engine = ResearchEngine(service, writer, output, llm=None)

            code = engine.run("Topic", ["q1"], follow_up_rounds=2)
            assert code == 0
            text = "\n".join(output.messages)
            assert "Skipping follow-up" in text

    def test_documents_have_yaml_frontmatter(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeSearchService(content="Content with frontmatter.")
            writer = FileDocumentWriter(base_dir=tmpdir)
            engine = ResearchEngine(service, writer, output)

            engine.run("FM Topic", ["query"])
            docs = writer.list_existing("FM Topic")
            content_docs = [d for d in docs if "INDEX" not in d]
            text = writer.read_document(content_docs[0])
            assert text.startswith("---")
            assert "topic:" in text
            assert "depth:" in text


# ── ResearchCommand Tests ───────────────────────────────────────────

class TestResearchCommand:

    def test_generates_queries_and_runs(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeSearchService(content="Research result.")
            writer = FileDocumentWriter(base_dir=tmpdir)
            llm = FakeLLMService(response="sub query one\nsub query two")
            cmd = ResearchCommand(service, writer, llm)

            code = cmd.execute(["Test Topic", "--queries", "2"], output)
            assert code == 0
            docs = writer.list_existing("Test Topic")
            assert len(docs) >= 3  # 2 query docs + 1 index

    def test_no_args_returns_error(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeSearchService()
            writer = FileDocumentWriter(base_dir=tmpdir)
            llm = FakeLLMService()
            cmd = ResearchCommand(service, writer, llm)
            code = cmd.execute([], output)
            assert code == 1

    def test_depth_flag_parsed(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeSearchService(content="Agentic result.")
            writer = FileDocumentWriter(base_dir=tmpdir)
            llm = FakeLLMService(response="q1\nq2")
            cmd = ResearchCommand(service, writer, llm)

            code = cmd.execute(
                ["Topic", "--depth", "agentic", "--queries", "2"], output,
            )
            assert code == 0
            text = "\n".join(output.messages)
            assert "agentic" in text.lower()


# ── ReadCommand Tests ───────────────────────────────────────────────

class TestReadCommand:

    def test_reads_index_by_default(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            writer.write(ResearchDocument("my topic", "my-topic_INDEX.md", "# Index Content"))
            writer.write(ResearchDocument("my topic", "my-topic_01_q.md", "# Doc 1"))

            cmd = ReadCommand(writer)
            code = cmd.execute(["my topic"], output)
            assert code == 0
            text = "\n".join(output.messages)
            assert "Index Content" in text

    def test_reads_specific_doc_number(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            writer.write(ResearchDocument("my topic", "my-topic_01_first.md", "# First"))
            writer.write(ResearchDocument("my topic", "my-topic_02_second.md", "# Second"))

            cmd = ReadCommand(writer)
            code = cmd.execute(["my topic", "--doc", "2"], output)
            assert code == 0
            text = "\n".join(output.messages)
            assert "Second" in text

    def test_reads_summary(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            writer.write(ResearchDocument("my topic", "my-topic_SUMMARY.md", "# Summary Here"))

            cmd = ReadCommand(writer)
            code = cmd.execute(["my topic", "--summary"], output)
            assert code == 0
            text = "\n".join(output.messages)
            assert "Summary Here" in text

    def test_no_topic_returns_error(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            cmd = ReadCommand(writer)
            code = cmd.execute([], output)
            assert code == 1

    def test_missing_topic_returns_error(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            cmd = ReadCommand(writer)
            code = cmd.execute(["nonexistent"], output)
            assert code == 1


# ── SummarizeCommand Tests ──────────────────────────────────────────

class TestSummarizeCommand:

    def test_summarizes_existing_research(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            writer.write(ResearchDocument("my topic", "my-topic_01_q.md", "# Research content A"))
            writer.write(ResearchDocument("my topic", "my-topic_02_q.md", "# Research content B"))

            llm = FakeLLMService(response="## Executive Summary\nKey findings here.")
            cmd = SummarizeCommand(writer, llm)
            code = cmd.execute(["my topic"], output)
            assert code == 0

            # Summary document should be saved
            docs = writer.list_existing("my topic")
            summary_docs = [d for d in docs if "SUMMARY" in d]
            assert len(summary_docs) == 1

    def test_no_topic_returns_error(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            llm = FakeLLMService()
            cmd = SummarizeCommand(writer, llm)
            code = cmd.execute([], output)
            assert code == 1

    def test_no_documents_returns_error(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            llm = FakeLLMService()
            cmd = SummarizeCommand(writer, llm)
            code = cmd.execute(["nonexistent topic"], output)
            assert code == 1


# ── FileDocumentWriter Tests ────────────────────────────────────────

class TestFileDocumentWriter:

    def test_write_creates_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            doc = ResearchDocument(
                topic="My Topic", filename="doc.md", content="# Hello",
            )
            path = writer.write(doc)
            assert os.path.isfile(path)
            with open(path, encoding="utf-8") as f:
                assert f.read() == "# Hello"

    def test_list_existing_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            assert writer.list_existing() == []

    def test_list_existing_with_topic_filter(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            writer.write(ResearchDocument("topic-a", "a.md", "A"))
            writer.write(ResearchDocument("topic-b", "b.md", "B"))
            a_docs = writer.list_existing("topic-a")
            assert len(a_docs) == 1
            assert "a.md" in a_docs[0]

    def test_read_document(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            doc = ResearchDocument("topic", "test.md", "Hello World")
            path = writer.write(doc)
            content = writer.read_document(path)
            assert content == "Hello World"

    def test_list_topics(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            writer.write(ResearchDocument("alpha", "a.md", "A"))
            writer.write(ResearchDocument("beta", "b.md", "B"))
            topics = writer.list_topics()
            assert len(topics) == 2
            assert "alpha" in topics
            assert "beta" in topics

    def test_list_topics_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileDocumentWriter(base_dir=tmpdir)
            assert writer.list_topics() == []


# ── ReviewCommand Tests ─────────────────────────────────────────────

class TestReviewCommand:

    def test_review_text_inline(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeReviewService(review_text="Text looks great.")
            writer = FileFeedbackWriter(base_dir=tmpdir)
            cmd = ReviewCommand(service, writer)

            # Create a text file to review
            txt_path = os.path.join(tmpdir, "test.txt")
            with open(txt_path, "w") as f:
                f.write("Hello world")

            code = cmd.execute(["text", "Review this", "--file", txt_path], output)
            assert code == 0
            text = "\n".join(output.messages)
            assert "Text looks great." in text

            # Feedback should be saved
            docs = writer.list_existing()
            assert len(docs) == 1

    def test_review_image_requires_file(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeReviewService()
            writer = FileFeedbackWriter(base_dir=tmpdir)
            cmd = ReviewCommand(service, writer)
            code = cmd.execute(["image", "Describe this"], output)
            assert code == 1
            assert any("--file" in e for e in output.errors)

    def test_review_no_args_returns_error(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeReviewService()
            writer = FileFeedbackWriter(base_dir=tmpdir)
            cmd = ReviewCommand(service, writer)
            code = cmd.execute([], output)
            assert code == 1

    def test_review_unknown_type_returns_error(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeReviewService()
            writer = FileFeedbackWriter(base_dir=tmpdir)
            cmd = ReviewCommand(service, writer)
            code = cmd.execute(["hologram", "Review this"], output)
            assert code == 1

    def test_review_failure_returns_error(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FailingReviewService()
            writer = FileFeedbackWriter(base_dir=tmpdir)
            cmd = ReviewCommand(service, writer)

            txt_path = os.path.join(tmpdir, "test.txt")
            with open(txt_path, "w") as f:
                f.write("content")

            code = cmd.execute(["text", "Review", "--file", txt_path], output)
            assert code == 1
            assert any("Review failed" in e for e in output.errors)

    def test_review_with_custom_category(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            service = FakeReviewService(review_text="Code review done.")
            writer = FileFeedbackWriter(base_dir=tmpdir)
            cmd = ReviewCommand(service, writer)

            txt_path = os.path.join(tmpdir, "app.py")
            with open(txt_path, "w") as f:
                f.write("def foo(): pass")

            code = cmd.execute(
                ["text", "Review code", "--file", txt_path, "--category", "code-reviews"],
                output,
            )
            assert code == 0
            docs = writer.list_existing("code-reviews")
            assert len(docs) == 1


# ── FeedbackCommand Tests ──────────────────────────────────────────

class TestFeedbackCommand:

    def test_empty_feedback(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileFeedbackWriter(base_dir=tmpdir)
            cmd = FeedbackCommand(writer)
            code = cmd.execute([], output)
            assert code == 0
            text = "\n".join(output.messages)
            assert "No feedback" in text or "no feedback" in text.lower()

    def test_lists_categories(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileFeedbackWriter(base_dir=tmpdir)
            writer.write(FeedbackDocument("images", "r1.md", "# Review 1"))
            writer.write(FeedbackDocument("text", "r2.md", "# Review 2"))

            cmd = FeedbackCommand(writer)
            code = cmd.execute([], output)
            assert code == 0
            text = "\n".join(output.messages)
            assert "images" in text
            assert "text" in text

    def test_lists_docs_for_category(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileFeedbackWriter(base_dir=tmpdir)
            writer.write(FeedbackDocument("images", "r1.md", "# Review 1"))
            writer.write(FeedbackDocument("images", "r2.md", "# Review 2"))

            cmd = FeedbackCommand(writer)
            code = cmd.execute(["images"], output)
            assert code == 0
            text = "\n".join(output.messages)
            assert "r1.md" in text
            assert "r2.md" in text

    def test_reads_specific_doc(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileFeedbackWriter(base_dir=tmpdir)
            writer.write(FeedbackDocument("images", "r1.md", "# First Review Content"))

            cmd = FeedbackCommand(writer)
            code = cmd.execute(["images", "--read", "1"], output)
            assert code == 0
            text = "\n".join(output.messages)
            assert "First Review Content" in text

    def test_read_out_of_range(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileFeedbackWriter(base_dir=tmpdir)
            writer.write(FeedbackDocument("images", "r1.md", "# Review"))

            cmd = FeedbackCommand(writer)
            code = cmd.execute(["images", "--read", "5"], output)
            assert code == 1


# ── DownloadCommand Tests ──────────────────────────────────────────

class TestDownloadCommand:

    def test_download_text_sample(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            cmd = DownloadCommand(tmpdir)
            code = cmd.execute(["text"], output)
            assert code == 0
            assert os.path.isfile(os.path.join(tmpdir, "sample_text.txt"))

    def test_already_exists_skips(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            # Pre-create the file
            path = os.path.join(tmpdir, "sample_text.txt")
            with open(path, "w") as f:
                f.write("existing")

            cmd = DownloadCommand(tmpdir)
            code = cmd.execute(["text"], output)
            assert code == 0
            text = "\n".join(output.messages)
            assert "Already exists" in text

    def test_no_args_returns_error(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            cmd = DownloadCommand(tmpdir)
            code = cmd.execute([], output)
            assert code == 1

    def test_unknown_type_returns_error(self) -> None:
        output = FakeOutput()
        with tempfile.TemporaryDirectory() as tmpdir:
            cmd = DownloadCommand(tmpdir)
            code = cmd.execute(["hologram"], output)
            assert code == 1


# ── AgentHelpCommand Tests ─────────────────────────────────────────

class TestAgentHelpCommand:

    def test_full_guide(self) -> None:
        output = FakeOutput()
        cmd = AgentHelpCommand()
        code = cmd.execute([], output)
        assert code == 0
        text = "\n".join(output.messages)
        assert "ONBOARDING" in text
        assert "solid-cli" in text

    def test_research_topic(self) -> None:
        output = FakeOutput()
        cmd = AgentHelpCommand()
        code = cmd.execute(["research"], output)
        assert code == 0
        text = "\n".join(output.messages)
        assert "RESEARCH" in text

    def test_review_topic(self) -> None:
        output = FakeOutput()
        cmd = AgentHelpCommand()
        code = cmd.execute(["review"], output)
        assert code == 0
        text = "\n".join(output.messages)
        assert "REVIEW" in text

    def test_commands_topic(self) -> None:
        output = FakeOutput()
        cmd = AgentHelpCommand()
        code = cmd.execute(["commands"], output)
        assert code == 0
        text = "\n".join(output.messages)
        assert "COMMAND REFERENCE" in text

    def test_unknown_topic_returns_error(self) -> None:
        output = FakeOutput()
        cmd = AgentHelpCommand()
        code = cmd.execute(["nonexistent"], output)
        assert code == 1


# ── FileFeedbackWriter Tests ──────────────────────────────────────

class TestFileFeedbackWriter:

    def test_write_creates_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileFeedbackWriter(base_dir=tmpdir)
            doc = FeedbackDocument("images", "review.md", "# Review")
            path = writer.write(doc)
            assert os.path.isfile(path)
            with open(path, encoding="utf-8") as f:
                assert f.read() == "# Review"

    def test_list_existing_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileFeedbackWriter(base_dir=tmpdir)
            assert writer.list_existing() == []

    def test_list_existing_with_category(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileFeedbackWriter(base_dir=tmpdir)
            writer.write(FeedbackDocument("cat-a", "a.md", "A"))
            writer.write(FeedbackDocument("cat-b", "b.md", "B"))
            a_docs = writer.list_existing("cat-a")
            assert len(a_docs) == 1

    def test_read_document(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileFeedbackWriter(base_dir=tmpdir)
            doc = FeedbackDocument("test", "doc.md", "Hello Feedback")
            path = writer.write(doc)
            content = writer.read_document(path)
            assert content == "Hello Feedback"

    def test_list_categories(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileFeedbackWriter(base_dir=tmpdir)
            writer.write(FeedbackDocument("alpha", "a.md", "A"))
            writer.write(FeedbackDocument("beta", "b.md", "B"))
            cats = writer.list_categories()
            assert len(cats) == 2
            assert "alpha" in cats
            assert "beta" in cats

    def test_list_categories_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileFeedbackWriter(base_dir=tmpdir)
            assert writer.list_categories() == []


# ── Integration: main() ─────────────────────────────────────────────

class TestMain:

    def test_main_greet(self) -> None:
        code = main(["greet", "World"])
        assert code == 0

    def test_main_help_default(self) -> None:
        code = main([])
        assert code == 0

    def test_main_unknown(self) -> None:
        code = main(["nonexistent"])
        assert code == 1

    def test_main_agent_help(self) -> None:
        code = main(["agent-help"])
        assert code == 0
