using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;

// The GUI only reads its embedded catalog. The developer CLI still accepts a local catalog.
internal sealed class BundledCatalog : IDisposable {
    internal const string Resource = "BundledMods.zip";
    internal string Root { get; private set; }

    static void CheckDistributable(string root) {
        var packages = ModPlanner.Discover(root);
        foreach (var package in packages)
            if (package.Operations.Any(o => o.Type == "script") ||
                package.Assets.Values.Any(a => Path.GetExtension(a.Path).Equals(".ps1", StringComparison.OrdinalIgnoreCase)))
                throw new IOException("The standalone installer cannot bundle installation scripts: " + package.Id);
        ModInstall.Prepare(root, InstallProfile.VanillaPortable, null, null, true);
        ModInstall.Prepare(root, InstallProfile.CoreOnly, null, null, true);
        ModInstall.Prepare(root, InstallProfile.Full, null, null, true);
    }

    internal static void Build(string source, string output) {
        var path = Path.GetFullPath(output);
        if (File.Exists(path) || Directory.Exists(path))
            throw new IOException("Choose a new bundle path: " + path);
        var staged = Path.Combine(Path.GetDirectoryName(path), ".bundle-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(staged);
        var root = Path.Combine(staged, "catalog");
        var zip = Path.Combine(staged, "catalog.zip");
        try {
            ModInstall.StageCatalog(source, root);
            CheckDistributable(root);
            using (var archive = ZipFile.Open(zip, ZipArchiveMode.Create)) {
                foreach (var file in Directory.GetFiles(root, "*", SearchOption.AllDirectories).OrderBy(x => x, StringComparer.Ordinal)) {
                    var relative = file.Substring(root.Length + 1).Replace(Path.DirectorySeparatorChar, (char)47);
                    archive.CreateEntryFromFile(file, relative, CompressionLevel.Optimal);
                }
            }
            File.Move(zip, path);
        } finally {
            Directory.Delete(staged, true);
        }
    }

    internal string Open(Assembly assembly) {
        if (Root != null) return Root;
        using (var resource = assembly.GetManifestResourceStream(Resource)) {
            if (resource == null) throw new IOException("This setup does not contain a bundled mod catalog. Rebuild Compile.cmd.");
            var root = Path.Combine(Path.GetTempPath(), "Madden05Catalog-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(root);
            try {
                using (var archive = new ZipArchive(resource, ZipArchiveMode.Read, false)) {
                    foreach (var entry in archive.Entries) {
                        var name = entry.FullName;
                        if (String.IsNullOrEmpty(name) || name.EndsWith("/", StringComparison.Ordinal) ||
                            name.EndsWith("\\", StringComparison.Ordinal))
                            throw new IOException("Unexpected directory in the embedded catalog: " + name);
                        var destination = ModOperations.SafePath(root, name);
                        Directory.CreateDirectory(Path.GetDirectoryName(destination));
                        using (var input = entry.Open())
                        using (var output = File.Open(destination, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                            input.CopyTo(output);
                    }
                }
                Root = root;
                return Root;
            } catch {
                Release(root);
                throw;
            }
        }
    }

    internal static void Verify(Assembly assembly) {
        XidiRuntime.VerifyEmbedded(assembly);
        using (var bundle = new BundledCatalog())
            CheckDistributable(bundle.Open(assembly));
    }

    static void Release(string path) {
        try {
            Directory.Delete(path, true);
        } catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }

    public void Dispose() {
        if (Root == null) return;
        Release(Root);
        Root = null;
    }
}
