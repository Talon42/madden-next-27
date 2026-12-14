using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Text.RegularExpressions;

public static class ModOperations
{
    private static readonly StringComparer Paths = StringComparer.OrdinalIgnoreCase;
    private static readonly Regex Device = new Regex(@"^(CON|PRN|AUX|NUL|CLOCK\$|CONIN\$|CONOUT\$|COM[0-9¹²³]|LPT[0-9¹²³])$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

    public static string HashFile(string path)
    {
        using (var stream = File.OpenRead(path))
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
    }

    private static FileAttributes? Attributes(string path)
    {
        try { return File.GetAttributes(path); }
        catch (FileNotFoundException) { return null; }
        catch (DirectoryNotFoundException) { return null; }
    }

    private static void CheckPathNode(string path, bool directory)
    {
        var attributes = Attributes(path);
        if (!attributes.HasValue) return;
        if ((attributes.Value & FileAttributes.ReparsePoint) != 0)
            throw new IOException("Reparse points are not permitted: " + path);
        if (((attributes.Value & FileAttributes.Directory) != 0) != directory)
            throw new IOException("Unexpected file or directory: " + path);
    }

    private static string RelativePath(string relative)
    {
        if (String.IsNullOrEmpty(relative)) throw new IOException("Empty relative path.");
        var components = relative.Replace('\\', '/').Split('/');
        foreach (var component in components)
        {
            if (component.Length == 0 || component.EndsWith(".", StringComparison.Ordinal) ||
                component.EndsWith(" ", StringComparison.Ordinal) || component.IndexOfAny("<>:\"|?*~".ToCharArray()) >= 0 ||
                component.Any(Char.IsControl) || Device.IsMatch(component.Split('.')[0].TrimEnd(' ')))
                throw new IOException("Invalid Windows relative path: " + relative);
        }
        return String.Join("/", components);
    }

    public static string SafePath(string root, string rel)
    {
        string normalized = RelativePath(rel);
        string absolute = Path.GetFullPath(root);
        var ancestry = new Stack<string>();
        for (var directory = new DirectoryInfo(absolute); directory != null; directory = directory.Parent)
            ancestry.Push(directory.FullName);
        foreach (var directory in ancestry)
            CheckPathNode(directory, true);
        var parts = normalized.Split('/');
        for (int i = 0; i < parts.Length; i++)
        {
            absolute = Path.Combine(absolute, parts[i]);
            CheckPathNode(absolute, i < parts.Length - 1);
        }
        return absolute;
    }

    private static void CheckHash(string path, string expected, string description)
    {
        var attr = Attributes(path);
        if (attr.HasValue) CheckPathNode(path, false);
        string actual = attr.HasValue ? HashFile(path) : "absent";
        if (!Paths.Equals(expected, actual))
            throw new IOException(description + ": expected " + expected + ", found " + actual + ".");
    }

    private static string AssetPath(ModPackage mod, ModAsset asset)
    {
        string file = SafePath(mod.Root, asset.Path);
        if (!File.Exists(file)) throw new IOException("Missing asset " + mod.Id + ":" + asset.Id + " (" + asset.Path + ").");
        CheckHash(file, asset.Sha256, "Asset " + mod.Id + ":" + asset.Id);
        return file;
    }

    public static void VerifyAssets(IEnumerable<ModPackage> plan)
    {
        foreach (var mod in plan)
            foreach (var asset in mod.Assets.Values)
                AssetPath(mod, asset);
    }

    public static void VerifyBaselineTargets(string baseline, IEnumerable<ModPackage> plan)
    {
        var first = new HashSet<string>(Paths);
        foreach (var mod in plan)
            foreach (var operation in mod.Operations)
                if (operation.Type == "script")
                {
                    foreach (var target in operation.Targets)
                        VerifyFirst(baseline, first, mod.Id, target.Target, target.ExpectedSha256);
                }
                else
                    VerifyFirst(baseline, first, mod.Id, operation.Target, operation.ExpectedSha256);
    }

    private static void VerifyFirst(string baseline, HashSet<string> first, string mod, string target, string expected)
    {
        if (first.Add(RelativePath(target)))
            CheckHash(SafePath(baseline, target), expected, mod + " baseline " + target);
    }

    public static void ApplyAll(string stage, IEnumerable<ModPackage> plan, ISet<string> trustedScripts, Action<string, int> progress)
    {
        var packages = plan.ToArray();
        // Gate all scripts before mutating staging; a case-insensitive caller set must not widen authorization.
        var trusted = new HashSet<string>(trustedScripts ?? Enumerable.Empty<string>(), StringComparer.Ordinal);
        foreach (var mod in packages)
            if (mod.Operations.Any(x => x.Type == "script") && !trusted.Contains(mod.Id))
                throw new IOException("Custom install script needs explicit trust for mod: " + mod.Id);
        VerifyAssets(packages);
        for (int i = 0; i < packages.Length; i++)
        {
            var mod = packages[i];
            if (progress != null) progress("Installing " + mod.Name, i * 100 / packages.Length);
            foreach (var op in mod.Operations)
            {
                try { Apply(stage, mod, op); }
                catch (Exception error) { throw new IOException("Mod " + mod.Id + ", " + op.Type + " " + op.Target + ": " + error.Message, error); }
            }
        }
        if (progress != null) progress("Mod installation complete", 100);
    }

    private static void Copy(string source, string target, bool overwrite)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(target));
        // Copy only the named data stream, not NTFS alternate streams or source attributes.
        using (var input = File.OpenRead(source))
        using (var output = new FileStream(target, overwrite ? FileMode.Create : FileMode.CreateNew, FileAccess.Write, FileShare.None))
            input.CopyTo(output);
    }

    private static void Apply(string stage, ModPackage mod, ModOperation op)
    {
        string asset = op.Asset == null ? null : AssetPath(mod, mod.Assets[op.Asset]);
        if (op.Type == "script") { RunScript(stage, op, asset, mod.Assets[op.Asset].Sha256); return; }
        string file = SafePath(stage, op.Target);
        if (op.Type == "addFile" && op.ExpectedSha256 != "absent")
            throw new IOException("addFile must expect an absent file.");
        if (op.Type != "addFile" && op.ExpectedSha256 == "absent")
            throw new IOException(op.Type + " requires an existing file.");
        CheckHash(file, op.ExpectedSha256, "Input hash");
        switch (op.Type)
        {
            case "addFile": Copy(asset, file, false); break;
            case "replaceFile": Copy(asset, file, true); break;
            case "binaryPatch": PatchBytes(file, op); break;
            case "binaryDelta": ApplyBinaryDelta(file, asset, mod.Assets[op.Asset].Sha256, op); break;
            case "patchIni": PatchIni(file, op); break;
            case "archiveReplace":
                if (EaBigArchive.IsBig(file)) EaBigArchive.Replace(file, op.Entry, asset, op.ResultSha256, RelativePath);
                else ReplaceZipEntry(file, op.Entry, asset);
                break;
            default: throw new IOException("Unknown operation: " + op.Type);
        }
        CheckHash(SafePath(stage, op.Target), op.ResultSha256, "Output hash");
    }


    private static void ApplyBinaryDelta(string file, string asset, string assetSha, ModOperation op)
    {
        const ulong MaxOutput = 8UL * 1024 * 1024 * 1024;
        const uint MaxRuns = 1000000;
        string temp = file + "." + Guid.NewGuid().ToString("N") + ".tmp";
        bool created = false;
        try
        {
            using (var original = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (var delta = new FileStream(asset, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (var reader = new BinaryReader(delta, Encoding.ASCII, true))
            {
                CheckHash(file, op.ExpectedSha256, "Locked delta base hash");
                CheckHash(asset, assetSha, "Locked delta asset hash");
                if (Encoding.ASCII.GetString(reader.ReadBytes(8)) != "M05DLTA1")
                    throw new IOException("Invalid binary delta signature.");
                ulong outputLength = reader.ReadUInt64();
                uint count = reader.ReadUInt32();
                if (outputLength > MaxOutput || count > MaxRuns || count > outputLength ||
                    count > (ulong)(delta.Length - delta.Position) / 9)
                    throw new IOException("Binary delta exceeds its bounds.");
                using (var output = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    created = true;
                    var buffer = new byte[65536];
                    ulong remaining = outputLength;
                    for (uint i = 0; i < count; ++i)
                    {
                        byte kind = reader.ReadByte();
                        ulong run = reader.ReadUInt64();
                        if (run == 0 || run > remaining)
                            throw new IOException("Invalid binary delta run length.");
                        Stream input;
                        if (kind == 0)
                        {
                            ulong offset = reader.ReadUInt64();
                            if (offset > (ulong)original.Length || run > (ulong)original.Length - offset)
                                throw new IOException("Binary delta copies outside its original input.");
                            original.Position = (long)offset;
                            input = original;
                        }
                        else if (kind == 1)
                        {
                            if (run > (ulong)(delta.Length - delta.Position))
                                throw new IOException("Truncated binary delta literal.");
                            input = delta;
                        }
                        else throw new IOException("Unknown binary delta run type.");
                        remaining -= run;
                        while (run > 0)
                        {
                            int read = input.Read(buffer, 0, (int)Math.Min(run, (ulong)buffer.Length));
                            if (read == 0) throw new EndOfStreamException("Truncated binary delta run.");
                            output.Write(buffer, 0, read);
                            run -= (ulong)read;
                        }
                    }
                    if (remaining != 0 || delta.Position != delta.Length)
                        throw new IOException("Binary delta output length or trailing bytes do not match.");
                    output.Flush(true);
                }
            }
            CheckHash(temp, op.ResultSha256, "Binary delta result hash");
            CheckHash(file, op.ExpectedSha256, "Pre-replacement delta base hash");
            File.Replace(temp, file, null);
            created = false;
        }
        finally
        {
            if (created) File.Delete(temp);
        }
    }
    private static byte[] Hex(string value)
    {
        if (String.IsNullOrEmpty(value) || value.Length % 2 != 0 || !Regex.IsMatch(value, @"\A[0-9a-fA-F]+\z"))
            throw new IOException("Expected nonempty, even-length hexadecimal bytes.");
        var bytes = new byte[value.Length / 2];
        for (int i = 0; i < bytes.Length; i++) bytes[i] = Convert.ToByte(value.Substring(i * 2, 2), 16);
        return bytes;
    }

    private static void PatchBytes(string file, ModOperation op)
    {
        byte[] before = Hex(op.BeforeHex), after = Hex(op.AfterHex);
        if (op.Offset < 0 || before.Length != after.Length)
            throw new IOException("Binary patch needs a nonnegative offset and equal before/after lengths.");
        using (var stream = new FileStream(file, FileMode.Open, FileAccess.ReadWrite, FileShare.None))
        {
            if (op.Offset > stream.Length - before.Length)
                throw new IOException("Binary patch is outside the file.");
            stream.Position = op.Offset;
            foreach (byte value in before)
                if (stream.ReadByte() != value) throw new IOException("Original binary bytes don't match.");
            stream.Position = op.Offset;
            stream.Write(after, 0, after.Length);
        }
    }

    private static Encoding IniEncoding(byte[] bytes, out int preamble)
    {
        foreach (var encoding in new Encoding[] { new UTF32Encoding(true, true, true), new UTF32Encoding(false, true, true),
                  new UTF8Encoding(true, true), new UnicodeEncoding(true, true, true), new UnicodeEncoding(false, true, true) })
        {
            byte[] mark = encoding.GetPreamble();
            if (mark.Length <= bytes.Length && mark.SequenceEqual(bytes.Take(mark.Length)))
            {
                preamble = mark.Length;
                return encoding;
            }
        }
        preamble = 0;
        var utf8 = new UTF8Encoding(false, true);
        try { utf8.GetCharCount(bytes); return utf8; }
        catch (DecoderFallbackException) { return Encoding.GetEncoding(1252, EncoderFallback.ExceptionFallback, DecoderFallback.ExceptionFallback); }
    }

    private static void PatchIni(string file, ModOperation op)
    {
        if (op.Section == null || String.IsNullOrWhiteSpace(op.Key) || op.Key != op.Key.Trim() ||
            op.Section != op.Section.Trim() || op.Section.IndexOfAny(new[] {'[', ']', '\r', '\n', '\0'}) >= 0 ||
            op.Key.IndexOfAny(new[] {'=', '\r', '\n', '\0'}) >= 0 || ";#[".Contains(op.Key[0].ToString()) ||
            op.Value == null || op.Value.IndexOfAny(new[] {'\r', '\n', '\0'}) >= 0)
            throw new IOException("Invalid INI section, key or value.");
        byte[] bytes = File.ReadAllBytes(file);
        int mark;
        var encoding = IniEncoding(bytes, out mark);
        string text = encoding.GetString(bytes, mark, bytes.Length - mark);
        if (text.IndexOf('\0') >= 0) throw new IOException("INI format has embedded NUL bytes.");
        // Keep each line's existing delimiter and add lines using the first delimiter, or CRLF.
        var lines = Regex.Matches(text, @"[^\r\n]*(?:\r\n|\r|\n|$)").Cast<Match>()
            .Where(m => m.Length > 0).Select(m => m.Value).ToList();
        var eol = Regex.Match(text, @"\r\n|\r|\n");
        string newline = eol.Success ? eol.Value : "\r\n";
        bool endedWithNewline = text.EndsWith("\r", StringComparison.Ordinal) || text.EndsWith("\n", StringComparison.Ordinal);
        int start = op.Section.Length == 0 ? 0 : -1, end = lines.Count, sections = 0;
        for (int i = 0; i < lines.Count; i++)
        {
            var section = Regex.Match(lines[i].Trim(), @"^\[([^\]]+)\]\s*(?:[;#].*)?$");
            if (!section.Success) continue;
            if (start >= 0 && end == lines.Count) end = i;
            if (Paths.Equals(section.Groups[1].Value.Trim(), op.Section))
            {
                if (++sections > 1) throw new IOException("Ambiguous duplicate INI section: " + op.Section);
                start = i + 1;
            }
        }
        if (start < 0)
        {
            AppendIniLine(lines, "[" + op.Section + "]", newline, endedWithNewline);
            AppendIniLine(lines, op.Key + "=" + op.Value, newline, endedWithNewline);
        }
        else
        {
            int found = -1;
            for (int i = start; i < end; i++)
            {
                string line = lines[i].TrimStart();
                int equals = line.IndexOf('=');
                if (equals < 0 || line.StartsWith(";") || line.StartsWith("#") ||
                    !Paths.Equals(line.Substring(0, equals).Trim(), op.Key)) continue;
                if (found >= 0) throw new IOException("Ambiguous duplicate INI key: " + op.Key);
                found = i;
            }
            if (found >= 0)
            {
                string line = lines[found];
                int equals = line.IndexOf('=');
                string delimiter = line.Substring(line.TrimEnd('\r','\n').Length);
                // Preserve key spelling and its formatting; replace everything after '='.
                lines[found] = line.Substring(0, equals + 1) + op.Value + delimiter;
            }
            else if (end == lines.Count) AppendIniLine(lines, op.Key + "=" + op.Value, newline, endedWithNewline);
            else lines.Insert(end, op.Key + "=" + op.Value + newline);
        }
        byte[] result = encoding.GetBytes(String.Concat(lines));
        using (var stream = new FileStream(file, FileMode.Truncate))
        {
            stream.Write(bytes, 0, mark);
            stream.Write(result, 0, result.Length);
        }
    }

    private static void AppendIniLine(List<string> lines, string line, string newline, bool trailing)
    {
        if (lines.Count > 0 && !lines[lines.Count - 1].EndsWith("\r") && !lines[lines.Count - 1].EndsWith("\n"))
            lines[lines.Count - 1] += newline;
        lines.Add(line + (trailing ? newline : ""));
    }

    private static void ReplaceZipEntry(string file, string entryName, string asset)
    {
        string wanted = RelativePath(entryName);
        using (var stream = new FileStream(file, FileMode.Open, FileAccess.ReadWrite, FileShare.None))
        using (var zip = new ZipArchive(stream, ZipArchiveMode.Update))
        {
            var paths = new HashSet<string>(Paths);
            var files = new HashSet<string>(Paths);
            ZipArchiveEntry target = null;
            foreach (var item in zip.Entries)
            {
                bool directory = item.FullName.EndsWith("/") || item.FullName.EndsWith("\\");
                string path = RelativePath(directory ? item.FullName.Substring(0, item.FullName.Length - 1) : item.FullName);
                if (!paths.Add(path)) throw new IOException("Duplicate or colliding ZIP entry: " + path);
                if (directory) continue;
                files.Add(path);
                if (Paths.Equals(path, wanted)) target = item;
            }
            foreach (string path in paths)
                for (int slash = path.IndexOf('/'); slash >= 0; slash = path.IndexOf('/', slash + 1))
                    if (files.Contains(path.Substring(0, slash))) throw new IOException("ZIP file/directory collision: " + path);
            if (target == null) throw new IOException("Missing ZIP entry: " + entryName);
            using (var input = File.OpenRead(asset))
            using (var output = target.Open())
            {
                output.SetLength(0);
                input.CopyTo(output);
            }
        }
    }

    private static void RunScript(string stage, ModOperation operation, string asset, string scriptHash)
    {
        using (var identity = WindowsIdentity.GetCurrent())
            if (new WindowsPrincipal(identity).IsInRole(WindowsBuiltInRole.Administrator))
                throw new IOException("Custom mod installation scripts must not run elevated.");

        string scratch = Path.GetFullPath(Path.Combine(Path.GetTempPath(), "madden-mod-" + Guid.NewGuid().ToString("N")));
        string work = Path.Combine(scratch, "work");
        string script = SafePath(scratch, "Install.ps1");
        try
        {
            Copy(asset, script, false);
            CheckHash(script, scriptHash, "Copied script hash");
            Directory.CreateDirectory(work);
            var allowed = new HashSet<string>(Paths);
            var directories = new HashSet<string>(Paths);
            foreach (var target in operation.Targets)
            {
                string relative = RelativePath(target.Target);
                if (!allowed.Add(relative)) throw new IOException("Duplicate script target: " + relative);
                for (int slash = relative.IndexOf('/'); slash >= 0; slash = relative.IndexOf('/', slash + 1))
                    directories.Add(relative.Substring(0, slash));
                string input = SafePath(stage, relative);
                CheckHash(input, target.ExpectedSha256, "Script input " + relative);
                if (target.ExpectedSha256 != "absent") Copy(input, SafePath(work, relative), false);
            }

            var info = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe"),
                "-NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File \"" + script + "\"");
            info.WorkingDirectory = work;
            info.UseShellExecute = false;
            info.CreateNoWindow = true;
            info.EnvironmentVariables["MADDEN_MOD_STAGE"] = work;
            info.EnvironmentVariables["TEMP"] = work;
            info.EnvironmentVariables["TMP"] = work;
            using (var process = Process.Start(info))
            {
                if (!process.WaitForExit(120000))
                {
                    process.Kill();
                    process.WaitForExit();
                    throw new IOException("Custom install script timed out.");
                }
                if (process.ExitCode != 0) throw new IOException("Custom install script exited with code " + process.ExitCode + ".");
            }

            // Validate every result before copying even one target back to staging.
            CheckPathNode(scratch, true);
            foreach (string child in Directory.EnumerateFileSystemEntries(scratch))
                if (!Paths.Equals(child, script) && !Paths.Equals(child, work))
                    throw new IOException("Undeclared script work artifact: " + Path.GetFileName(child));
            CheckHash(script, scriptHash, "Script hash after execution");
            CheckPathNode(work, true);
            CheckScriptTree(work, "", allowed, directories);
            foreach (var target in operation.Targets)
                CheckHash(SafePath(work, target.Target), target.ResultSha256, "Script output " + target.Target);
            foreach (var target in operation.Targets)
            {
                string input = SafePath(work, target.Target);
                string output = SafePath(stage, target.Target);
                CheckHash(output, target.ExpectedSha256, "Script destination " + target.Target);
                if (target.ResultSha256 == "absent")
                {
                    if (target.ExpectedSha256 != "absent") File.Delete(output);
                }
                else Copy(input, output, target.ExpectedSha256 != "absent");
                CheckHash(SafePath(stage, target.Target), target.ResultSha256, "Applied script output " + target.Target);
            }
        }
        finally
        {
            if (Directory.Exists(scratch))
            {
                try { DeleteScratch(scratch); }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
        }
    }

    private static void CheckScriptTree(string current, string relative, HashSet<string> allowed, HashSet<string> directories)
    {
        foreach (var path in Directory.EnumerateFileSystemEntries(current))
        {
            var name = RelativePath(relative + Path.GetFileName(path));
            var flags = File.GetAttributes(path);
            if ((flags & FileAttributes.ReparsePoint) != 0)
                throw new IOException("Script wrote a reparse point: " + name);
            if ((flags & FileAttributes.Directory) != 0)
            {
                if (!directories.Contains(name)) throw new IOException("Undeclared script directory: " + name);
                CheckScriptTree(path, name + "/", allowed, directories);
            }
            else if (!allowed.Contains(name)) throw new IOException("Undeclared script output: " + name);
        }
    }

    private static void DeleteScratch(string current)
    {
        var flags = File.GetAttributes(current);
        bool directory = (flags & FileAttributes.Directory) != 0;
        if (!directory) { File.Delete(current); return; }
        if ((flags & FileAttributes.ReparsePoint) == 0)
            foreach (string child in Directory.EnumerateFileSystemEntries(current)) DeleteScratch(child);
        Directory.Delete(current, false);
    }
}
