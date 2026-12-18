using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;

internal static class XidiRuntime {
    // The shipped x86 Xidi 5.0.0 PE reports MSVC linker 14.44.
    // 14.32 reproduced the crash; signed package 14.52.37025.0 passed the laptop A/B.
    internal static readonly Version Minimum = new Version(14, 44, 0, 0);
    internal const string Help = "https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist";
    internal const string Resource = "MaddenNext27.VCRuntime.x86.exe";
    const long Size = 6917368;
    const string Digest = "067B997E8E2D444EDA6F5ADCE816FCAB23154192C4C04F8EEBB24B01A757F4BF";
    static readonly string[] RuntimeFiles = {
        "msvcp140.dll", "vcruntime140.dll", "msvcp140_atomic_wait.dll"
    };

    internal static bool Supported(Version actual) {
        return actual != null && actual >= Minimum;
    }
    internal static bool Installed() {
        string dir = Environment.GetFolderPath(Environment.SpecialFolder.SystemX86);
        if (String.IsNullOrEmpty(dir)) dir = Environment.SystemDirectory;
        foreach (string name in RuntimeFiles) {
            string path = Path.Combine(dir, name);
            if (!File.Exists(path)) return false;
            var f = FileVersionInfo.GetVersionInfo(path);
            if (!Supported(new Version(f.FileMajorPart, f.FileMinorPart, f.FileBuildPart, f.FilePrivatePart)))
                return false;
        }
        return true;
    }
    internal static bool UsesWrapper(string gameRoot) {
        return File.Exists(Path.Combine(gameRoot, "dinput8.dll")) &&
               File.Exists(Path.Combine(gameRoot, "Xidi.32.dll"));
    }
    internal static void RequireInstalled() {
        if (!Installed())
            throw new IOException("Xbox controller support requires the Microsoft Visual C++ x86 Redistributable (14.44 or newer). Run Madden NEXT setup or install the x86 package at " + Help + ".");
    }
    static bool Verified(Stream payload) {
        if (payload == null || payload.Length != Size) return false;
        using (var sha = SHA256.Create())
            return Digest == BitConverter.ToString(sha.ComputeHash(payload)).Replace("-", "");
    }
    internal static void VerifyEmbedded(Assembly assembly) {
        using (var payload = assembly.GetManifestResourceStream(Resource))
            if (!Verified(payload)) throw new IOException("The embedded Microsoft Visual C++ x86 installer is missing or failed verification.");
    }
    internal static void Install(Assembly assembly, string workDirectory) {
        if (Installed()) return;
        VerifyEmbedded(assembly);
        string path = Path.Combine(workDirectory, "vc-redist-x86-" + Guid.NewGuid().ToString("N") + ".exe");
        bool owned = false;
        try {
            using (var payload = assembly.GetManifestResourceStream(Resource))
            using (var output = File.Open(path, FileMode.CreateNew, FileAccess.Write, FileShare.None)) {
                owned = true;
                payload.CopyTo(output);
            }
            // Prevent replacement/writes while the verified package is being launched.
            using (var locked = File.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read)) {
                if (!Verified(locked)) throw new IOException("The Microsoft runtime installer failed hash verification.");
                var start = new ProcessStartInfo(path, "/install /passive /norestart") {
                    UseShellExecute = true, Verb = "runas", WorkingDirectory = Environment.SystemDirectory
                };
                int result;
                using (var child = Process.Start(start)) {
                    if (child == null) throw new IOException("Windows did not start the Microsoft runtime installer.");
                    child.WaitForExit();
                    result = child.ExitCode;
                }
                if (result == 3010 || result == 1641)
                    throw new IOException("Windows needs a restart to finish installing the Microsoft Visual C++ x86 runtime. Restart, then rerun Madden NEXT setup.");
                if (result != 0 && result != 1638)
                    throw new IOException("The Microsoft Visual C++ x86 runtime installer stopped (exit code " + result + "). No game files were installed.");
            }
            RequireInstalled();
        } finally {
            if (owned) File.Delete(path);
        }
    }
}