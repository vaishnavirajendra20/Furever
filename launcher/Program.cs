using System.Diagnostics;
using System.Net.Http;
using System.Text;
using System.Windows.Forms;

namespace FureverLauncher;

internal static class Program
{
    [STAThread]
    private static void Main()
    {
        try
        {
            ApplicationConfiguration.Initialize();
            Application.Run(new LauncherContext());
        }
        catch (Exception ex)
        {
            var directory = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Furever");
            Directory.CreateDirectory(directory);
            File.WriteAllText(Path.Combine(directory, "launcher-crash.log"), ex.ToString());
            MessageBox.Show($"Furever could not start. Details were written to {directory}.", "Furever", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}

internal sealed class LauncherContext : ApplicationContext
{
    private readonly NotifyIcon tray;
    private readonly string root;
    private readonly string logPath;
    private readonly List<Process> children = [];
    private readonly CancellationTokenSource stop = new();
    private bool shuttingDown;

    public LauncherContext()
    {
        root = FindRepositoryRoot();
        logPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Furever", "launcher.log");
        Directory.CreateDirectory(Path.GetDirectoryName(logPath)!);
        var menu = new ContextMenuStrip();
        menu.Items.Add("Open Furever", null, (_, _) => OpenBrowser());
        menu.Items.Add("Open launcher log", null, (_, _) => Process.Start(new ProcessStartInfo("notepad.exe", logPath) { UseShellExecute = true }));
        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("Stop Furever", null, (_, _) => ExitThread());
        tray = new NotifyIcon { Icon = SystemIcons.Application, Text = "Furever", Visible = true, ContextMenuStrip = menu };
        tray.DoubleClick += (_, _) => OpenBrowser();
        _ = StartAsync();
    }

    private async Task StartAsync()
    {
        try
        {
            Log($"Starting Furever from {root}");
            await RunCheckedAsync(Path.Combine(root, "backend", ".venv", "Scripts", "python.exe"), "-m alembic upgrade head", Path.Combine(root, "backend"));
            StartOllamaIfAvailable();
            if (await IsHealthyAsync("http://127.0.0.1:8000/health"))
            {
                Log("Healthy backend already running on port 8000; reusing it");
            }
            else if (IsPortOpen(8000))
            {
                throw new InvalidOperationException("Port 8000 is occupied, but it is not serving the Furever backend. Stop the process using port 8000, then launch Furever again.");
            }
            else
            {
                StartChild(Path.Combine(root, "backend", ".venv", "Scripts", "python.exe"), "-m uvicorn app.main:app --port 8000", Path.Combine(root, "backend"), "backend.log");
            }
            if (IsPortOpen(5173)) Log("Frontend already running on port 5173; reusing it");
            else StartChild(Path.Combine(root, "frontend", "node_modules", ".bin", "vite.cmd"), "--host 127.0.0.1", Path.Combine(root, "frontend"), "frontend.log");
            await WaitForAsync("http://127.0.0.1:8000/health", TimeSpan.FromSeconds(45));
            await WaitForAsync("http://127.0.0.1:5173", TimeSpan.FromSeconds(45));
            OpenBrowser();
            tray.ShowBalloonTip(4000, "Furever is ready", "Right-click the tray icon to stop it.", ToolTipIcon.Info);
            Log("Furever is ready");
        }
        catch (Exception ex)
        {
            Log(ex.ToString());
            tray.ShowBalloonTip(8000, "Furever could not start", ex.Message, ToolTipIcon.Error);
        }
    }

    private void StartOllamaIfAvailable()
    {
        if (!CommandExists("ollama")) { Log("Ollama not found; assistant features may be unavailable."); return; }
        try
        {
            using var client = new HttpClient { Timeout = TimeSpan.FromSeconds(2) };
            client.GetAsync("http://127.0.0.1:11434/api/tags").GetAwaiter().GetResult();
            Log("Ollama is already running");
        }
        catch { StartChild("ollama", "serve", root, "ollama.log"); }
    }

    private void StartChild(string fileName, string arguments, string workingDirectory, string logName)
    {
        var log = Path.Combine(Path.GetDirectoryName(logPath)!, logName);
        var info = new ProcessStartInfo(fileName, arguments) { WorkingDirectory = workingDirectory, UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true };
        var process = new Process { StartInfo = info, EnableRaisingEvents = true };
        process.OutputDataReceived += (_, e) => { if (e.Data is not null) Append(log, e.Data); };
        process.ErrorDataReceived += (_, e) => { if (e.Data is not null) Append(log, e.Data); };
        process.Exited += (_, _) => Log($"Child exited: {fileName} {arguments}");
        if (!process.Start()) throw new InvalidOperationException($"Could not start {fileName}");
        process.BeginOutputReadLine(); process.BeginErrorReadLine(); children.Add(process);
        Log($"Started {fileName} {arguments}");
    }

    private async Task RunCheckedAsync(string fileName, string arguments, string workingDirectory)
    {
        if (!File.Exists(fileName)) throw new FileNotFoundException("The backend virtual environment is missing. Run scripts\\setup.ps1 first.", fileName);
        using var process = Process.Start(new ProcessStartInfo(fileName, arguments) { WorkingDirectory = workingDirectory, UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true }) ?? throw new InvalidOperationException("Could not apply database migrations.");
        var output = await process.StandardOutput.ReadToEndAsync(); var error = await process.StandardError.ReadToEndAsync(); await process.WaitForExitAsync(); Log(output + error);
        if (process.ExitCode != 0) throw new InvalidOperationException("Database migration failed. See the launcher log for details.");
    }

    private async Task WaitForAsync(string url, TimeSpan timeout)
    {
        using var client = new HttpClient { Timeout = TimeSpan.FromSeconds(3) }; var deadline = DateTime.UtcNow + timeout;
        while (DateTime.UtcNow < deadline && !stop.IsCancellationRequested)
        {
            try { using var response = await client.GetAsync(url, stop.Token); if ((int)response.StatusCode < 500) return; } catch { }
            await Task.Delay(500, stop.Token);
        }
        throw new TimeoutException($"Timed out waiting for {url}");
    }

    private static async Task<bool> IsHealthyAsync(string url)
    {
        try
        {
            using var client = new HttpClient { Timeout = TimeSpan.FromSeconds(2) };
            using var response = await client.GetAsync(url);
            return (int)response.StatusCode < 500;
        }
        catch { return false; }
    }

    private void OpenBrowser() => Process.Start(new ProcessStartInfo("http://127.0.0.1:5173") { UseShellExecute = true });

    private static bool IsPortOpen(int port)
    {
        try
        {
            using var client = new System.Net.Sockets.TcpClient();
            var task = client.ConnectAsync("127.0.0.1", port);
            return task.Wait(TimeSpan.FromMilliseconds(250)) && client.Connected;
        }
        catch { return false; }
    }

    protected override void ExitThreadCore()
    {
        if (shuttingDown) return; shuttingDown = true; stop.Cancel();
        foreach (var child in children.AsEnumerable().Reverse())
        {
            try { if (!child.HasExited) { child.Kill(entireProcessTree: true); child.WaitForExit(3000); } } catch { }
            child.Dispose();
        }
        tray.Visible = false; tray.Dispose(); base.ExitThreadCore();
    }

    private string FindRepositoryRoot()
    {
        var current = new DirectoryInfo(AppContext.BaseDirectory);
        while (current is not null)
        {
            if (File.Exists(Path.Combine(current.FullName, "backend", ".venv", "Scripts", "python.exe")) && Directory.Exists(Path.Combine(current.FullName, "frontend"))) return current.FullName;
            current = current.Parent;
        }
        throw new DirectoryNotFoundException("Furever repository not found. Place Furever.exe in the project folder or its launcher folder.");
    }

    private static bool CommandExists(string command)
    {
        try { using var p = Process.Start(new ProcessStartInfo("where.exe", command) { UseShellExecute = false, CreateNoWindow = true }); p?.WaitForExit(2000); return p?.ExitCode == 0; } catch { return false; }
    }

    private void Log(string message) => Append(logPath, $"[{DateTime.Now:yyyy-MM-dd HH:mm:ss}] {message}");
    private static void Append(string path, string message) { try { File.AppendAllText(path, message + Environment.NewLine, Encoding.UTF8); } catch { } }
}
