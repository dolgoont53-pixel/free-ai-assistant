<p align="center">
  <a href="https://dolgoont53-pixel.github.io/free-ai-assistant/"><img src="docs/social.png" width="900" alt="Mosspeak — Explore your code on your own PC. Local AI for Windows powered by Ollama."></a>
</p>
<h1 align="center">Mosspeak · Free AI Assistant</h1>
<p align="center">Search your code, check Python files and dictate questions in English.<br>Connect Ollama for local AI chat. No API key or subscription required.</p>
<p align="center">
  <strong><a href="https://dolgoont53-pixel.github.io/free-ai-assistant/#demo">Watch the 30-second demo</a></strong> ·
  <strong><a href="Download-and-Install/README.md">Installation guide</a></strong> ·
  <a href="docs/guide.md">User guide</a> ·
  <a href="benchmarks/README.md">Benchmark</a> ·
  <a href="https://www.youtube.com/@MosspeakAI">Mosspeak on YouTube</a>
</p>

## Download for Windows

| Version 1.2.0 · Windows x64 | Choose this if you want… |
| --- | --- |
| **[Windows installer](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/Local-Assistant-Local-Setup.exe)** · 61 MB | Both desktop and Browser Lite, with model setup inside the app |
| **[Portable Browser Lite](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/Browser-Lite.zip)** · 61 MB | Shorter replies in your browser without installing the desktop app |

**First time here?** Mosspeak is the new name for Free AI Assistant. [Version 1.2.0](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/tag/v1.2.0) opens as **Local Assistant**. For chat, install [Ollama for Windows](https://ollama.com/download/windows). Open **Local Assistant → Set up chat** and download **Qwen 3.5 · 4B** once for both modes. The [installation guide](Download-and-Install/README.md) walks through both options.

The Windows installer is unsigned. [Check your download](Download-and-Install/Troubleshooting.md#check-a-download) against the [published SHA-256 checksums](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/SHA256SUMS.txt).

## Try the two-file Python demo

Why do two orders share one shopping cart? Attach the [two example files](examples/README.md) in Code mode. Run `/find add_item`, then `/lint` to spot the shared list on line 4. Both commands work without a model and leave the attached code unexecuted.

[Watch the narrated demo](https://dolgoont53-pixel.github.io/free-ai-assistant/#demo) · [Watch on YouTube](https://www.youtube.com/shorts/uddCgfA82c0) · [Download the 60 fps video](https://dolgoont53-pixel.github.io/free-ai-assistant/demo.mp4?v=60fps) · [See Browser Lite](docs/browser-lite.png)

## What else can I do?

- **Explore a project.** Select **Code → Add folder**. Use `/find` with a function name, then ask which callers a change would affect. Use `/lint` to check Python and JSON without running the files.
- **Check a calculation.** Try `/calc 149.95 * 3 * 0.8` or attach a CSV and run `/stats Amount` to summarize a column.
- **Dictate a question.** Click the microphone, speak, then press **Stop**. Review the transcript before sending it or save the recording as a WAV file.

Project search can cover **up to one million tokens**. The model reads selected excerpts. Desktop uses an 8K chat or 16K coding window by default. Browser Lite uses 4K. See [models, commands and limits](docs/guide.md).

Our [reproducible search benchmark](benchmarks/README.md) measured a 17.32 ms median for a literal match in one million synthetic tokens already in memory. This excludes tokenization and AI generation.

## What stays on your PC

Chat and speech recognition run locally with the included settings. The app clears chat history when you close or reload the window. Model downloads and the optional `/search` and `/web` commands use the internet. [Read about voice and privacy](docs/guide.md#voice-and-privacy).

## Run from source

With Python 3.9+ and Ollama installed, open a terminal in the [extracted source folder](https://github.com/dolgoont53-pixel/free-ai-assistant/archive/refs/heads/main.zip).

```powershell
ollama pull qwen3.5:4b
py -3 -B desktop.py
```

This opens Browser Lite. For the terminal assistant, run `py -3 -B assistant.py`. On macOS or Linux use `python3` in place of `py -3`.

## Feedback and license

Did the two-file demo work on your machine? [Report a problem or request a feature](https://github.com/dolgoont53-pixel/free-ai-assistant/issues/new/choose). See [Contributing](CONTRIBUTING.md) for the code map, tests and Windows build steps.

Original project code is available under the [MIT license](LICENSE). Third-party components retain their own terms. See the [speech credits](local_assistant/voice/NOTICE.txt) and [tokenizer credits](local_assistant/encoding/NOTICE.txt).
