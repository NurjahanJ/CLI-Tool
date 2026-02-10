"""
DownloadCommand — fetch sample test media files from the web.

Usage:
    solid-cli download samples              # download all sample types
    solid-cli download image                # download a sample image
    solid-cli download video                # download a sample video
    solid-cli download audio                # download a sample audio

Downloads are saved to a samples/ directory for use with the review command.
"""

from __future__ import annotations

import os
from typing import Dict, Sequence

import httpx

from solid_cli.core.interfaces import Command, OutputPort

# Public-domain / CC0 sample files from reliable sources
_SAMPLES: Dict[str, Dict[str, str]] = {
    "image": {
        "url": "https://www.w3.org/Graphics/PNG/nurbcup2si.png",
        "filename": "sample_image.png",
    },
    "audio": {
        "url": "https://samplelib.com/lib/preview/mp3/sample-3s.mp3",
        "filename": "sample_audio.mp3",
    },
    "video": {
        "url": "https://samplelib.com/lib/preview/mp4/sample-5s.mp4",
        "filename": "sample_video.mp4",
    },
    "text": {
        "url": "",
        "filename": "sample_text.txt",
        "content": (
            "The quick brown fox jumps over the lazy dog.\n\n"
            "This is a sample text document for testing the review command.\n"
            "It contains multiple paragraphs with varying content.\n\n"
            "Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
            "Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. "
            "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris "
            "nisi ut aliquip ex ea commodo consequat.\n\n"
            "## Code Sample\n\n"
            "```python\ndef fibonacci(n):\n    if n <= 1:\n        return n\n"
            "    return fibonacci(n-1) + fibonacci(n-2)\n```\n"
        ),
    },
}


class DownloadCommand(Command):
    """Download sample test media files for use with the review command."""

    def __init__(self, samples_dir: str) -> None:
        self._samples_dir = samples_dir

    @property
    def name(self) -> str:
        return "download"

    @property
    def description(self) -> str:
        return "Download sample test files (download samples|image|video|audio|text)"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        if not args:
            output.display_error(
                "Usage: solid-cli download <samples|image|video|audio|text>"
            )
            return 1

        target = args[0].lower()
        os.makedirs(self._samples_dir, exist_ok=True)

        if target == "samples":
            types_to_download = list(_SAMPLES.keys())
        elif target in _SAMPLES:
            types_to_download = [target]
        else:
            output.display_error(
                f"Unknown type '{target}'. Choose: samples, image, video, audio, text"
            )
            return 1

        output.display(f"\nDownloading to: {self._samples_dir}\n")

        for media_type in types_to_download:
            info = _SAMPLES[media_type]
            dest = os.path.join(self._samples_dir, info["filename"])

            if os.path.isfile(dest):
                output.display(f"  [{media_type}] Already exists: {dest}")
                continue

            if media_type == "text":
                # Write text sample directly
                with open(dest, "w", encoding="utf-8") as f:
                    f.write(info.get("content", ""))
                output.display(f"  [{media_type}] Created: {dest}")
                continue

            url = info["url"]
            output.display(f"  [{media_type}] Downloading: {url}")

            try:
                with httpx.Client(follow_redirects=True, timeout=120.0) as client:
                    resp = client.get(url)
                    resp.raise_for_status()
                    with open(dest, "wb") as f:
                        f.write(resp.content)
                output.display(f"  [{media_type}] Saved: {dest} ({len(resp.content)} bytes)")
            except Exception as exc:
                output.display_error(f"  [{media_type}] Download failed: {exc}")

        output.display("\nDone. Use 'solid-cli review <type> <prompt> --file <path>' to review.\n")
        return 0
