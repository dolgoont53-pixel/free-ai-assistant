# Installation help

[Back to the installation guide](README.md)

## Check a download

The Windows installer is unsigned. Windows may show an unknown publisher warning. If you're unsure about the file, stop and check it before you run it.

1. Open [SHA256SUMS.txt](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/download/v1.2.0/SHA256SUMS.txt) from the [1.2.0 release](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/tag/v1.2.0).
2. In File Explorer, open the folder containing your download. Click the address bar, type `powershell`, and press **Enter**.
3. Run the command for the file you downloaded.

**Windows installer**

```powershell
certutil -hashfile "Local-Assistant-Local-Setup.exe" SHA256
```

**Browser Lite**

```powershell
certutil -hashfile "Browser-Lite.zip" SHA256
```

Compare the long string of letters and numbers with the entry for that filename. A match means your file matches the release copy. If they differ, don't run it. Download the file again from the release page.

## I downloaded the source code by mistake

If you see `assistant.py` and no installer, open the [release page](https://github.com/dolgoont53-pixel/free-ai-assistant/releases/tag/v1.2.0) and expand **Assets**. Choose `Local-Assistant-Local-Setup.exe` or `Browser-Lite.zip`. The **Source code** archives are for running or building the project yourself.

## Ollama is not running

Open **Ollama** from Start. In the desktop app, click **Set up chat → Check again**. In Browser Lite, refresh the tab before starting a chat. Refreshing clears that tab's conversation.

## The model is missing

Open a new PowerShell window and run `ollama list`. If `qwen3.5:4b` is missing, run `ollama pull qwen3.5:4b`. Wait for the download to finish, then check again in the app. If Windows can't find the `ollama` command, close PowerShell and reopen it after installing [Ollama](https://ollama.com/download/windows).

Browser Lite recognizes local Qwen 3.5 **2B** and **4B** models. If you only installed **9B**, open the desktop app or download **4B** for Lite.

## Browser Lite closes or the page won't load

Extract the entire ZIP. Keep `Start Browser Lite.cmd`, `app`, and `runtime` together. Run the launcher from the extracted folder and keep it open. Use the exact address it prints because the port can change.

## The desktop app asks for WebView2

Install the **Evergreen Bootstrapper** from [Microsoft's WebView2 Runtime page](https://developer.microsoft.com/en-us/microsoft-edge/webview2/) and reopen Local Assistant.
