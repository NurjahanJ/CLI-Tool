# Contributing

How to extend SOLID CLI with new commands, write tests, and maintain the architecture.

## Adding a New Command

Adding a command requires exactly **two changes**:

### Step 1: Create the command file

Create a new file in `src/solid_cli/commands/`. Your command must implement the `Command` abstract base class.

```python
# src/solid_cli/commands/mycommand.py

from typing import Sequence
from solid_cli.core.interfaces import Command, OutputPort


class MyCommand(Command):

    @property
    def name(self) -> str:
        return "mycommand"

    @property
    def description(self) -> str:
        return "Short description shown in help"

    def execute(self, args: Sequence[str], output: OutputPort) -> int:
        # args = everything after the command name
        # output.display() for normal output
        # output.display_error() for errors
        # return 0 for success, 1 for failure
        output.display("Hello from my command!")
        return 0
```

### Step 2: Register it in the composition root

Open `src/solid_cli/main.py` and add two lines:

```python
from solid_cli.commands.mycommand import MyCommand

# Inside compose():
registry.register(MyCommand())
```

**That's it.** No other files need to change. The help command will automatically pick up your new command.

### If your command needs dependencies

Inject them through the constructor:

```python
class MyCommand(Command):
    def __init__(self, search_service: WebSearchService) -> None:
        self._search = search_service
```

Then wire it in `main.py`:

```python
registry.register(MyCommand(search_service))
```

Always depend on **abstractions** (from `core/`), never on concrete adapters.

## Adding a New Adapter

If you need to integrate a new external service:

1. Define an abstraction in `core/` (or reuse an existing one like `WebSearchService` or `ReviewService`)
2. Create a concrete implementation in `adapters/`
3. Instantiate and inject it in `main.py`

Example: to add a different search provider, create `adapters/my_search.py` implementing `WebSearchService`, then swap it in `main.py`.

## Writing Tests

All tests live in `tests/test_cli.py` and use **test doubles** — no real API calls.

### Test doubles pattern

```python
class FakeMyService(MyServiceABC):
    """Returns canned results."""

    def __init__(self, result: str = "fake") -> None:
        self._result = result

    def do_thing(self, input: str) -> str:
        return self._result
```

### Test structure

```python
class TestMyCommand:

    def test_happy_path(self) -> None:
        output = FakeOutput()
        service = FakeMyService(result="expected")
        cmd = MyCommand(service)
        code = cmd.execute(["arg1"], output)
        assert code == 0
        assert "expected" in "\n".join(output.messages)

    def test_no_args_returns_error(self) -> None:
        output = FakeOutput()
        service = FakeMyService()
        cmd = MyCommand(service)
        code = cmd.execute([], output)
        assert code == 1
```

### Running tests

```bash
python -m pytest tests/ -v
```

All 69 tests should pass with no API keys required.

## Code Style

- **No CLI framework** — argument parsing is done manually in each command
- **Type hints everywhere** — use `from __future__ import annotations` for forward references
- **Dataclasses for value objects** — use `@dataclass(frozen=True)` for immutable data
- **ABCs for abstractions** — all interfaces use `abc.ABC` and `@abstractmethod`
- **No comments unless necessary** — code should be self-documenting through naming

## Project Packaging

The project uses `pyproject.toml` with setuptools:

```toml
[project]
name = "solid-cli"
version = "1.0.0"
dependencies = [
    "openai>=1.60.0",
    "python-dotenv>=1.0.0",
    "google-genai>=1.0.0",
    "httpx>=0.23.0",
]

[project.scripts]
solid-cli = "solid_cli.main:main"
```

The `solid-cli` entry point calls `main()` in `src/solid_cli/main.py`.

## Pull Request Checklist

- [ ] New command file created in `commands/`
- [ ] Command registered in `main.py`
- [ ] Tests added with test doubles (no real API calls)
- [ ] All 69+ tests pass
- [ ] Dependencies on abstractions only (no adapter imports in commands)
