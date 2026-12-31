# Contributing to Mosspeak

For installation help, see [Download and install](Download-and-Install/README.md). To report a problem, [open an issue](https://github.com/dolgoont53-pixel/free-ai-assistant/issues/new/choose). Include the edition, version, steps to reproduce and a small example with private details removed.

## Run from source

Clone the repository or extract the [source ZIP](https://github.com/dolgoont53-pixel/free-ai-assistant/archive/refs/heads/main.zip). Run the commands below from the repository root using Python 3.9 or newer. On macOS or Linux, substitute `python3` for `py -3`.

For chat, install [Ollama](https://ollama.com/download) and run `ollama pull qwen3.5:4b` once. You can run the offline tests without Ollama or model downloads.

| Task | Command |
| --- | --- |
| Start Browser Lite | `py -3 -B desktop.py` |
| Start the terminal assistant | `py -3 -B assistant.py` |
| Run all offline tests | `py -3 -B -m unittest discover -v` |
| Run the Browser Lite tests | `py -3 -B -m unittest tests.test_lite` |
| Reproduce the search benchmark | `py -3 -B benchmarks/search.py` |
| Build the Windows packages | `py -3 -B windows/build.py` |

Browser Lite prints its local address, normally `http://127.0.0.1:8765/`. Stop it with **Ctrl+C**. The terminal assistant accepts `/help` and `/quit`.

The bundled tokenizer targets Windows x64. On other platforms, install `tokenizers==0.22.2` in your Python environment for Qwen token counting. Without the tokenizer, the app uses a conservative UTF-8 byte budget and the full tokenizer test is skipped.

## Where to make a change

| Location | Responsibility |
| --- | --- |
| [local_assistant/assistant.py](local_assistant/assistant.py) | Chat, command routing, local model requests and the terminal interface |
| [local_assistant/project.py](local_assistant/project.py) | Project search, token budgets and static checks |
| [local_assistant/desktop.py](local_assistant/desktop.py) and [host.py](local_assistant/host.py) | Loopback HTTP server and Windows desktop integration |
| [local_assistant/lite.py](local_assistant/lite.py) | Browser Lite model selection and reply limits |
| [local_assistant/ui](local_assistant/ui) | Separate desktop and browser HTML, CSS and JavaScript |
| [local_assistant/voice](local_assistant/voice) and [encoding](local_assistant/encoding) | Speech recognition, tokenizer data and third-party notices |
| [tests](tests) | Offline behavior, package contents and local HTTP checks |
| [windows](windows) | WebView2 host, installer and portable ZIP build |

## Build on Windows

Use Windows x64 with the .NET Framework C# compiler. The [build script](windows/build.py) downloads pinned Python, WebView2 SDK and NSIS packages, checks their SHA-256 digests and caches them under `windows/cache/`. It writes the installer, portable ZIP and checksums to `windows/dist/`.

The build uses an explicit list of runtime files. If you add a module or asset, update `COMMON` or `DESKTOP` in the build script. The portable edition includes only the shared files and Browser Lite interface.

## Before opening a pull request

- Run the offline suite and add a focused test for changed behavior. Keep model calls mocked so tests work without a GPU.
- For interface changes, check both editions and include a screenshot with sample data. For packaging changes, rebuild and try both downloads from a clean folder.
- Update the [user guide](docs/guide.md) if a command, limit or setup step changes.
- Keep personal chat logs, keys, recordings, build caches and generated installers out of commits.
