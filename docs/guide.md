# Using Mosspeak

Mosspeak is the new name for Free AI Assistant. The examples below use the labels in version 1.2.0.

[Download and install](../Download-and-Install/README.md) · [Troubleshooting](../Download-and-Install/Troubleshooting.md) · [Project home](../README.md)

## Choose a mode

The Windows installer adds **Local Assistant** and **Local Assistant - Browser Lite** to Start. You can also open **Preferences → Open Browser Lite** from the desktop app. Each window starts a separate conversation. Both modes can use the same local Qwen 3.5 4B download.

| | Desktop | Browser Lite |
| --- | --- | --- |
| Models in the menu | Qwen 3.5 4B and 9B | Installed Qwen 3.5 4B and 2B |
| Active context | 8,192 tokens for chat, 16,384 for code | 4,096 tokens |
| Replies | Longer answers with optional Deep mode and review | One pass, up to 512 tokens for chat or 768 for code |
| Project search | Up to 1 million searchable tokens | Same search with shorter excerpts |

For longer follow-ups, use the desktop app. Browser Lite keeps the last two exchanges in the prompt.

## Ask about a project

1. Select **Code → Add folder**. Choose a small project you know well, with secrets and credentials removed.
2. Find a function by name with `/find total_due`. Replace `total_due` with a name from your own code.
3. Ask a specific question, such as *Why does total_due return a negative price for an empty cart? Show a small fix and a regression test.*
4. Check the answer against the original lines and run the tests yourself before applying changes.

The assistant searches up to 1,000 files, 16 MB of text and one million Qwen tokens, whichever limit comes first. It ranks passages using names, declarations, callers and tests. The model sees selected passages and can miss a dependency. A path, symbol or line number can help it choose better excerpts.

## Commands

| Example | Result |
| --- | --- |
| `/find total_due` | Find matching lines across attached files |
| `/symbols cart` | Look for declarations whose names match the query |
| `/lint` | Check Python and JSON syntax and flag common Python mistakes without running the files |
| `/code Explain cart.py line 42` | Ask a coding question with relevant excerpts |
| `/calc 149.95 * 3 * 0.8` | Calculate locally without calling a model |
| `/solve 3(x - 5) = 2/3` | Solve a linear equation |
| `/stats Amount` | Summarize a numeric column in an attached CSV or TSV |
| `/search Saturn rings` | Search Wikipedia or a configured SearXNG instance |
| `/web https://example.com Summarize this page` | Read a public HTML or text page |
| `/detach` | Remove the current attachments |
| `/clear` | Clear this conversation and its attachments |

On desktop and in the terminal, prefix a question with `/deep` to use the larger model. Use `/check` for a second pass with the selected model or `/review` for a review with the Deep model. Extra passes take more time.

In the terminal, use `/file path` to attach a text file or image, `/note text` for session instructions, `/help` to list commands and `/quit` to exit.

## Voice and privacy

Click the microphone, allow access and press **Stop** when you're done. Edit the English transcript before sending it. Recordings stop after two minutes. Choose **Save audio** to keep a WAV file.

- The local interface listens on `127.0.0.1`. Closing or reloading a chat clears its history. The interface saves preferences locally.
- Speech recognition runs on your computer. Audio stays in memory unless you save it. Sending a question passes the transcript to the selected model.
- Check files before attaching them. The folder filter skips some hidden files and dependency folders, but it cannot detect every secret.
- Model downloads, `/search` and `/web` use the internet. Web commands replace the current text sources. Keep private information out of queries and URLs.

## Full context on high-memory machines

Regular project search works without this option. **Tools → Full 1M context** uses `/million` for one text-only request. It needs a separately installed compatible local model and enough memory for the whole window. The default model is `nemotron-3-nano:30b`. Set `OLLAMA_MILLION_MODEL` to choose another compatible model.

The app checks the model metadata and the context allocated by Ollama before sending files. If either check fails, it stops. The question, history, files, formatting and reply share the window. Token counts can vary by model. Tests simulate a full-window response. Performance on hardware with a million-token context remains unverified.
