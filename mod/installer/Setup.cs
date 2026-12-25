// Graphical front end for files\install.ps1. All artwork is read at run time from the player's own
// copy of the game; none is built into this program. Compiled by tools\build_mod.py (C# 5).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;

class Setup : Form
{
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern IntPtr LoadLibraryEx(string name, IntPtr file, uint flags);
    [DllImport("kernel32.dll")] static extern bool FreeLibrary(IntPtr module);
    [DllImport("user32.dll")] static extern IntPtr LoadBitmap(IntPtr module, IntPtr id);
    [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr handle);

    static readonly Color Back = Color.FromArgb(10, 12, 10), Field = Color.FromArgb(0, 0, 0),
        Green = Color.FromArgb(40, 230, 40), Dim = Color.FromArgb(20, 120, 20), Yellow = Color.FromArgb(245, 225, 40),
        Red = Color.FromArgb(255, 90, 60), Pale = Color.FromArgb(185, 200, 185);

    readonly string home = AppDomain.CurrentDomain.BaseDirectory;
    string originalHash = "", version = "";
    string source;                  // what install.ps1 receives: an .iso, or a folder holding the game
    bool sourceGood, busy, installed;

    PictureBox art; Label artHint, sourceStatus, folderStatus, videoStatus;
    TextBox sourceBox, folderBox, ffmpegBox, log;
    CheckBox convert, shortcut; Button install, play, browseTool; ProgressBar bar;
    Process running;
    readonly List<Control> inputs = new List<Control>();

    [STAThread]
    static void Main(string[] args)
    {
        Application.EnableVisualStyles();
        var form = new Setup();
        // "--preview picture.png [source]" draws the window to a file and exits (used for testing)
        if (args.Length >= 2 && args[0] == "--preview")
        {
            form.StartPosition = FormStartPosition.Manual; form.Location = new Point(-4000, -4000);
            form.ShowInTaskbar = false; form.Show();
            if (args.Length > 2) form.UseSource(args[2]);
            Application.DoEvents();
            using (var shot = new Bitmap(form.Width, form.Height))
            {
                form.DrawToBitmap(shot, new Rectangle(0, 0, form.Width, form.Height));
                shot.Save(args[1]);
            }
            return;
        }
        Application.Run(form);
    }

    Setup()
    {
        Text = "Tribal Rage - Modern Systems Mod";
        AutoScaleMode = AutoScaleMode.None;
        ClientSize = new Size(1040, 640);
        FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        BackColor = Back; ForeColor = Pale; Font = Px(13);
        try
        {
            var json = File.ReadAllText(Path.Combine(home, "files", "patches.json"));
            originalHash = Regex.Match(json, "\"originalSha256\":\\s*\"([0-9a-f]+)\"").Groups[1].Value;
            version = Regex.Match(json, "\"version\":\\s*\"([^\"]+)\"").Groups[1].Value;
        }
        catch (Exception)
        {
            MessageBox.Show("The 'files' folder is missing. Unzip the whole download, then run this again.", Text);
            Environment.Exit(1);
        }
        Build();
        Shown += delegate { if (source == null) { var d = FindDisc(); if (d != null) UseSource(d); } };
        FormClosing += delegate(object s, FormClosingEventArgs e)
        {
            if (!busy) return;
            if (MessageBox.Show(this, "Stop the installation? If the game has already been copied it stays playable, " +
                    "without any cutscenes still being converted.", Text, MessageBoxButtons.YesNo) == DialogResult.Yes) Stop();
            else e.Cancel = true;
        };
    }

    static Font Px(float size, FontStyle style = FontStyle.Regular) { return new Font("Segoe UI", size, style, GraphicsUnit.Pixel); }

    T Add<T>(T c, int x, int y, int w, int h) where T : Control { c.SetBounds(x, y, w, h); Controls.Add(c); return c; }
    Label Words(string text, int x, int y, int w, int h, Color color, Font font = null)
    {
        return Add(new Label { Text = text, ForeColor = color, Font = font ?? Font }, x, y, w, h);
    }
    TextBox Input(int x, int y, int w)
    {
        var t = Add(new TextBox { BackColor = Field, ForeColor = Green, BorderStyle = BorderStyle.FixedSingle }, x, y, w, 24);
        inputs.Add(t); return t;
    }
    Button Push(string text, int x, int y, int w, int h, EventHandler click, bool track = true)
    {
        var b = Add(new Button { Text = text, FlatStyle = FlatStyle.Flat, ForeColor = Green, BackColor = Field }, x, y, w, h);
        b.FlatAppearance.BorderColor = Dim; b.FlatAppearance.MouseOverBackColor = Color.FromArgb(10, 50, 10);
        b.Click += click; if (track) inputs.Add(b); return b;
    }
    void Heading(string text, int y) { Words(text, 548, y, 470, 20, Yellow, Px(14, FontStyle.Bold)); }

    void Build()
    {
        art = Add(new PictureBox { BackColor = Field, SizeMode = PictureBoxSizeMode.Zoom }, 16, 16, 512, 512);
        artHint = new Label { Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleCenter, ForeColor = Green,
            Font = Px(22), Text = "TRIBAL RAGE\n\nShow me your copy of the game\nto get started." };
        art.Controls.Add(artHint);
        Words("MODERN SYSTEMS MOD  " + version, 16, 540, 380, 30, Green, Px(20, FontStyle.Bold));
        Words("thx - machin.e", 396, 540, 132, 30, Yellow, Px(16, FontStyle.Bold)).TextAlign = ContentAlignment.TopRight;
        Words("Unofficial fan project. You need your own copy of Tribal Rage 1.02.\nThe picture above is read from your disc.",
            16, 574, 512, 34, Pale);
        Words("For Sarah, with love. My first ever mod.", 16, 612, 512, 22, Yellow, Px(14, FontStyle.Bold));

        Heading("1.  Your Tribal Rage 1.02 disc", 14);
        sourceBox = Input(548, 40, 300); sourceBox.ReadOnly = true;
        Push("Disc image...", 856, 39, 90, 26, delegate { PickImage(); });
        Push("Folder...", 952, 39, 72, 26, delegate { PickFolder("Choose the disc drive or the folder holding the game", UseSource); });
        sourceStatus = Words("Insert the disc, or choose your .iso file.", 548, 68, 476, 20, Pale);

        Heading("2.  Install to", 104);
        folderBox = Input(548, 130, 398);
        Push("Browse...", 952, 129, 72, 26, delegate { PickFolder("Choose an empty folder for the modded game",
            p => folderBox.Text = Directory.EnumerateFileSystemEntries(p).Any() && !IsInstall(p) ? Path.Combine(p, "Tribal Rage Modern") : p); });
        folderStatus = Words("", 548, 158, 476, 20, Pale);
        folderBox.TextChanged += delegate { Refreshed(); };

        Heading("3.  Cutscenes", 192);
        convert = Add(new CheckBox { Text = "Convert the cutscenes (takes several minutes)", ForeColor = Green, Font = Px(15) },
            548, 218, 476, 24);
        inputs.Add(convert);
        Words("ffmpeg, a free tool, does the converting:", 548, 248, 370, 20, Pale);
        var get = Add(new LinkLabel { Text = "Get ffmpeg", LinkColor = Green, ActiveLinkColor = Yellow, TextAlign = ContentAlignment.TopRight },
            924, 248, 100, 20);
        get.LinkClicked += delegate { Process.Start("https://ffmpeg.org/download.html"); };
        ffmpegBox = Input(548, 270, 398);
        browseTool = Push("Browse...", 952, 269, 72, 26, delegate {
            using (var d = new OpenFileDialog { Filter = "ffmpeg.exe|ffmpeg.exe", Title = "Find ffmpeg.exe" })
                if (d.ShowDialog(this) == DialogResult.OK) ffmpegBox.Text = d.FileName; });
        videoStatus = Words("", 548, 298, 476, 20, Pale);
        ffmpegBox.TextChanged += delegate { Refreshed(); };
        convert.CheckedChanged += delegate { Refreshed(); };

        shortcut = Add(new CheckBox { Text = "Put a shortcut on my desktop", Checked = true, ForeColor = Pale }, 548, 334, 300, 24);
        inputs.Add(shortcut);

        install = Push("INSTALL", 548, 372, 236, 44, delegate { Install(); }, false);
        play = Push("PLAY", 792, 372, 232, 44, delegate { Play(); }, false);
        install.Font = play.Font = Px(18, FontStyle.Bold);
        bar = Add(new ProgressBar { Style = ProgressBarStyle.Blocks, MarqueeAnimationSpeed = 30 }, 548, 424, 476, 8);
        log = Add(new TextBox { Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, BackColor = Field,
            ForeColor = Green, BorderStyle = BorderStyle.FixedSingle, Font = new Font("Consolas", 12, GraphicsUnit.Pixel) },
            548, 440, 476, 184);

        folderBox.Text = @"C:\Games\Tribal Rage Modern";
        ffmpegBox.Text = FindFfmpeg() ?? "";
        Refreshed();
    }

    static bool IsInstall(string folder) { return File.Exists(Path.Combine(folder, "mod", "install.json")); }
    static bool IsUnfinished(string folder) { return File.Exists(Path.Combine(folder, "mod", "copying")); }

    // end the install script and any converters it started
    void Stop()
    {
        busy = false;
        try
        {
            if (running != null && !running.HasExited)
                using (var kill = Process.Start(new ProcessStartInfo("taskkill.exe", "/T /F /PID " + running.Id)
                    { UseShellExecute = false, CreateNoWindow = true })) kill.WaitForExit();
        }
        catch (Exception) { }
    }

    static string FindDisc()
    {
        foreach (var d in DriveInfo.GetDrives())
            try { if (d.IsReady && File.Exists(Path.Combine(d.Name, "Tribal Rage", "TribalRage.exe"))) return d.Name; }
            catch (Exception) { }
        return null;
    }

    string FindFfmpeg()
    {
        var places = new List<string> { home,
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Microsoft\WinGet\Links") };
        places.AddRange((Environment.GetEnvironmentVariable("PATH") ?? "").Split(';'));
        foreach (var p in places)
            try { var f = Path.Combine(p.Trim('"'), "ffmpeg.exe"); if (p.Length > 0 && File.Exists(f)) return f; }
            catch (ArgumentException) { }
        return null;
    }

    void PickImage()
    {
        using (var d = new OpenFileDialog { Filter = "Disc image (*.iso)|*.iso", Title = "Choose your Tribal Rage disc image" })
            if (d.ShowDialog(this) == DialogResult.OK) UseSource(d.FileName);
    }

    void PickFolder(string why, Action<string> use)
    {
        using (var d = new FolderBrowserDialog { Description = why })
            if (d.ShowDialog(this) == DialogResult.OK) use(d.SelectedPath);
    }

    // Check the chosen disc, image or folder, and show its artwork.
    void UseSource(string path)
    {
        sourceBox.Text = path; source = path; sourceGood = false;
        Cursor = Cursors.WaitCursor; Say(sourceStatus, "Checking...", Pale); Application.DoEvents();
        try
        {
            var root = path;
            if (path.EndsWith(".iso", StringComparison.OrdinalIgnoreCase)) root = Mount(path);
            var game = new[] { root, Path.Combine(root, "Tribal Rage") }.FirstOrDefault(
                p => File.Exists(Path.Combine(p, "TribalRage.exe")) && Directory.Exists(Path.Combine(p, "data")));
            if (game == null) throw new Exception("No Tribal Rage game files found there.");
            using (var sha = SHA256.Create())
            using (var f = File.OpenRead(Path.Combine(game, "TribalRage.exe")))
                if (BitConverter.ToString(sha.ComputeHash(f)).Replace("-", "").ToLowerInvariant() != originalHash)
                    throw new Exception("This is not the unmodified version 1.02 of TribalRage.exe.");
            sourceGood = true;
            ShowArt(new[] { Path.Combine(root, "AUTORUN.exe"), Path.Combine(game, "..", "AUTORUN.exe") });
            try { Icon = Icon.ExtractAssociatedIcon(Path.Combine(game, "TribalRage.exe")); } catch (Exception) { }
            Say(sourceStatus, "Tribal Rage 1.02 found.", Green);
        }
        catch (Exception e) { Say(sourceStatus, e.Message, Red); }
        Cursor = Cursors.Default; Refreshed();
    }

    static string Mount(string iso)
    {
        var script = "$p = '" + iso.Replace("'", "''") + "'; $i = Get-DiskImage -ImagePath $p; " +
            "if (-not $i.Attached) { $i = Mount-DiskImage -ImagePath $p -PassThru }; ($i | Get-Volume).DriveLetter";
        var info = new ProcessStartInfo("powershell.exe", "-NoProfile -NonInteractive -EncodedCommand " +
            Convert.ToBase64String(System.Text.Encoding.Unicode.GetBytes("$ProgressPreference='SilentlyContinue'; " + script)))
            { UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true };
        using (var p = Process.Start(info))
        {
            var letter = p.StandardOutput.ReadToEnd().Trim(); p.WaitForExit();
            if (p.ExitCode != 0 || letter.Length != 1) throw new Exception("Windows could not open that disc image.");
            return letter + @":\";
        }
    }

    // The cover painting is bitmap 129 inside the disc's AUTORUN.exe.
    void ShowArt(string[] candidates)
    {
        foreach (var file in candidates.Where(File.Exists))
        {
            var module = LoadLibraryEx(file, IntPtr.Zero, 2 /* as data only: nothing is run */);
            if (module == IntPtr.Zero) continue;
            var bitmap = LoadBitmap(module, (IntPtr)129);
            if (bitmap != IntPtr.Zero) { art.Image = Image.FromHbitmap(bitmap); artHint.Visible = false; DeleteObject(bitmap); }
            FreeLibrary(module);
            if (art.Image != null) return;
        }
        artHint.Text = "TRIBAL RAGE";
    }

    static void Say(Label label, string text, Color color) { label.Text = text; label.ForeColor = color; }

    void Refreshed()
    {
        if (install == null) return;
        var folder = folderBox.Text.Trim();
        bool update = false, folderGood = false;
        try
        {
            update = IsInstall(folder);
            folderGood = Path.IsPathRooted(folder) && (update || IsUnfinished(folder) || !Directory.Exists(folder)
                || !Directory.EnumerateFileSystemEntries(folder).Any());
        }
        catch (Exception) { }
        if (update) Say(folderStatus, "Already installed here: it will be updated, saves are kept.", Yellow);
        else if (folderGood) Say(folderStatus, "A new copy of the game goes here (about 450 MB).", Pale);
        else Say(folderStatus, "Choose a new or empty folder.", Red);
        var tool = ffmpegBox.Text.Trim();
        var toolGood = tool.Length > 0 && File.Exists(tool);
        ffmpegBox.Enabled = browseTool.Enabled = convert.Checked && !busy;
        browseTool.Visible = browseTool.Enabled;
        if (!convert.Checked) Say(videoStatus, "Not ticked: the game is installed without the cutscenes.", Pale);
        else if (toolGood) Say(videoStatus, "ffmpeg ready.", Green);
        else Say(videoStatus, tool.Length == 0 ? "ffmpeg not found: get it, or untick the box." : "That file does not exist.", Red);
        install.Text = update ? "APPLY" : "INSTALL";
        install.Enabled = !busy && folderGood && (sourceGood || update) && (!convert.Checked || toolGood);
        play.Enabled = play.Visible = !busy && (installed || update);
        install.Width = play.Visible ? 236 : 476;
        install.BackColor = install.Enabled ? Field : Color.FromArgb(60, 66, 60);
    }

    static string Quote(string s) { return "\"" + (s.EndsWith("\\") ? s + "\\" : s) + "\""; }

    void Install()
    {
        var folder = folderBox.Text.Trim();
        var args = "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File " + Quote(Path.Combine(home, "files", "install.ps1")) +
            " -InstallDir " + Quote(folder);
        if (!IsInstall(folder)) args += " -Source " + Quote(source);
        if (convert.Checked) args += " -Cutscenes -Ffmpeg " + Quote(ffmpegBox.Text.Trim());
        if (shortcut.Checked) args += " -Shortcut";

        busy = true; log.Clear(); bar.Style = ProgressBarStyle.Marquee;
        foreach (var c in inputs) c.Enabled = false;
        Refreshed();
        var worker = new Thread(() =>
        {
            var code = -1;
            try
            {
                var info = new ProcessStartInfo("powershell.exe", args) { UseShellExecute = false, CreateNoWindow = true,
                    RedirectStandardOutput = true, RedirectStandardError = true };
                using (var p = new Process { StartInfo = info })
                {
                    DataReceivedEventHandler show = (s, e) => { if (e.Data != null) BeginInvoke((Action)(() => log.AppendText(e.Data + Environment.NewLine))); };
                    p.OutputDataReceived += show; p.ErrorDataReceived += show;
                    p.Start(); running = p; p.BeginOutputReadLine(); p.BeginErrorReadLine(); p.WaitForExit(); code = p.ExitCode;
                }
            }
            catch (Exception e) { if (!IsDisposed) BeginInvoke((Action)(() => log.AppendText(e.Message + Environment.NewLine))); }
            if (!IsDisposed) BeginInvoke((Action)(() =>
            {
                busy = false; running = null; installed = code == 0;
                bar.Style = ProgressBarStyle.Blocks; bar.Value = installed ? 100 : 0;
                foreach (var c in inputs) c.Enabled = true;
                if (!installed) log.AppendText(Environment.NewLine + "Installation did not finish." + Environment.NewLine);
                Refreshed();
            }));
        });
        worker.IsBackground = true; worker.Start();
    }

    void Play()
    {
        var script = Path.Combine(folderBox.Text.Trim(), "Play.cmd");
        if (File.Exists(script)) Process.Start(new ProcessStartInfo(script) { WorkingDirectory = folderBox.Text.Trim() });
    }
}
