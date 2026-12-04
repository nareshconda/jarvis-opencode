# Contributing

Issues and pull requests are welcome.

- jnc is one Python file with no dependencies beyond the standard library (Python 3.9+). Please keep it that way.
- Run the tests before opening a pull request: `python3 -m unittest discover -s tests -v`
- If you change how jnc talks to Ollama or OpenCode, say which versions you tested with,
  and include the output of `jnc --test <slot>` from a real machine.
- Don't include IP addresses, tokens or hostnames from your own network in issues or logs.
