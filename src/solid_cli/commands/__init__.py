"""
Concrete command implementations.

To add a new command:
  1. Create a new module in this package.
  2. Define a class that inherits from ``Command``.
  3. Register it in ``solid_cli.main.compose()`` — the composition root.

That's it.  No existing file needs to be modified beyond the
composition root, honouring the Open/Closed Principle.
"""
