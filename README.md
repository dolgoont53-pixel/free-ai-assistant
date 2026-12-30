<p align="center">
  <img src="docs/logo.svg" alt="" width="72" height="72">
</p>
<h1 align="center">Free AI Assistant</h1>
<p align="center">Chat with a local Ollama model, search your code and dictate questions in English.<br>Runs on your PC without an API key or subscription.</p>
<p align="center">
  <strong><a href="Download-and-Install/README.md">Installation guide</a></strong> ·
  <a href="docs/guide.md">User guide</a> ·
  <a href="Download-and-Install/Troubleshooting.md">Troubleshooting</a> ·
  <a href="https://github.com/dolgoont53-pixel/free-ai-assistant/releases/tag/v1.2.0">Release notes</a>
</p>

## Download for Windows

| Version 1.2.0 · Windows x64 | Choose this if you want… |
| --- | --- |
| **[Windows installer](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/Local-Assistant-Local-Setup.exe)** · 61 MB | Both desktop and Browser Lite, with model setup inside the app |
| **[Portable Browser Lite](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/Browser-Lite.zip)** · 61 MB | Shorter replies in your browser without installing the desktop app |

**First time here?** Install [Ollama for Windows](https://ollama.com/download/windows), then run the Windows installer. Open **Local Assistant → Set up chat** and download **Qwen 3.5 · 4B** once for both modes. The [installation guide](Download-and-Install/README.md) walks through both options.

The Windows installer is unsigned. [Check your download](Download-and-Install/Troubleshooting.md#check-a-download) against the [published SHA-256 checksums](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/SHA256SUMS.txt).

<p align="center">
  <img src="docs/browser-lite.png" width="720" alt="Browser Lite with Qwen 3.5 4B selected, a message box, Code mode and a microphone">
</p>

## Try it

- **Explore a project.** Select **Code → Add folder**. Use `/find` with a function name, then ask which callers a change would affect. Use `/lint` to check Python and JSON without running the files.
- **Check a calculation.** Try `/calc 149.95 * 3 * 0.8` or attach a CSV and run `/stats Amount` to summarize a column.
- **Dictate a question.** Click the microphone, speak, then press **Stop**. Review the transcript before sending it or save the recording as a WAV file.

Project search can cover **up to one million tokens**. The model reads selected excerpts. Desktop uses an 8K chat or 16K coding window by default. Browser Lite uses 4K. See [models, commands and limits](docs/guide.md).

## What stays on your PC

Chat and speech recognition run locally with the included settings. The app clears chat history when you close or reload the window. Model downloads and the optional `/search` and `/web` commands use the internet. [Read about voice and privacy](docs/guide.md#voice-and-privacy).

## Run from source

With Python 3.9+ and Ollama installed, open a terminal in the [extracted source folder](https://github.com/dolgoont53-pixel/free-ai-assistant/archive/refs/heads/main.zip).

```powershell
ollama pull qwen3.5:4b
py -3 -B desktop.py
```

This opens Browser Lite. For the terminal assistant, run `py -3 -B assistant.py`. On macOS or Linux use `python3` in place of `py -3`.

[Code map, tests and Windows builds](CONTRIBUTING.md) · [Report an issue](https://github.com/dolgoont53-pixel/free-ai-assistant/issues/new/choose) · [Speech credits](local_assistant/voice/NOTICE.txt) · [Tokenizer credits](local_assistant/encoding/NOTICE.txt)
