"""Build the local Windows installer and portable Browser Lite from this checkout."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE = HERE / "cache"
DIST = HERE / "dist"
PACKAGES = {
    "python": ("https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip",
               "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38"),
    "wv": ("https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.4402.50/microsoft.web.webview2.1.0.4402.50.nupkg",
           "ce932a5fc2e49a050839434eec3d31f8ff0b7cb8e2ffcc79cb541b256f4b1f2b"),
    "nsis": ("https://api.nuget.org/v3-flatcontainer/nsis-tool/3.13.0/nsis-tool.3.13.0.nupkg",
             "11b9880836e6d25389a63d2d3f547fd8638c094e5bed4b7ae436e252f8511e3c"),
}
# Ship only known runtime files, even when building from a working checkout.
COMMON = ["desktop.py"] + ["local_assistant/" + path for path in (
    "__init__.py", "assistant.py", "calculator.py", "desktop.py", "knowledge.py",
    "lite.py", "local_tools.py", "project.py", "quality.py",
    "encoding/Apache-2.0.txt", "encoding/NOTICE.txt", "encoding/qwen.json",
    "encoding/tokenizers.pyd", "ui/lite/index.html", "ui/lite/app.js", "ui/lite/app.css",
    "voice/LICENSE.txt", "voice/NOTICE.txt", "voice/model-readme.txt",
    "voice/en-us-0.15.tar.gz", "voice/speech-worker.js", "voice/capture.js", "voice/voice.js",
)]
DESKTOP = ["local_assistant/" + path for path in (
    "host.py", "ui/desktop/index.html", "ui/desktop/app.css", "ui/desktop/app.js",
)]


def unpack(name, work):
    url, expected = PACKAGES[name]
    package = CACHE / (name + ".zip")
    if not package.is_file():
        print("Downloading", name, flush=True)
        with urlopen(url, timeout=90) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("Unexpected download for " + name)
        package.write_bytes(data)
    if hashlib.sha256(package.read_bytes()).hexdigest() != expected:
        raise ValueError("Unexpected file in cache " + name)
    target = work / name
    with ZipFile(package) as z:
        for path in z.namelist():
            if not (target/path).resolve().is_relative_to(target):
                raise ValueError("Unexpected archive member")
            z.extract(path, target)


def portable(stage, dest):
    prefix = "Browser Lite/"
    with ZipFile(dest, "w", ZIP_DEFLATED, compresslevel=5) as z:
        for file in sorted((stage/"runtime").iterdir()):
            z.write(file, prefix+"runtime/"+file.name)
        for rel in COMMON:
            z.write(ROOT/rel, prefix+"app/"+rel)
        z.writestr(prefix+"Start Browser Lite.cmd",
                   '@echo off\r\nsetlocal\r\ncd /d "%~dp0app"\r\ntitle Browser Lite\r\n'
                   '"%~dp0runtime\\python.exe" -I -B -S -u desktop.py %*\r\nif errorlevel 1 pause\r\n')
        z.write(ROOT/"README.md", prefix+"Read me.txt")
    with ZipFile(dest) as z:
        if z.testzip() is not None:
            raise ValueError("Portable archive integrity check failed")


def build(work):
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda name: unpack(name, work), PACKAGES))
    stage = work / "stage" / "Local"
    app = stage / "app"
    runtime = stage / "runtime"
    runtime.mkdir(parents=True)
    for file in (work/"python").iterdir():
        if file.name not in ("pythonw.exe", "python.cat"):
            shutil.copy2(file, runtime)
    (runtime/"python313._pth").write_text("python313.zip\n.\n../app\n", encoding="ascii")
    for file in COMMON+DESKTOP:
        (app/file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/file, app/file)
    for file in ["Assistant.cs","Brand.cs","app.manifest","Setup.nsi"]:
        shutil.copy2(HERE/file,work/file)
    for kind in ["Core","WinForms"]:
        shutil.copy2(work/("wv/lib/net462/Microsoft.Web.WebView2."+kind+".dll"), stage)
    shutil.copy2(work/"wv/runtimes/win-x64/native/WebView2Loader.dll",stage)
    for file in ["LICENSE.txt","NOTICE.txt"]:
        shutil.copy2(work/"wv"/file,stage/("WebView2-"+file))
    shutil.copy2(work/"nsis/tools/COPYING",stage/"NSIS-License.txt")
    shutil.copy2(ROOT/"README.md",stage/"Read me.txt")
    csc = Path(os.environ["WINDIR"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"

    def run(*args):
        subprocess.run([str(a) for a in args], cwd=work, check=True)

    run(csc,"/nologo","/out:Brand.exe","Brand.cs")
    run(work/"Brand.exe")
    run(csc,"/nologo","/target:winexe","/platform:x64","/optimize+",
        "/out:"+str(stage/"LocalAssistant.exe"),"/win32icon:assistant.ico","/win32manifest:app.manifest",
        "/reference:"+str(stage/"Microsoft.Web.WebView2.Core.dll"),
        "/reference:"+str(stage/"Microsoft.Web.WebView2.WinForms.dll"),"Assistant.cs")
    entries = []
    for f in sorted(stage.rglob("*"), key=lambda p:-len(p.parts)):
        rel = str(f.relative_to(stage))
        if '"' in rel or '$' in rel:
            raise ValueError("Unexpected filename")
        entries.append(('Delete' if f.is_file() else 'RMDir')+' "$INSTDIR\\'+rel+'"')
    (work/"uninstall-Local.nsh").write_text("\n".join(entries), encoding="utf-8")
    run(work/"nsis/tools/makensis.exe","/V2","/INPUTCHARSET","UTF8","Setup.nsi")
    installer = work/"Local-Assistant-Local-Setup.exe"
    archive = work/"Browser-Lite.zip"
    portable(stage, archive)
    hashes = []
    for artifact in (installer, archive):
        shutil.copy2(artifact, DIST)
        hashes.append(hashlib.sha256(artifact.read_bytes()).hexdigest()+"  "+artifact.name)
    (DIST/"SHA256SUMS.txt").write_text("\n".join(hashes)+"\n",encoding="ascii")


if __name__ == "__main__":
    if os.name != "nt":
        raise SystemExit("Use a Windows x64 machine to build the installer.")
    CACHE.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="build-", dir=HERE) as tmp:
        build(Path(tmp).resolve())
    print("Windows packages are ready in", DIST)
