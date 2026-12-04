# Jarvis OpenCode (`jnc`)

**An offline coding agent for your terminal, running on your own Ollama machines.**

By [Naresh Conda](https://github.com/nareshconda) · MIT License

`jnc` lets small local models work on large codebases the way Claude Code does: piece by piece. It runs [OpenCode](https://opencode.ai) on Ollama models spread across up to three machines on your network. It sets the context window correctly, checks the model can really use tools, wakes sleeping PCs, and keeps everything offline.

```
Jarvis OpenCode by Naresh  ·  v1.1.0  ·  local brains, fully offline
Project: /home/me/my-app

  1  ● Mac    Fast    Qwen3 14B              32k
  2  ● Mac    Better  Qwen3 32B              32k
  3  ● Light  Fast    qwen3:8b               32k
  4  ● Light  Better  qwen3:14b              32k
  5  ● Heavy  Fast    gemma4:12b             32k
  6  ● Heavy  Better  qwen3:32b              32k

  t  Test a model        r  Restart app         q  Quit
```

> jnc is an independent project. It is not affiliated with or endorsed by OpenCode or Anomaly; it only launches the `opencode` you install yourself.

## Why

Whole-file tools such as Aider send entire files to the model, which doesn't work when one file is bigger than a local model's context window. OpenCode greps, reads line ranges and edits by replacing small blocks instead. In testing on a 10,000-line Python file (about 150k tokens), changing one line peaked at **about 7,200 tokens** of context.

Getting that to work reliably with Ollama took a few fixes, and jnc does them for you:

| Problem | What jnc does |
|---|---|
| Ollama's OpenAI endpoint ignores `num_ctx`, so models silently run at a small default context and forget the start of the conversation | Creates a copy of the model with the context built in (`jc-heavy-fast:32k`). It shares the original's weights, so it uses no extra disk. |
| Many models can't make real tool calls in Ollama: they print the call as text and nothing happens | Checks the model's `tools` capability before starting, and `jnc --test` proves it can edit a file |
| A small context fills up and gets summarised, and the summary forgets what was already checked, so the model loops | Session rules: grep for exact names, read ≤100 lines at a time, keep review findings in `.jnc-notes.md` |
| The PC with the GPU is asleep | Wakes it with Wake-on-LAN or a Home Assistant button, then waits for Ollama |
| Big models on Apple Silicon spill onto the CPU | Unloads other models, raises the GPU memory limit and purges the file cache over SSH (optional) |
| Coding tools phone home | Web search, web fetch, sharing, update checks and model-list downloads are all off. Shell commands ask first. |

## Requirements

- Linux or macOS with Python 3.9+ (standard library only)
- [OpenCode v2](https://opencode.ai): `curl -fsSL https://opencode.ai/v2/install | bash`
- One or more machines running [Ollama](https://ollama.com), reachable over the network (`OLLAMA_HOST=0.0.0.0` on each)
- At least one model that supports tool calling (see [Choosing models](#choosing-models))

## Install

```bash
git clone https://github.com/nareshconda/jarvis-opencode.git
cd jarvis-opencode
./install.sh          # copies jnc to ~/.local/bin
jnc --check           # creates ~/.config/jnc/config.env
```

Edit `~/.config/jnc/config.env` (every setting is explained in [`config.env.example`](config.env.example)). A one-machine setup only needs two lines:

```bash
OLLAMA_HEAVY_URL=http://192.168.1.22:11434
OLLAMA_HEAVY_FAST_MODEL=gemma4:12b
```

Then check that the model can really edit files:

```bash
jnc --check
jnc --test 5
```

## Usage

```bash
cd ~/my-project
jnc                  # menu
jnc 5                # straight into slot 5 (Heavy Fast)
jnc heavy-better     # by name
jnc 2 --dir ~/other  # work in another folder
jnc --test all       # edit-test every configured slot
jnc --list           # show slots, models and context sizes
jnc 5 -- --help      # anything after -- goes to opencode
```

Inside OpenCode, describe the change. The model greps, reads slices and edits; shell commands ask for approval. Leave with `/exit` or Ctrl+C. jnc then unloads the model so the GPU is free again (set `JARVIS_CODE_KEEP_LOADED=1` to keep it).

**Ask precise questions.** "Check `parse_config` and `load_rules` in app.py for bugs" works far better than "check the config code", because a common word matches hundreds of lines and fills the context.

## The six slots

| Slot | Machine | Use it for |
|---|---|---|
| 1 `mac-fast` · 2 `mac-better` | A Mac (Apple Silicon) | Unified memory fits bigger models |
| 3 `light-fast` · 4 `light-better` | A smaller GPU PC | Spare capacity |
| 5 `heavy-fast` · 6 `heavy-better` | Your main GPU PC | Everyday work |

Fast slots are for quick, small edits. Better slots, with bigger models, are for reviews and multi-file changes. Configure only the slots you have; the rest are skipped.

## Choosing models

A model must report `tools` under Capabilities in `ollama show <model>`, **and** actually use them. Always run `jnc --test <slot>`.

| Result | Meaning |
|---|---|
| `PASS` | The model edited the file through OpenCode's tools |
| `doesn't support tool calling` | Ollama has no tool template for it, so pick another model |
| `wrote the tool call as plain text` | The model knows the format but Ollama doesn't parse it (qwen2.5-coder does this). Use another model for that slot: `JARVIS_OPENCODE_MODEL_HEAVY_FAST=qwen3:14b` |

Tested by the author (December 2026, Ollama with OpenCode v2.4.3):

| Model | Hardware | Edit test |
|---|---|---|
| gemma4:12b | RTX 4070 Ti 12 GB | ✓ 24 s |
| gemma4 12B fine-tune | Mac, Apple Silicon 24 GB | ✓ 51 s |
| 9B text model | RTX 2060 Super 8 GB | ✓ 284 s (works, but slow) |
| Qwen 27B (IQ4_XS) | Mac, Apple Silicon 24 GB | ✓ |
| 27B code models | 8 GB and 12 GB GPUs | ✓, mostly on CPU so slow |
| qwen2.5-coder 7B/14B | any | ✗ plain-text tool calls |

## Context and memory

The default context is 32k tokens per slot. OpenCode's own instructions and tool definitions use about 7k before any code, so stay at 24k or above. If `ollama ps` on a machine shows a CPU/GPU split during a session, the model plus context doesn't fit in VRAM: lower that slot's context (`JARVIS_OPENCODE_CTX_HEAVY_FAST=24576`) or use a smaller model.

## Mac extras (optional)

macOS caps GPU memory at about 75% of RAM. For the Mac Better slot, jnc can raise that limit and clear the file cache before loading a big model. It needs SSH key login from the machine running jnc, plus passwordless sudo for exactly two commands on the Mac:

```bash
# on the Mac
sudo visudo -f /etc/sudoers.d/jnc
# add this line (replace "me" with your Mac user):
me ALL=(root) NOPASSWD: /usr/sbin/sysctl iogpu.wired_limit_mb=*, /usr/sbin/purge
```

Then set `MAC_IP`, `MAC_SSH_USER` and `MAC_GPU_WIRED_MB` (for example 20480 on a 24 GB Mac) in your config. `jnc --check` confirms SSH works.

## Waking sleeping PCs (optional)

Wake-on-LAN, sent from the machine running jnc:

```bash
NEW_PC_IP=192.168.1.22
JNC_WOL_HEAVY=aa:bb:cc:dd:ee:02
```

Or any Home Assistant button or switch:

```bash
HOME_ASSISTANT_URL=http://homeassistant.local:8123
HOME_ASSISTANT_TOKEN=...
JNC_WAKE_HEAVY_ENTITY=button.heavy_pc
```

## Project rules

On every session jnc writes a short rules file that OpenCode loads: work piece by piece, never open `.env` files or keys, compile-check Python after editing, never run destructive commands without asking. For rules specific to your project (which file is the live entry point, which folders to ignore, how to run its tests), add an `AGENTS.md` to the project folder. See [`examples/AGENTS.md`](examples/AGENTS.md). Keep it short, because it is sent with every request.

Set `JARVIS_RESTART_CMD` to give the agent (and menu option `r`) one exact command for restarting your app.

## Privacy

- Code and prompts go only to the Ollama URLs you configure.
- OpenCode's web search, web fetch and session sharing are disabled, along with its update checks and model-list download.
- `jnc --check` and the wake features talk only to your own machines and Home Assistant.
- Your config file holds IPs and possibly a Home Assistant token: keep it out of Git (the included `.gitignore` covers `*.env`).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Permission denied` running jnc | `chmod +x ~/.local/bin/jnc`, or reinstall with `./install.sh` |
| The model keeps summarising and re-reading the same code | Ask about named functions, use a Better slot, or raise that slot's context if VRAM allows |
| `Compaction summary reached the output token limit` | The context was full before the summary started. Same fixes as above. |
| Slow replies, `ollama ps` shows CPU | Lower the slot's context or use a smaller model |
| `UNPROTECTED PRIVATE KEY` in `--check` | `chmod 700 ~/.ssh; chmod 600 ~/.ssh/id_*; chmod 644 ~/.ssh/id_*.pub` |
| `Ollama ... isn't answering` | Set `OLLAMA_HOST=0.0.0.0` on that machine and restart Ollama |

## Development

```bash
python3 -m unittest discover -s tests -v
```

The tests are offline: they need no Ollama, OpenCode or network. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits

- [OpenCode](https://opencode.ai) (MIT) does the actual agent work; jnc configures and launches it.
- [Ollama](https://ollama.com) (MIT) runs the models.
- Built for [Jarvis](https://github.com/nareshconda/jarvis), my self-hosted home assistant, and usable on its own.

## License

[MIT](LICENSE) © 2026 Naresh Conda
