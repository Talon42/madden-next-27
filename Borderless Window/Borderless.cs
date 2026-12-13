using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using System.ComponentModel;

internal static class Borderless {
    [StructLayout(LayoutKind.Sequential)] internal struct Rect {
        public int Left, Top, Right, Bottom;
        public int Width { get { return Right-Left; } }
        public int Height { get { return Bottom-Top; } }
        public bool Same(Rect other) { return Left==other.Left && Top==other.Top && Right==other.Right && Bottom==other.Bottom; }
    }
    [StructLayout(LayoutKind.Sequential)] internal struct MonitorInfo { public int Size; public Rect Bounds, Work; public uint Flags; }
    [StructLayout(LayoutKind.Sequential)] internal struct Msg {
        public IntPtr Window;
        public uint Message;
        public UIntPtr W;
        public IntPtr L;
        public uint Time;
        public int X, Y;
        public uint Private;
    }
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr h, uint flags);
    [DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern bool GetMonitorInfo(IntPtr h, ref MonitorInfo info);
    [DllImport("user32.dll", SetLastError=true)] static extern bool GetWindowRect(IntPtr h, out Rect rect);
    [DllImport("user32.dll", EntryPoint="GetWindowLongW", SetLastError=true)] static extern int ReadLong(IntPtr h, int index);
    [DllImport("user32.dll", EntryPoint="SetWindowLongW", SetLastError=true)] static extern int WriteLong(IntPtr h, int index, int value);
    [DllImport("kernel32.dll")] static extern void SetLastError(uint value);
    [DllImport("user32.dll", SetLastError=true)] static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int height, uint f);
    [DllImport("user32.dll")] static extern bool IsWindow(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint id);
    [DllImport("user32.dll", SetLastError=true)] static extern bool RegisterHotKey(IntPtr h, int id, uint modifiers, uint key);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr h, int id);
    [DllImport("user32.dll")] static extern bool PeekMessage(out Msg msg, IntPtr h, uint min, uint max, uint flags);

    const int Style=-16, ExStyle=-20;
    const int Frame=0x00CF0000, ExFrame=0x00020301, Popup=unchecked((int)0x80000000);
    const uint PositionFlags=0x34; // no z-order change, no activation, apply new frame
    const int HotkeyId=106, HotkeyMessage=0x0312;
    static int Read(IntPtr h,int key) {
        SetLastError(0);
        int value=ReadLong(h,key), error=Marshal.GetLastWin32Error();
        if (value==0 && error!=0) throw new Win32Exception(error);
        return value;
    }
    static void Write(IntPtr h,int key,int value) {
        SetLastError(0);
        int old=WriteLong(h,key,value), error=Marshal.GetLastWin32Error();
        if (old==0 && error!=0) throw new Win32Exception(error);
    }
    static Rect Bounds(IntPtr h) {
        Rect r;
        if(!GetWindowRect(h,out r)) throw new Win32Exception();
        return r;
    }
    static Rect Monitor(IntPtr h) {
        MonitorInfo m=new MonitorInfo();
        m.Size=Marshal.SizeOf(typeof(MonitorInfo));
        if (!GetMonitorInfo(MonitorFromWindow(h,2),ref m)) throw new Win32Exception();
        return m.Bounds;
    }
    static void Place(IntPtr h, Rect r) {
        if(!SetWindowPos(h,IntPtr.Zero,r.Left,r.Top,r.Width,r.Height,PositionFlags)) throw new Win32Exception();
    }
    sealed class Changed : IDisposable {
        readonly IntPtr handle;
        readonly uint process;
        readonly int style, exStyle;
        readonly Rect original;
        internal Changed(IntPtr h) {
            handle=h;
            GetWindowThreadProcessId(h,out process);
            style=Read(h,Style); exStyle=Read(h,ExStyle); original=Bounds(h);
            try {
                Write(h,Style,(style & ~Frame) | Popup);
                Write(h,ExStyle,exStyle & ~ExFrame);
                Place(h,Monitor(h));
            } catch {
                try { Dispose(); } catch {}
                throw;
            }
        }
        public void Dispose() {
            uint id;
            if(!IsWindow(handle) || GetWindowThreadProcessId(handle,out id)==0 || id!=process) return;
            Write(handle,Style,style);
            Write(handle,ExStyle,exStyle);
            Place(handle,original);
        }
    }
    static int TestTarget() {
        using(var form=new Form { Text="Madden borderless test target", Width=640, Height=480 }) {
            Application.Run(form);
        }
        return 0;
    }
    static int Test() {
        var exe=System.Reflection.Assembly.GetExecutingAssembly().Location;
        using(var app=Process.Start(new ProcessStartInfo(exe,"--test-target"){UseShellExecute=false,CreateNoWindow=true})) {
            try {
                var wait=Stopwatch.StartNew();
                IntPtr h=IntPtr.Zero;
                while(h==IntPtr.Zero && !app.HasExited && wait.Elapsed.TotalSeconds<8) {
                    app.Refresh();
                    h=app.MainWindowHandle;
                    if(h==IntPtr.Zero) Thread.Sleep(50);
                }
                if(h==IntPtr.Zero) throw new Exception("Cross-process test window was not found.");
                uint actual;
                GetWindowThreadProcessId(h,out actual);
                if(actual!=app.Id) throw new Exception("Cross-process test window was not owned by the test target.");
                Rect before=Bounds(h);
                int style=Read(h,Style), ex=Read(h,ExStyle);
                using(new Changed(h)) {
                    if ((Read(h,Style)&Frame)!=0 || !Bounds(h).Same(Monitor(h))) throw new Exception("Borderless geometry or style did not apply.");
                }
                if(Read(h,Style)!=style || Read(h,ExStyle)!=ex || !Bounds(h).Same(before)) throw new Exception("Restoration mismatch.");
                Console.WriteLine("PASS: applied and restored styles and bounds on a separate process's window.");
            } finally {
                if(!app.HasExited && (!app.CloseMainWindow() || !app.WaitForExit(2000))) app.Kill();
            }
        }
        return 0;
    }
    static string logPath;
    static void Log(string message) {
        Console.WriteLine(message);
        if(logPath!=null) {
            try { File.AppendAllText(logPath,DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff")+" "+message+Environment.NewLine); }
            catch (IOException) {} catch (UnauthorizedAccessException) {}
        }
    }
    static bool Ready(IntPtr h) {
        if(h==IntPtr.Zero || !IsWindow(h) || IsIconic(h)) return false;
        Rect r=Bounds(h);
        return r.Width>=480 && r.Height>=320;
    }
    static int Live(string path, bool launch, bool automatic) {
        Log("Waiting for Madden. Ctrl+Alt+B toggles borderless.");
        if(!RegisterHotKey(IntPtr.Zero,HotkeyId,0x4003,0x42)) throw new Win32Exception();
        Process game=null, launcher=null;
        Changed changed=null;
        try {
            if(launch) {
                var root=Path.GetDirectoryName(path);
                foreach(string app in new[]{"mainapp","Madden05","Play","patch"})
                    if(Process.GetProcessesByName(app).Length!=0) throw new Exception("Close Madden and its launcher before starting the test.");
                var docs=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),"Madden NFL 2005");
                if(Directory.Exists(docs) || File.Exists(docs)) throw new Exception("An existing Madden Documents folder would conflict. Nothing was launched.");
                using(var lm=Microsoft.Win32.RegistryKey.OpenBaseKey(Microsoft.Win32.RegistryHive.LocalMachine,Microsoft.Win32.RegistryView.Registry32))
                using(var key=lm.OpenSubKey(@"SOFTWARE\EA SPORTS\Madden NFL 2005"))
                    if(key!=null) throw new Exception("An existing Madden registry key would conflict. Nothing was launched.");
                launcher=Process.Start(new ProcessStartInfo(Path.Combine(root,"Play.exe")){WorkingDirectory=root,UseShellExecute=true});
            }
            var timer=Stopwatch.StartNew();
            while(game==null && timer.Elapsed.TotalSeconds<90) {
                foreach(var p in Process.GetProcessesByName("mainapp")) {
                    try {
                        if(game==null && String.Equals(p.MainModule.FileName,path,StringComparison.OrdinalIgnoreCase)) { game=p; continue; }
                    } catch (Win32Exception) {}
                    catch (InvalidOperationException) {}
                    p.Dispose();
                }
                if(game==null && launcher!=null && launcher.HasExited) throw new Exception("The Madden launcher exited before the test game window appeared.");
                if(game==null) Thread.Sleep(150);
            }
            if(game==null) throw new Exception("Madden did not start from the expected folder.");
            Log("Madden process found: "+game.Id+". Waiting for a stable game window.");
            bool enabled=automatic;
            IntPtr candidate=IntPtr.Zero, applied=IntPtr.Zero;
            var stable=Stopwatch.StartNew();
            while(!game.HasExited) {
                game.Refresh();
                IntPtr current=game.MainWindowHandle;
                if(current!=candidate) { candidate=current; stable.Restart(); }
                if(changed!=null && current!=IntPtr.Zero && current!=applied && Ready(current) && stable.ElapsedMilliseconds>=750) {
                    changed.Dispose(); changed=null; applied=IntPtr.Zero;
                }
                if(enabled && changed==null && Ready(current) && stable.ElapsedMilliseconds>=750) {
                    changed=new Changed(current);
                    applied=current;
                    Rect actual=Bounds(current), target=Monitor(current);
                    if(!actual.Same(target)) {
                        changed.Dispose(); changed=null;
                        throw new Exception("Madden did not accept the requested borderless window size.");
                    }
                    Log("Borderless on: "+actual.Width+"x"+actual.Height+" via HWND "+current.ToInt64());
                }
                Msg msg;
                while(PeekMessage(out msg,IntPtr.Zero,HotkeyMessage,HotkeyMessage,1)) {
                    if(msg.W.ToUInt64()!=HotkeyId) continue;
                    game.Refresh();
                    IntPtr h=game.MainWindowHandle;
                    if(h==IntPtr.Zero || h!=GetForegroundWindow() || IsIconic(h)) continue;
                    enabled=!enabled;
                    if(!enabled && changed!=null) { changed.Dispose(); changed=null; applied=IntPtr.Zero; Log("Borderless off"); }
                }
                Thread.Sleep(40);
            }
            return 0;
        } finally {
            if(changed!=null) changed.Dispose();
            if(game!=null) game.Dispose();
            if(launcher!=null) launcher.Dispose();
            UnregisterHotKey(IntPtr.Zero,HotkeyId);
        }
    }
    [STAThread] static int Main(string[] args) {
        SetProcessDPIAware();
        try {
            if(args.Length==1 && args[0]=="--self-test") return Test();
            if(args.Length==1 && args[0]=="--test-target") return TestTarget();
            string root=AppDomain.CurrentDomain.BaseDirectory;
            string pathFile=Path.Combine(root,"test-game-path.txt");
            bool installed=File.Exists(Path.Combine(root,"mainapp.exe")) && File.Exists(Path.Combine(root,"Play.exe"));
            string gameDirectory=installed ? root : (File.Exists(pathFile) ? File.ReadAllText(pathFile).Trim() : Path.Combine(root,"Game"));
            if(installed) logPath=Path.Combine(root,"borderless.log");
            string expected=Path.GetFullPath(Path.Combine(gameDirectory,"mainapp.exe"));
            if(args.Length>1) throw new ArgumentException("Supply at most one test executable path.");
            string path=args.Length==0 ? expected : Path.GetFullPath(args[0]);
            if(!File.Exists(path) || !String.Equals(path,expected,StringComparison.OrdinalIgnoreCase)) throw new ArgumentException("This prototype is limited to the separate Game test copy.");
            if(installed) {
                string ini=Path.Combine(root,"Saves","madden.ini");
                if(!File.Exists(ini) || !System.Text.RegularExpressions.Regex.IsMatch(File.ReadAllText(ini),@"^Windowed Mode \[Yes/No\]\s*=\s*Yes\s*$",System.Text.RegularExpressions.RegexOptions.Multiline|System.Text.RegularExpressions.RegexOptions.IgnoreCase))
                    throw new Exception("Set Windowed Mode [Yes/No] = Yes in Saves\\madden.ini first.");
            }
            return Live(path,args.Length==0,installed);
        } catch(Exception e) { Log("Error: "+e.Message); if(args.Length==0) MessageBox.Show(e.Message,"Madden borderless test",MessageBoxButtons.OK,MessageBoxIcon.Warning); return 1; }
    }
}
