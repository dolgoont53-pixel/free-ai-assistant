using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
[assembly: AssemblyTitle("Local Assistant")]
[assembly: AssemblyProduct("Local Assistant")]
[assembly: AssemblyVersion("1.2.0.0")]
[assembly: AssemblyFileVersion("1.2.0.0")]

public sealed class AssistantWindow : Form {
    const string Edition = "Local";
    const string RuntimeUrl = "https://developer.microsoft.com/en-us/microsoft-edge/webview2/";
    const string InstanceName = @"Local\LocalAssistant.609eb2e0." + Edition;
    readonly string dir = AppDomain.CurrentDomain.BaseDirectory;
    readonly string profile;
    readonly Process server = new Process();
    readonly Label status = new Label();
    public readonly WebView2 View = new WebView2();
    bool started, closing;
    string root;
    public AssistantWindow(string dataPath) {
        profile = dataPath;
        Text = "Local Assistant";
        Icon = Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location);
        StartPosition = FormStartPosition.CenterScreen;
        Size screen = Screen.FromPoint(Cursor.Position).WorkingArea.Size;
        Size = new Size(Math.Min(1152,screen.Width-36),Math.Min(830,screen.Height-32));
        MinimumSize = new Size(550,465);
        BackColor = Color.FromArgb(248,248,244);
        status.Dock = DockStyle.Fill;
        status.TextAlign = ContentAlignment.MiddleCenter;
        status.Font = new Font("Segoe UI",14);
        status.ForeColor = Color.FromArgb(21,79,70);
        status.Text = "Opening Local Assistant…";
        View.DefaultBackgroundColor = BackColor;
        View.Dock = DockStyle.Fill;
        Controls.Add(View);
        Controls.Add(status);
        status.BringToFront();
    }
    static void OpenLite(){
        string appFolder=AppDomain.CurrentDomain.BaseDirectory;
        var info=new ProcessStartInfo(Path.Combine(appFolder,@"runtime\python.exe"),"-I -B -S -u desktop.py --idle 180");
        info.WorkingDirectory=Path.Combine(appFolder,"app");
        info.UseShellExecute=false;
        info.CreateNoWindow=true;
        try{using(var child=Process.Start(info)){}}
        catch(Exception e){MessageBox.Show("Unable to open Browser Lite.\n"+e.Message,"Local Assistant");}
    }
    static void Browse(string url) {
        Uri target;
        if (Uri.TryCreate(url,UriKind.Absolute,out target) && (target.Scheme=="https"||target.Scheme=="http") && !target.IsLoopback) {
            try { Process.Start(new ProcessStartInfo(target.AbsoluteUri){UseShellExecute=true}); }
            catch { MessageBox.Show("Could not open your default browser.","Local Assistant"); }
        }
    }
    public async Task OpenAsync() {
        var info = new ProcessStartInfo(Path.Combine(dir,@"runtime\python.exe"),"-I -B -S -u -m local_assistant.host");
        info.WorkingDirectory = Path.Combine(dir,"app");
        info.UseShellExecute=false;
        info.CreateNoWindow=true;
        info.RedirectStandardInput=true;
        info.RedirectStandardOutput=true;
        info.RedirectStandardError=true;
        server.StartInfo=info;
        server.EnableRaisingEvents=true;
        server.SynchronizingObject=this;
        server.Exited += delegate {
            if(!closing && !IsDisposed) {
                status.Text="The local service stopped. Close and reopen Local Assistant.";
                status.Visible=true;
                status.BringToFront();
            }
        };
        started=server.Start();
        server.BeginErrorReadLine();
        var ready=server.StandardOutput.ReadLineAsync();
        if(await Task.WhenAny(ready,Task.Delay(20000))!=ready)
            throw new Exception("The local service took too long to start. Please reopen the app.");
        if(closing)return;
        var result=(await ready??"").Split(' ');
        int port;
        if(result.Length!=3 || !int.TryParse(result[0],out port) || result[2].Length!=64)
            throw new Exception("The local service could not start. Please reinstall the complete application.");
        root="http://127.0.0.1:"+port+"/";
        var env=await CoreWebView2Environment.CreateAsync(null,profile,null);
        if(closing)return;
        await View.EnsureCoreWebView2Async(env);
        if(closing)return;
        var core=View.CoreWebView2;
        core.Settings.IsStatusBarEnabled=false;
        core.Settings.AreDevToolsEnabled=false;
        core.Settings.AreBrowserAcceleratorKeysEnabled=false;
        core.Settings.IsPasswordAutosaveEnabled=false;
        core.Settings.IsGeneralAutofillEnabled=false;
        core.Settings.AreHostObjectsAllowed=false;
        core.Settings.IsWebMessageEnabled=false;
        core.Settings.IsSwipeNavigationEnabled=false;
        core.Settings.IsZoomControlEnabled=true;
        var cm=core.CookieManager;
        var cookie=cm.CreateCookie(result[1],result[2],"127.0.0.1","/");
        cookie.IsHttpOnly=true;
        cookie.SameSite=CoreWebView2CookieSameSiteKind.Strict;
        cm.AddOrUpdateCookie(cookie);
        core.NavigationStarting += (s,e)=>{if(e.Uri!=root)e.Cancel=true;};
        core.NewWindowRequested += (s,e)=>{
            e.Handled=true;
            if(e.IsUserInitiated && e.Uri==root+"browser-lite") OpenLite();
            else if(e.IsUserInitiated)Browse(e.Uri);
        };
        core.PermissionRequested += (s,e)=>{
            e.SavesInProfile=false;
            e.State=CoreWebView2PermissionState.Deny;
            if(e.PermissionKind!=CoreWebView2PermissionKind.Microphone || !e.Uri.StartsWith(root,StringComparison.Ordinal))return;
            var wait=e.GetDeferral();
            BeginInvoke((Action)delegate {
                try {
                    if(!closing && MessageBox.Show(this,"Allow microphone access for this recording?\n\nSpeech is transcribed on this PC. Only text you choose to send goes to the chat model.",
                      "Voice recording",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes)
                        e.State=CoreWebView2PermissionState.Allow;
                } finally{wait.Complete();}
            });
        };
        core.NavigationCompleted += (s,e)=>{
            if (closing)return;
            if(e.IsSuccess && e.HttpStatusCode==200) {status.Hide();View.Focus();}
            else {status.Text="Could not open the assistant. Close the window and try again.";status.Show();}
        };
        core.Navigate(root);
    }
    protected override void OnFormClosing(FormClosingEventArgs e){
        base.OnFormClosing(e);
        if(e.Cancel)return;
        closing=true;
        View.Dispose();
        if(started){
            try {
                server.StandardInput.Close();
                if(!server.WaitForExit(1500))server.Kill();
            }catch(InvalidOperationException){}catch(IOException){}
            server.Dispose();
        }
    }
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr hwnd);
    [DllImport("user32.dll")] static extern bool ShowWindowAsync(IntPtr hwnd,int cmd);
    [STAThread]
    static void Main(string[] args){
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        if(args.Length==1 && args[0]=="--browser-lite"){OpenLite();return;}
        bool first;
        using(var mutex=new Mutex(true,InstanceName,out first)){
            if(!first){
                using(var self=Process.GetCurrentProcess()){
                    foreach(var other in Process.GetProcessesByName(self.ProcessName)) using(other) {
                        if(other.Id==self.Id || other.MainWindowHandle==IntPtr.Zero)continue;
                        try {
                            if(!String.Equals(other.MainModule.FileName,self.MainModule.FileName,StringComparison.OrdinalIgnoreCase))continue;
                            ShowWindowAsync(other.MainWindowHandle,9);SetForegroundWindow(other.MainWindowHandle);return;
                        }catch(Exception){}
                    }
                }
                return;
            }
            try {
                var data = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Local Assistant",Edition,"WebView");
                using(var win=new AssistantWindow(data)) {
                    win.Shown+= async delegate {
                        try {await win.OpenAsync();}
                        catch(WebView2RuntimeNotFoundException){
                            if(MessageBox.Show(win,"Local Assistant needs the Microsoft Edge WebView2 Runtime. Open Microsoft's download page?",
                               "Local Assistant",MessageBoxButtons.YesNo,MessageBoxIcon.Information)==DialogResult.Yes)Browse(RuntimeUrl);
                            win.Close();
                        }
                        catch(Exception e){if(!win.closing){MessageBox.Show(win,e.Message,"Local Assistant",MessageBoxButtons.OK,MessageBoxIcon.Error);win.Close();}}
                    };
                    Application.Run(win);
                }
            }catch(Exception e){MessageBox.Show(e.Message,"Local Assistant",MessageBoxButtons.OK,MessageBoxIcon.Error);}
        }
    }
}
