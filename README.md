# free-ai-assistant

Welcome! This is the official home of a small, free command-line assistant that runs with Ollama. It's an early project; it doesn't promise ChatGPT Plus feature or intelligence parity.

## Download
Choose Code > Download ZIP on this page, then extract the archive. You'll get the source code, not an installer.

## Get started on Windows
Install Python 3.9+ from https://www.python.org/ and Ollama from https://ollama.com/. Start Ollama, then open PowerShell in the extracted folder.

Run `ollama pull qwen2.5:7b` to download the default model, then run `py assistant.py`. You'll need internet access and disk space for the download; larger models need more memory and may be slower.

## Chat and read a page
Type a message at the prompt. Use `/clear` for a fresh conversation or `/quit` to leave. To summarize a public HTML or text page, type `/web https://example.com`; you can ask follow-up questions afterwards.

## Search
Type /search followed by your query. By default this searches Wikipedia, not the whole web. For broader search, set SEARXNG_URL to the base URL of a trusted SearXNG instance with JSON enabled before starting the script. Queries are sent to that provider; results and links are shown. Some instances may block requests.
PowerShell example: $env:SEARXNG_URL = 'https://your-instance.example' (replace this with a real trusted instance).

## Try another model
The default is `qwen2.5:7b`. If your hardware allows it, you can pull another Ollama model and set `OLLAMA_MODEL` before launching. For example, run `ollama pull qwen2.5:14b`, then `$env:OLLAMA_MODEL="qwen2.5:14b"` and `py assistant.py` in PowerShell.

## A few things to know
The assistant does not run JavaScript, and some sites may block fetching. It asks the model to treat page and search results as untrusted, but this is not guaranteed; check important answers. History stays in memory until cleared or the script closes. A /web request contacts the supplied site, and page text goes to your local Ollama server.

## What we've tested
We checked syntax and basic CLI behavior on Python 3.13, with mocked Ollama, HTML extraction and SearXNG responses. A live Wikipedia search and HTTPS page fetch worked. A live model reply has not yet been tested.
