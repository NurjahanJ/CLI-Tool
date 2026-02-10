"""
ResearchEngine — the use-case / interactor for autonomous research.

This is pure business logic.  It depends only on core abstractions
(WebSearchService, DocumentWriter, OutputPort, LLMService) and never
on concrete infrastructure.  (Dependency Inversion Principle)

Single Responsibility: orchestrate a multi-query research session,
including optional iterative deepening via gap analysis.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import List, Optional, Sequence

from solid_cli.core.interfaces import OutputPort
from solid_cli.core.search_service import (
    Citation,
    DocumentWriter,
    LLMService,
    ResearchDocument,
    SearchDepth,
    SearchResult,
    WebSearchService,
)


def _slugify(text: str) -> str:
    """Turn arbitrary text into a filesystem-safe slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return re.sub(r"-+", "-", text).strip("-")[:80]


def _format_citations(citations: List[Citation]) -> str:
    if not citations:
        return ""
    lines = ["\n## Sources\n"]
    for i, c in enumerate(citations, 1):
        title = c.title or c.url
        lines.append(f"{i}. [{title}]({c.url})")
    return "\n".join(lines)


_DEPTH_LABELS = {
    SearchDepth.FAST: "fast",
    SearchDepth.AGENTIC: "agentic",
    SearchDepth.DEEP: "deep",
}


class ResearchEngine:
    """Runs an autonomous research session.

    Given a topic it:
      1. Executes each query via the WebSearchService at the chosen depth.
      2. Compiles results into well-structured markdown documents with
         YAML frontmatter metadata.
      3. Persists them via the DocumentWriter.
      4. Optionally performs iterative deepening: uses the LLM to
         identify gaps in the research and generates follow-up queries.
      5. Creates a master index document linking everything together.
    """

    def __init__(
        self,
        search_service: WebSearchService,
        document_writer: DocumentWriter,
        output: OutputPort,
        llm: Optional[LLMService] = None,
    ) -> None:
        self._search = search_service
        self._writer = document_writer
        self._output = output
        self._llm = llm

    def run(
        self,
        topic: str,
        queries: Sequence[str],
        depth: SearchDepth = SearchDepth.FAST,
        follow_up_rounds: int = 0,
    ) -> int:
        """Execute the full research pipeline.  Returns 0 on success."""
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        topic_slug = _slugify(topic)
        depth_label = _DEPTH_LABELS[depth]

        self._output.display(f"\n{'='*60}")
        self._output.display(f"  RESEARCH SESSION: {topic}")
        self._output.display(f"  Date: {timestamp}  |  Depth: {depth_label}")
        self._output.display(f"  Queries: {len(queries)}  |  Follow-up rounds: {follow_up_rounds}")
        self._output.display(f"{'='*60}\n")

        all_results: List[SearchResult] = []
        all_documents: List[str] = []
        all_queries: List[str] = list(queries)
        query_counter = 0

        # ── Initial round ────────────────────────────────────────
        query_counter, ok = self._execute_round(
            topic, list(queries), depth, timestamp, topic_slug,
            query_counter, all_results, all_documents,
        )
        if not ok and not all_results:
            self._output.display_error("No search results were obtained.")
            return 1

        # ── Follow-up rounds (iterative deepening) ───────────────
        for round_num in range(1, follow_up_rounds + 1):
            if not self._llm:
                self._output.display(
                    "\n  [Skipping follow-up: no LLM service available]"
                )
                break

            self._output.display(f"\n{'─'*60}")
            self._output.display(f"  FOLLOW-UP ROUND {round_num}/{follow_up_rounds}")
            self._output.display(f"{'─'*60}\n")

            gap_queries = self._identify_gaps(topic, all_results)
            if not gap_queries:
                self._output.display("  No gaps identified — research is thorough.")
                break

            for i, q in enumerate(gap_queries, 1):
                self._output.display(f"  Gap Q{i}: {q}")
            self._output.display("")

            all_queries.extend(gap_queries)
            query_counter, _ = self._execute_round(
                topic, gap_queries, depth, timestamp, topic_slug,
                query_counter, all_results, all_documents,
            )

        # ── Master index ─────────────────────────────────────────
        index_content = self._build_index(
            topic, timestamp, depth_label, all_queries,
            all_results, all_documents, follow_up_rounds,
        )
        index_doc = ResearchDocument(
            topic=topic,
            filename=f"{topic_slug}_INDEX.md",
            content=index_content,
        )
        index_path = self._writer.write(index_doc)
        self._output.display(f"\n  Master index: {index_path}")

        self._output.display(f"\n{'='*60}")
        self._output.display(
            f"  RESEARCH COMPLETE — {len(all_documents)} documents, "
            f"{len(self._collect_citations(all_results))} unique sources"
        )
        self._output.display(f"{'='*60}\n")
        return 0

    # ── Round execution ──────────────────────────────────────────

    def _execute_round(
        self,
        topic: str,
        queries: List[str],
        depth: SearchDepth,
        timestamp: str,
        topic_slug: str,
        counter: int,
        results_acc: List[SearchResult],
        docs_acc: List[str],
    ) -> tuple[int, bool]:
        """Run a batch of queries.  Returns (updated counter, any_success)."""
        any_success = False
        for query in queries:
            counter += 1
            self._output.display(f"[{counter}] Searching ({_DEPTH_LABELS[depth]}): {query}")
            try:
                result = self._search.search(query, depth=depth)
                results_acc.append(result)
                any_success = True
            except Exception as exc:
                self._output.display_error(f"  Search failed: {exc}")
                continue

            doc_content = self._build_query_document(
                topic, query, result, timestamp, counter, depth,
            )
            filename = f"{topic_slug}_{counter:02d}_{_slugify(query)}.md"
            doc = ResearchDocument(
                topic=topic, filename=filename, content=doc_content,
            )
            path = self._writer.write(doc)
            docs_acc.append(path)
            self._output.display(
                f"  -> Saved ({len(result.citations)} sources): {path}"
            )
        return counter, any_success

    # ── Gap analysis ─────────────────────────────────────────────

    def _identify_gaps(
        self, topic: str, results: List[SearchResult],
    ) -> List[str]:
        """Use the LLM to find knowledge gaps and generate follow-up queries."""
        assert self._llm is not None

        summaries = "\n\n".join(
            f"### {r.query}\n{r.content[:500]}..."
            if len(r.content) > 500 else f"### {r.query}\n{r.content}"
            for r in results
        )

        system_prompt = (
            "You are a research analyst. You have been given summaries of "
            "research already conducted on a topic. Your job is to identify "
            "2-3 important gaps, missing perspectives, or areas that need "
            "deeper investigation. Return ONLY the follow-up search queries, "
            "one per line, with no numbering or bullets. If the research is "
            "already thorough and complete, return the single word COMPLETE."
        )
        user_prompt = f"Topic: {topic}\n\nResearch so far:\n{summaries}"

        raw = self._llm.generate(system_prompt, user_prompt)
        if raw.strip().upper() == "COMPLETE":
            return []

        return [
            line.strip()
            for line in raw.strip().splitlines()
            if line.strip() and line.strip().upper() != "COMPLETE"
        ][:3]

    # ── Document builders ────────────────────────────────────────

    @staticmethod
    def _build_query_document(
        topic: str,
        query: str,
        result: SearchResult,
        date: str,
        idx: int,
        depth: SearchDepth,
    ) -> str:
        frontmatter = "\n".join([
            "---",
            f"topic: \"{topic}\"",
            f"query: \"{query}\"",
            f"date: {date}",
            f"depth: {_DEPTH_LABELS[depth]}",
            f"sources: {len(result.citations)}",
            f"document: {idx}",
            "---",
        ])
        body = "\n".join([
            f"# {query}",
            "",
            f"> Research on **{topic}** | Document #{idx}  ",
            f"> Retrieved: {date} | Depth: {_DEPTH_LABELS[depth]} | Sources: {len(result.citations)}",
            "",
            "---",
            "",
            result.content,
            "",
            _format_citations(result.citations),
        ])
        return f"{frontmatter}\n\n{body}"

    @staticmethod
    def _collect_citations(results: List[SearchResult]) -> List[Citation]:
        all_citations: List[Citation] = []
        seen_urls: set = set()
        for r in results:
            for c in r.citations:
                if c.url not in seen_urls:
                    all_citations.append(c)
                    seen_urls.add(c.url)
        return all_citations

    @staticmethod
    def _build_index(
        topic: str,
        date: str,
        depth_label: str,
        queries: Sequence[str],
        results: List[SearchResult],
        paths: List[str],
        follow_up_rounds: int,
    ) -> str:
        all_citations: List[Citation] = []
        seen_urls: set = set()
        for r in results:
            for c in r.citations:
                if c.url not in seen_urls:
                    all_citations.append(c)
                    seen_urls.add(c.url)

        frontmatter = "\n".join([
            "---",
            f"topic: \"{topic}\"",
            f"date: {date}",
            f"depth: {depth_label}",
            f"total_queries: {len(queries)}",
            f"total_documents: {len(paths)}",
            f"total_sources: {len(all_citations)}",
            f"follow_up_rounds: {follow_up_rounds}",
            "---",
        ])

        lines = [
            frontmatter,
            "",
            f"# Research Index: {topic}",
            "",
            f"> Generated: {date} | Depth: {depth_label}  ",
            f"> Documents: {len(paths)} | Sources: {len(all_citations)} | Follow-ups: {follow_up_rounds}",
            "",
            "## Documents",
            "",
        ]
        for i, path in enumerate(paths, 1):
            fname = path.replace("\\", "/").split("/")[-1]
            query = queries[i - 1] if i <= len(queries) else fname
            lines.append(f"{i}. [{query}](./{fname})")

        if all_citations:
            lines.append("")
            lines.append(f"## All Sources ({len(all_citations)})")
            lines.append("")
            for i, c in enumerate(all_citations, 1):
                title = c.title or c.url
                lines.append(f"{i}. [{title}]({c.url})")

        return "\n".join(lines)
