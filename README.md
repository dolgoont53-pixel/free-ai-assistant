# free-ai-assistant

Welcome! This is the official home of a small, free command-line assistant that runs with Ollama. It's an early project; it doesn't promise ChatGPT Plus feature or intelligence parity.

## Download
Choose Code > Download ZIP on this page, then extract the archive. You'll get the source code, not an installer.

## Get started on Windows
Install Python 3.9+ from https://www.python.org/ and Ollama from https://ollama.com/. Start Ollama, then open PowerShell in the extracted folder.

Run `ollama pull qwen2.5:7b` to download the default model, then run `py assistant.py`. You'll need internet access and disk space for the download; larger models need more memory and may be slower.

## Chat and read a page
Type a message at the prompt. Use `/clear` for a fresh conversation or `/quit` to leave. To summarize a public HTML or text page, type `/web https://example.com`; you can ask follow-up questions afterwards.

## Try another model
The default is `qwen2.5:7b`. If your hardware allows it, you can pull another Ollama model and set `OLLAMA_MODEL` before launching. For example, run `ollama pull qwen2.5:14b`, then `$env:OLLAMA_MODEL="qwen2.5:14b"` and `py assistant.py` in PowerShell.

## A few things to know
The assistant doesn't search the web or run JavaScript, and some sites may block fetching. It asks the model to treat page text as untrusted, but this isn't a guarantee; check important answers. History stays in memory until you clear it or close the script. A web request contacts the site you give it, and the page text goes to your local Ollama server.

## What we've tested
We checked the syntax and basic CLI behavior on Python 3.13, along with a simulated Ollama response and mocked HTML extraction. We couldn't test a live model response because Ollama wasn't available. A live HTTPS fetch failed certificate verification in the test environment; verification wasn't bypassed.
