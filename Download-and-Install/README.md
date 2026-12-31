# Download and install Mosspeak

Mosspeak is the new name for Free AI Assistant. The current Windows release appears as **Local Assistant** in Start. [Watch the walkthrough](https://dolgoont53-pixel.github.io/free-ai-assistant/#demo) to see it in action.

**Windows x64 · Version 1.2.0**

Start with the **Windows installer** if you're unsure. It adds both the desktop app and Browser Lite to your Start menu. You only need one download from the table.

| Choose one | What you get |
| --- | --- |
| [Windows installer · 61 MB](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/Local-Assistant-Local-Setup.exe) | Desktop and Browser Lite. Set up chat with a few clicks. |
| [Portable Browser Lite · 61 MB](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/Browser-Lite.zip) | Chat in your browser without installing the desktop app. |

Both downloads include Python and English dictation. **Ollama and the chat model download separately.** Browser Lite runs on your computer, so it needs Ollama too.

## 1. Install Ollama

Use an x64 PC running [Windows 10 22H2 or newer](https://docs.ollama.com/windows). Allow about 10 GB of free disk space for a fresh setup with [Qwen 3.5 4B](https://ollama.com/library/qwen3.5:4b). You'll need internet access for the downloads.

If Ollama is already running, skip to [Set up your download](#2-set-up-your-download).

1. Open [Ollama for Windows](https://ollama.com/download/windows) and choose **Download manually**.
2. Open `OllamaSetup.exe` from your Downloads folder and follow the installer.
3. Open **Ollama** from Start and leave it running in the background.

## 2. Set up your download

Follow **A** or **B**, then go to step 3. The Windows installer is unsigned. You can [check either download](Troubleshooting.md#check-a-download) before opening it.

### A. Windows installer

1. In your Downloads folder, double-click `Local-Assistant-Local-Setup.exe`.
2. Follow the installer. Leave **Open Local Assistant** checked, then select **Finish**.
3. In Local Assistant, click **Set up chat** or the model name at the top.
4. Next to **Qwen 3.5 · 4B**, click **Download** and wait. If it already says **Use model**, click that instead.
5. When you see **Selected**, click **Done**. You can now open either **Local Assistant** or **Local Assistant - Browser Lite** from Start.

### B. Portable Browser Lite

If you don't already have Qwen 3.5 4B, open **PowerShell** from Start. Run this command and wait for it to finish.

```powershell
ollama pull qwen3.5:4b
```

1. In Downloads, right-click `Browser-Lite.zip` and choose **Extract All**, then **Extract**.
2. Open the extracted **Browser Lite** folder. Double-click **Start Browser Lite.cmd**. Keep the launcher window open while you chat.
3. Your browser opens automatically. If it doesn't, copy the full address beginning with `http://127.0.0.1:` from the launcher into your browser.

To stop the portable app, press **Ctrl+C** in the launcher. Next time, open Ollama and double-click **Start Browser Lite.cmd** again.

## 3. Try your first chat

Type **Explain how a rainbow forms in one sentence** and press **Enter**. The first reply may take a little longer while the model loads. Once you get an answer, local chat is ready.

[Having trouble?](Troubleshooting.md) · [See all features](../README.md) · [View the release](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/tag/v1.2.0)
