# Free AI Assistant

Chat with a local [Ollama](https://ollama.com/) model, search a codebase, and dictate questions in English. Use the Windows desktop app for longer answers or open Browser Lite for quick questions. Local chat needs no API key or subscription.

**[Download for Windows x64](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/Local-Assistant-Local-Setup.exe)** · **[Portable Browser Lite](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/Browser-Lite.zip)** · [Release notes and checksums](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/tag/v1.2.0)

![Browser Lite showing the local model, message box, Code button and microphone](docs/browser-lite.png)

## Get started

1. Install [Ollama for Windows](https://ollama.com/download/windows) and open it.
2. Choose one of the downloads above. Both include Python and the English speech model. Chat models are separate downloads.
3. **Desktop** — Run the installer, open Local Assistant from Start, and click the model name or **Set up chat**. Choose **Qwen 3.5 4B** for a smaller download or **9B** for Deep mode. The app reuses installed models.
4. **Portable Browser Lite** — Extract the whole ZIP, then double-click `Start Browser Lite.cmd`. Leave the launcher open while chatting. If you need a model, run `ollama pull qwen3.5:4b` in a terminal, then refresh the page.

The Windows installer is unsigned. You can [verify the SHA-256 checksums](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/SHA256SUMS.txt) or [run from source](#run-from-source). The desktop window uses [Microsoft Edge WebView2](https://developer.microsoft.com/en-us/microsoft-edge/webview2/).

## Choose a mode

| | Desktop | Browser Lite |
|---|---|---|
| Local models | Qwen 3.5 4B or 9B | Qwen 3.5 4B or an installed 2B |
| Active context | 8,192 tokens for chat, 16,384 for code | 4,096 tokens |
| Replies | Longer answers, optional Deep and draft review | One pass, up to 512 generated tokens or 768 for code |
| Project search | Up to 1 million searchable tokens | Same search with shorter excerpts |
| Voice and file tools | Included | Included |

The installer adds both shortcuts to Start. You can also choose **Preferences → Open Browser Lite** inside the desktop app. Each window starts a separate chat. Browser Lite uses only the last two exchanges for follow-ups.

## Work with code

Select **Code → Add folder** and pick a project. Try asking `Why does total_due return a negative price? Show the smallest fix and a regression test.` Including a file path, symbol name or line number helps the assistant find the right code.

The assistant ranks excerpts across up to 1,000 files, 16 MB of text and one million Qwen tokens. It looks for matching names, declarations, callers and tests. **Searchable tokens and active context are different.** The model sees selected passages, so it can miss a dependency. Syntax checks cannot prove a fix is correct. Review changes and run your own tests before applying a patch.

| Try this | What it does |
|---|---|
| `/find total_due` | Locate matching lines across attached files |
| `/symbols cart` | Find common declaration patterns matching a name |
| `/lint` | Check Python and JSON syntax and flag common Python mistakes |
| `/calc 149.95 * 3 * 0.8` | Calculate locally without calling a model |
| `/solve 3(x - 5) = 2/3` | Solve a linear equation |
| `/stats Amount` | Summarize a numeric column in a CSV or TSV |
| `/search Saturn rings` | Search Wikipedia or a configured SearXNG instance |
| `/web https://example.com Summarize this page` | Read public HTML or plain text |
| `/detach` | Remove attached files from future questions |
| `/clear` | Clear the current chat and attachments |

On desktop, use `/check` for a second pass with the selected model. Use `/deep` or `/review` for the Deep model. More passes take more time.

<details>
<summary>Advanced option for a full million-token context</summary>

**Tools → Full 1M context** uses `/million` for one text-only request. This mode needs a separately installed local model and enough memory for the full window. The default is `nemotron-3-nano:30b`. Set `OLLAMA_MILLION_MODEL` to choose another compatible installed model.

The app checks the model metadata and Ollama's allocated window before submitting the files. If either check fails, the request stops. The input, recent conversation, formatting and reply all share the window. Other models may count tokens differently. The full-window request path has been tested with simulated responses. No million-token hardware benchmark is claimed.

</details>

## Voice and privacy

- Click the microphone, allow access, then press **Stop**. Edit the English transcript before sending or choose **Save audio** to keep a WAV file. Recordings stop after two minutes.
- Speech recognition runs locally. Audio stays in memory unless you save it. Sending a message passes the transcript to the chat model.
- The app listens on `127.0.0.1` on your computer. No public server is created. Closing or reloading a chat clears its history. Preferences are stored locally.
- Remove secrets before attaching projects. Some hidden files and common dependency folders are skipped, but the filter cannot identify every credential.
- Search and webpage commands contact external sites and replace the current text sources. Do not include sensitive information in queries or URLs. Model downloads also need internet access.

## Run from source

Download and extract the [source ZIP](https://github.com/dolgoont53-pixel/free-ai-assistant/archive/refs/heads/main.zip) or clone this repository. With Python 3.9+ and Ollama installed, run the following from the project folder.

```powershell
ollama pull qwen3.5:4b
py -3 -B desktop.py
```

This opens Browser Lite. The launcher prints the local address, normally `http://127.0.0.1:8765/`. Press Ctrl+C in the terminal to stop it. For the command-line assistant, run `py -3 -B assistant.py` and type `/help`.

On Linux or macOS use `python3` instead of `py -3`. The included tokenizer extension targets Windows x64. On other platforms install `tokenizers==0.22.2` in a Python environment to enable Qwen token counting. Without it, the app uses a conservative UTF-8 byte budget.

## Build and test

Run the offline tests with `py -3 -B -m unittest discover -p "test_*.py"`. They exercise the project search, token budgets, local tools, draft checks and browser restrictions without loading chat models.

To build the Windows packages, run `py -3 -B windows/build.py` on Windows x64 with the .NET Framework C# compiler installed. The build downloads pinned Python, WebView2 SDK and NSIS packages, verifies their SHA-256 digests and writes the installer, portable ZIP and checksums to `windows/dist/`.

See the [speech model and Vosk credits](voice/NOTICE.txt) and [Qwen tokenizer credits](encoding/NOTICE.txt) for third-party components.
