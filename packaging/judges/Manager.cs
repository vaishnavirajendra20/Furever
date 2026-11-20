using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Windows.Forms;

internal sealed class Manager : Form
{
    readonly string root = AppDomain.CurrentDomain.BaseDirectory;
    readonly string mode;
    readonly bool preview;
    readonly Label title = new Label();
    readonly Label stage = new Label();
    readonly Label elapsed = new Label();
    readonly ProgressBar bar = new ProgressBar();
    readonly TextBox log = new TextBox();
    readonly Button retry = new Button();
    readonly Button open = new Button();
    readonly Button stop = new Button();
    readonly Timer timer = new Timer();
    Process worker;
    DateTime started;
    bool busy;

    [STAThread]
    static int Main(string[] args)
    {
        if (Array.IndexOf(args, "--self-test") >= 0)
        {
            if (Quote("a b") != "\"a b\"" || Quote("plain") != "plain") return 1;
            return File.Exists(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "tools", "worker.ps1")) ? 0 : 2;
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Manager(args));
        return 0;
    }

    Manager(string[] args)
    {
        string name = Path.GetFileNameWithoutExtension(Application.ExecutablePath);
        mode = name.StartsWith("Stop", StringComparison.OrdinalIgnoreCase) ? "stop" : name.StartsWith("Run", StringComparison.OrdinalIgnoreCase) ? "run" : "setup";
        preview = Array.IndexOf(args, "--preview") >= 0;
        Text = "Furever - " + (mode == "setup" ? "Setup" : mode == "run" ? "Run" : "Stop");
        ClientSize = new Size(760, 535); MinimumSize = new Size(660, 520);
        StartPosition = FormStartPosition.CenterScreen;
        BackColor = Color.FromArgb(241, 242, 250); Font = new Font("Segoe UI", 10);
        title.SetBounds(25, 20, 710, 44); title.Font = new Font("Segoe UI", 22, FontStyle.Bold);
        title.Text = mode == "setup" ? "Preparing Furever" : mode == "run" ? "Starting Furever" : "Stopping Furever";
        title.ForeColor = Color.FromArgb(85, 60, 88);
        stage.SetBounds(27, 76, 705, 48); stage.Text = "Please keep this window open. Downloads may take a while.";
        bar.SetBounds(28, 130, 704, 16); bar.Style = ProgressBarStyle.Marquee;
        elapsed.SetBounds(28, 154, 704, 24); elapsed.ForeColor = Color.DimGray;
        log.SetBounds(28, 190, 704, 260); log.Multiline = true; log.ReadOnly = true;
        log.ScrollBars = ScrollBars.Both; log.WordWrap = false; log.BackColor = Color.FromArgb(255, 253, 247);
        log.Font = new Font("Consolas", 9); log.Anchor = AnchorStyles.Top | AnchorStyles.Bottom | AnchorStyles.Left | AnchorStyles.Right;
        retry.SetBounds(28, 473, 190, 37); retry.Text = "Retry"; retry.Enabled = false;
        open.SetBounds(235, 473, 190, 37); open.Text = "Open website"; open.Enabled = false;
        stop.SetBounds(445, 473, 285, 37); stop.Text = "Stop Furever";
        foreach (Button b in new Button[] { retry, open, stop }) { b.Anchor = AnchorStyles.Bottom | AnchorStyles.Left; b.FlatStyle = FlatStyle.Flat; b.BackColor = Color.FromArgb(222, 208, 249); }
        Controls.AddRange(new Control[] { title, stage, bar, elapsed, log, retry, open, stop });
        retry.Click += delegate { StartWorker(mode); };
        open.Click += delegate { Process.Start(new ProcessStartInfo("http://127.0.0.1:5173") { UseShellExecute = true }); };
        stop.Click += delegate { Process.Start(Path.Combine(root, "Stop Furever.exe")); };
        timer.Interval = 1000;
        timer.Tick += delegate { if (busy) elapsed.Text = "Working - elapsed " + (DateTime.Now - started).ToString(@"hh\:mm\:ss") + ". See live details below."; };
        timer.Start();
        Shown += delegate {
            if (preview) { stage.Text = "Preview only - no downloads, installation or services have been started."; log.Text = "Furever setup checks the package, prepares Python and AI models, then verifies the app.\r\nThe trained vision checkpoint is included.\r\nNo terminal commands are required."; bar.Style = ProgressBarStyle.Blocks; bar.Value = 35; }
            else StartWorker(mode);
        };
        FormClosing += delegate(object sender, FormClosingEventArgs e) {
            if (busy && MessageBox.Show("Work is still running. Close the window and cancel this operation? Downloaded files can be reused by Setup later.", "Furever", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) { e.Cancel = true; return; }
            if (busy && worker != null && !worker.HasExited)
            {
                Process.Start(new ProcessStartInfo("taskkill.exe", "/PID " + worker.Id + " /T /F") { UseShellExecute = false, CreateNoWindow = true });
            }
        };
    }

    void OnUI(Action action) { if (!IsDisposed && IsHandleCreated) { try { BeginInvoke(action); } catch (InvalidOperationException) { } } }
    void Append(string line)
    {
        if (line == null) return;
        OnUI(delegate {
            if (line.StartsWith("@@STEP|")) { stage.Text = line.Substring(7); }
            else if (line.StartsWith("@@READY|")) { stage.Text = line.Substring(8); }
            else { if (log.TextLength > 180000) log.Text = log.Text.Substring(log.TextLength - 120000); log.AppendText(line + Environment.NewLine); }
        });
    }
    void StartWorker(string action)
    {
        if (busy) return;
        string script = Path.Combine(root, "tools", "worker.ps1");
        if (!File.Exists(script)) { stage.Text = "Please extract the whole ZIP first. The tools folder is missing."; return; }
        busy = true; started = DateTime.Now; retry.Enabled = false; open.Enabled = false; bar.Style = ProgressBarStyle.Marquee;
        var info = new ProcessStartInfo(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), @"WindowsPowerShell\v1.0\powershell.exe"));
        info.Arguments = "-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File " + Quote(script) + " -Action " + action;
        info.WorkingDirectory = root; info.UseShellExecute = false; info.CreateNoWindow = true;
        info.RedirectStandardOutput = true; info.RedirectStandardError = true;
        info.StandardOutputEncoding = Encoding.UTF8; info.StandardErrorEncoding = Encoding.UTF8;
        worker = new Process(); worker.StartInfo = info; worker.EnableRaisingEvents = true;
        worker.OutputDataReceived += delegate(object sender, DataReceivedEventArgs e) { Append(e.Data); };
        worker.ErrorDataReceived += delegate(object sender, DataReceivedEventArgs e) { Append(e.Data); };
        worker.Exited += delegate {
            worker.WaitForExit(); int code = worker.ExitCode;
            OnUI(delegate {
                busy = false; bar.Style = ProgressBarStyle.Blocks; bar.Value = code == 0 ? 100 : 0;
                elapsed.Text = code == 0 ? "Finished in " + (DateTime.Now - started).ToString(@"hh\:mm\:ss") : "Stopped with an error. Details are above and in the logs folder.";
                retry.Enabled = code != 0;
                open.Enabled = code == 0 && action == "run";
                if (code == 0) title.Text = action == "setup" ? "Furever is prepared" : action == "run" ? "Furever is running" : "Furever is stopped";
                else title.Text = "Furever needs attention";
            });
        };
        try { worker.Start(); worker.BeginOutputReadLine(); worker.BeginErrorReadLine(); }
        catch (Exception ex) { busy = false; stage.Text = ex.Message; retry.Enabled = true; bar.Style = ProgressBarStyle.Blocks; }
    }
    internal static string Quote(string value)
    {
        if (value.Length > 0 && value.IndexOfAny(new char[] { ' ', '\t', '\n', '\v', '"' }) < 0) return value;
        var s = new StringBuilder("\""); int slashes = 0;
        foreach (char c in value) {
            if (c == '\\') { slashes++; continue; }
            if (c == '"') { s.Append('\\', slashes * 2 + 1); s.Append(c); slashes = 0; continue; }
            s.Append('\\', slashes); slashes = 0; s.Append(c);
        }
        s.Append('\\', slashes * 2); s.Append('"'); return s.ToString();
    }
}
