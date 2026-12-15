using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;

public enum InstallProfile { VanillaPortable, CoreOnly, Full, Custom }

public sealed class ModDependency {
    public string Id, Version;
    internal Func<System.Version, bool> Matches;
}

public sealed class ModAsset {
    public string Id, Path, Sha256;
}

public sealed class ModScriptTarget {
    public string Target, ExpectedSha256, ResultSha256;
}

public sealed class ModOperation {
    public string Type, Target, ExpectedSha256, ResultSha256, Asset, Entry, Section, Key, Value, BeforeHex, AfterHex;
    public long Offset;
    public List<ModScriptTarget> Targets = new List<ModScriptTarget>();
}

public sealed class ModPackage {
    public string Id, Name, Version, Category, Root, FirstLaunchTarget;
    public int Order;
    public List<ModDependency> Dependencies = new List<ModDependency>();
    public List<ModDependency> Conflicts = new List<ModDependency>();
    public Dictionary<string, ModAsset> Assets = new Dictionary<string, ModAsset>(StringComparer.Ordinal);
    public List<ModOperation> Operations = new List<ModOperation>();
}

public static class ModPlanner {
    const int MaxManifestBytes = 4 * 1024 * 1024;
    static readonly Regex IdPattern = new Regex(@"\A[a-z0-9]+(?:[.-][a-z0-9]+)*\z", RegexOptions.CultureInvariant);
    static readonly Regex VersionPattern = new Regex(@"\A(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\z");
    static readonly Regex HashPattern = new Regex(@"\A[0-9a-fA-F]{64}\z");
    static readonly Regex HexPattern = new Regex(@"\A(?:[0-9a-fA-F]{2})+\z");
    static readonly Regex WindowsDevice = new Regex(@"\A(?:CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³]|CONIN\$|CONOUT\$)\z", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

    public static string ValidateRelativePath(string path) {
        if (String.IsNullOrEmpty(path)) throw Error("Path must be a nonempty slash-relative file path.");
        foreach (var segment in path.Split('/')) {
            if (segment.Length == 0 || segment.Length > 255 || segment.EndsWith(".", StringComparison.Ordinal) ||
                segment.EndsWith(" ", StringComparison.Ordinal) || segment.IndexOfAny(new[] { '\\', ':', '*', '?', '"', '<', '>', '|' }) >= 0 ||
                segment.Any(Char.IsControl) || WindowsDevice.IsMatch(segment.Split('.')[0].TrimEnd(' ')))
                throw Error("Invalid Windows-relative file path: " + path);
        }
        return path;
    }

    public static List<ModPackage> Discover(string root) {
        // A missing package folder intentionally means no installed packages.
        var packages = new List<ModPackage>();
        if (!Directory.Exists(root)) return packages;
        RejectReparse(root);
        var ids = new HashSet<string>(StringComparer.Ordinal);
        var serializer = new JavaScriptSerializer { MaxJsonLength = MaxManifestBytes, RecursionLimit = 32 };
        foreach (var folder in Directory.EnumerateDirectories(root).OrderBy(p => p, StringComparer.OrdinalIgnoreCase)) {
            string file = Path.Combine(folder, "mod.json");
            if ((File.GetAttributes(folder) & FileAttributes.ReparsePoint) != 0) {
                if (File.Exists(file)) throw Error("Linked package directory is not allowed: " + folder);
                continue;
            }
            if (!File.Exists(file)) continue;
            RejectReparse(file);
            try {
                if (new FileInfo(file).Length > MaxManifestBytes) throw Error("Manifest exceeds 4 MiB.");
                var package = Parse(Obj(serializer.DeserializeObject(File.ReadAllText(file, new UTF8Encoding(false, true))), "manifest"), folder);
                if (!ids.Add(package.Id)) throw Error("Duplicate mod ID: " + package.Id + ". Only one version per ID may be present.");
                packages.Add(package);
            } catch (Exception ex) {
                if (!(ex is ArgumentException || ex is InvalidOperationException || ex is InvalidDataException || ex is IOException || ex is UnauthorizedAccessException)) throw;
                throw new InvalidDataException(file + ": " + ex.Message, ex);
            }
        }
        return packages;
    }

    static void RejectReparse(string path) {
        if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
            throw Error("Symbolic links and junctions are not allowed in mod discovery: " + path);
    }

    static ModPackage Parse(Dictionary<string, object> row, string root) {
        Keys(row, "schemaVersion", "id", "name", "version", "category", "order", "dependencies", "conflicts", "assets", "operations", "firstLaunch");
        if (Integer(row, "schemaVersion") != 1) throw Error("Only schemaVersion 1 is supported.");
        var mod = new ModPackage {
            Id = Id(Str(row, "id")), Name = Str(row, "name"), Version = Str(row, "version"),
            Category = Str(row, "category"), Root = root,
            Order = row.ContainsKey("order") ? IntOrder(row) : 0,
            Dependencies = Relationships(row, "dependencies"), Conflicts = Relationships(row, "conflicts")
        };
        ParseVersion(mod.Version);
        if (mod.Category != "Core" && mod.Category != "Standard") throw Error("category must be Core or Standard.");
        var paths = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var element in Rows(row, "assets", false)) {
            var assetRow = Obj(element, "asset");
            Keys(assetRow, "id", "path", "sha256");
            var asset = new ModAsset { Id = Id(Str(assetRow, "id")), Path = Rel(assetRow, "path"), Sha256 = Hash(assetRow, "sha256", false) };
            if (mod.Assets.ContainsKey(asset.Id)) throw Error("Duplicate asset ID: " + asset.Id);
            if (!paths.Add(asset.Path)) throw Error("Duplicate asset path: " + asset.Path);
            mod.Assets.Add(asset.Id, asset);
        }
        foreach (var element in Rows(row, "operations", true)) mod.Operations.Add(Operation(Obj(element, "operation"), mod));
        if (mod.Operations.Count == 0) throw Error("A mod must declare at least one operation.");
        mod.FirstLaunchTarget = FirstLaunch(row, mod);
        return mod;
    }

    static string FirstLaunch(Dictionary<string, object> row, ModPackage mod) {
        object value;
        if (!row.TryGetValue("firstLaunch", out value)) return null;
        var launch = Obj(value, "firstLaunch");
        Keys(launch, "target");
        var target = Rel(launch, "target");
        if (!target.EndsWith(".exe", StringComparison.OrdinalIgnoreCase))
            throw Error("firstLaunch.target must be an .exe file.");
        var firstPart = target.Split('/')[0];
        if (new[] { "Play.exe", "MaddenNext27.exe", "patch.exe", "mainapp.exe" }.Contains(firstPart, StringComparer.OrdinalIgnoreCase))
            throw Error("firstLaunch.target cannot use a reserved game or launcher executable: " + target);

        // Resolve the final writer just as Windows resolves names, then require the
        // manifest to spell the path exactly and source the executable from an asset.
        for (int i = mod.Operations.Count - 1; i >= 0; --i) {
            var op = mod.Operations[i];
            if (op.Type == "script") {
                if (op.Targets.Any(t => String.Equals(t.Target, target, StringComparison.OrdinalIgnoreCase))) break;
            } else if (String.Equals(op.Target, target, StringComparison.OrdinalIgnoreCase)) {
                if (op.Target == target && (op.Type == "addFile" || op.Type == "replaceFile") &&
                    !String.Equals(op.ResultSha256, "absent", StringComparison.Ordinal))
                    return target;
                break;
            }
        }
        throw Error("firstLaunch.target must match this mod's final addFile or replaceFile operation: " + target);
    }
    static List<ModDependency> Relationships(Dictionary<string, object> row, string name) {
        var result = new List<ModDependency>();
        var ids = new HashSet<string>(StringComparer.Ordinal);
        foreach (var entry in Rows(row, name, false)) {
            var relation = Obj(entry, name + " entry");
            Keys(relation, "id", "version");
            var v = Str(relation, "version");
            var id = Id(Str(relation, "id"));
            if (!ids.Add(id)) throw Error("Duplicate " + name + " ID: " + id);
            result.Add(new ModDependency { Id = id, Version = v, Matches = Constraint(v) });
        }
        return result;
    }

    static System.Version ParseVersion(string version) {
        System.Version value;
        if (!VersionPattern.IsMatch(version) || !System.Version.TryParse(version, out value))
            throw Error("Invalid version '" + version + "'. Use numeric x.y.z.");
        return value;
    }

    static Func<System.Version, bool> Constraint(string value) {
        if (value == "*") return v => true;
        if (VersionPattern.IsMatch(value)) {
            var exact = ParseVersion(value);
            return v => v == exact;
        }
        var rules = new List<Func<System.Version, bool>>();
        foreach (var item in value.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries)) {
            var match = Regex.Match(item, @"\A(>=|<=|>|<|=)([0-9.]+)\z");
            if (!match.Success) throw Error("Invalid version constraint: " + value);
            var limit = ParseVersion(match.Groups[2].Value);
            switch (match.Groups[1].Value) {
                case ">=": rules.Add(v => v.CompareTo(limit) >= 0); break;
                case "<=": rules.Add(v => v.CompareTo(limit) <= 0); break;
                case ">": rules.Add(v => v.CompareTo(limit) > 0); break;
                case "<": rules.Add(v => v.CompareTo(limit) < 0); break;
                default: rules.Add(v => v == limit); break;
            }
        }
        if (rules.Count == 0) throw Error("Missing version constraint.");
        return v => rules.All(rule => rule(v));
    }

    static ModOperation Operation(Dictionary<string, object> row, ModPackage mod) {
        var op = new ModOperation { Type = Str(row, "type") };
        if (op.Type == "script") {
            Keys(row, "type", "asset", "targets");
            op.Asset = AssetId(row, mod);
            var paths = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var element in Rows(row, "targets", true)) {
                var target = Obj(element, "script target");
                Keys(target, "target", "expectedSha256", "resultSha256");
                var entry = new ModScriptTarget { Target = Rel(target, "target"), ExpectedSha256 = Hash(target, "expectedSha256", true), ResultSha256 = Hash(target, "resultSha256", true) };
                if (entry.ExpectedSha256 == "absent" && entry.ResultSha256 == "absent") throw Error("A script target cannot be absent both before and after: " + entry.Target);
                if (!paths.Add(entry.Target)) throw Error("Duplicate script target: " + entry.Target);
                op.Targets.Add(entry);
            }
            if (op.Targets.Count == 0) throw Error("A script must declare at least one target.");
            return op;
        }
        var common = new[] { "type", "target", "expectedSha256", "resultSha256" };
        op.Target = Rel(row, "target");
        op.ExpectedSha256 = Hash(row, "expectedSha256", op.Type == "addFile");
        op.ResultSha256 = Hash(row, "resultSha256", false);
        switch (op.Type) {
            case "addFile":
            case "replaceFile":
                Keys(row, common.Concat(new[] { "asset" }).ToArray());
                op.Asset = AssetId(row, mod);
                if (op.Type == "addFile" && op.ExpectedSha256 != "absent") throw Error("addFile must declare expectedSha256 'absent'.");
                if (op.ResultSha256 != mod.Assets[op.Asset].Sha256) throw Error(op.Type + " resultSha256 must equal its asset SHA-256.");
                break;
            case "binaryDelta":
                Keys(row, common.Concat(new[] { "asset" }).ToArray());
                op.Asset = AssetId(row, mod);
                break;
            case "binaryPatch":
                Keys(row, common.Concat(new[] { "offset", "beforeHex", "afterHex" }).ToArray());
                op.Offset = Integer(row, "offset");
                op.BeforeHex = Str(row, "beforeHex");
                op.AfterHex = Str(row, "afterHex");
                if (op.Offset < 0 || !HexPattern.IsMatch(op.BeforeHex) || op.BeforeHex.Length != op.AfterHex.Length || !HexPattern.IsMatch(op.AfterHex) ||
                    op.Offset > long.MaxValue - op.BeforeHex.Length / 2)
                    throw Error("binaryPatch requires a nonnegative byte offset and equal-length beforeHex and afterHex.");
                break;
            case "patchIni":
                Keys(row, common.Concat(new[] { "section", "key", "value" }).ToArray());
                op.Section = Str(row, "section", true);
                op.Key = Str(row, "key");
                op.Value = Str(row, "value", true);
                if (op.Section.Any(Char.IsControl) || op.Section.IndexOfAny(new[] { '[', ']' }) >= 0 ||
                    op.Key.Any(Char.IsControl) || op.Key.IndexOf('=') >= 0 || op.Key[0] == ';' || op.Key[0] == '#' || op.Key[0] == '[' ||
                    op.Key != op.Key.Trim() || op.Value.IndexOfAny(new[] { '\r', '\n', '\0' }) >= 0)
                    throw Error("Invalid INI section, key, or value.");
                break;
            case "archiveReplace":
                Keys(row, common.Concat(new[] { "entry", "asset" }).ToArray());
                op.Entry = Rel(row, "entry");
                op.Asset = AssetId(row, mod);
                break;
            default:
                throw Error("Unknown operation: " + op.Type);
        }
        return op;
    }

    static string AssetId(Dictionary<string, object> row, ModPackage mod) {
        var id = Id(Str(row, "asset"));
        if (!mod.Assets.ContainsKey(id)) throw Error("Unknown asset ID: " + id);
        return id;
    }

    public static List<ModPackage> Resolve(List<ModPackage> packages, InstallProfile profile, IEnumerable<string> selectedIds) {
        var byId = new Dictionary<string, ModPackage>(StringComparer.Ordinal);
        var versions = new Dictionary<string, System.Version>(StringComparer.Ordinal);
        foreach (var mod in packages) {
            if (byId.ContainsKey(mod.Id)) throw Error("Duplicate mod ID: " + mod.Id);
            byId.Add(mod.Id, mod);
            versions.Add(mod.Id, ParseVersion(mod.Version));
        }
        IEnumerable<string> desired;
        switch (profile) {
            case InstallProfile.VanillaPortable: desired = Enumerable.Empty<string>(); break;
            case InstallProfile.CoreOnly: desired = packages.Where(m => m.Category == "Core").Select(m => m.Id); break;
            case InstallProfile.Full: desired = byId.Keys; break;
            case InstallProfile.Custom: desired = selectedIds ?? Enumerable.Empty<string>(); break;
            default: throw Error("Unknown install profile: " + profile);
        }
        // Traverse iteratively so long dependency chains do not overflow the stack.
        var pending = new Queue<string>(desired.Distinct(StringComparer.Ordinal).OrderBy(id => id, StringComparer.Ordinal));
        var selected = new HashSet<string>(StringComparer.Ordinal);
        while (pending.Count != 0) {
            var id = pending.Dequeue();
            ModPackage mod;
            if (String.IsNullOrEmpty(id) || !byId.TryGetValue(id, out mod)) throw Error("Unknown selected mod: " + id);
            if (!selected.Add(id)) continue;
            foreach (var dep in mod.Dependencies) {
                ModPackage prerequisite;
                if (!byId.TryGetValue(dep.Id, out prerequisite))
                    throw Error(id + " requires missing mod " + dep.Id + " (" + dep.Version + ").");
                if (profile == InstallProfile.CoreOnly && prerequisite.Category != "Core")
                    throw Error(id + " requires Standard mod " + dep.Id + ", excluded by Core Only.");
                if (!(dep.Matches ?? Constraint(dep.Version))(versions[dep.Id]))
                    throw Error(id + " needs " + dep.Id + " " + dep.Version + ", but found " + prerequisite.Version + ".");
                pending.Enqueue(dep.Id);
            }
        }

        var orderedIds = selected.OrderBy(id => id, StringComparer.Ordinal).ToList();
        var needs = new Dictionary<string, int>(StringComparer.Ordinal);
        var dependents = new Dictionary<string, List<string>>(StringComparer.Ordinal);
        foreach (var id in orderedIds) {
            var mod = byId[id];
            needs.Add(id, mod.Dependencies.Count);
            foreach (var dep in mod.Dependencies) {
                List<string> list;
                if (!dependents.TryGetValue(dep.Id, out list)) {
                    list = new List<string>();
                    dependents.Add(dep.Id, list);
                }
                list.Add(id);
            }
            foreach (var conflict in mod.Conflicts) {
                if (selected.Contains(conflict.Id) && (conflict.Matches ?? Constraint(conflict.Version))(versions[conflict.Id]))
                    throw Error(id + " conflicts with " + conflict.Id + " " + byId[conflict.Id].Version + " (constraint " + conflict.Version + ").");
            }
        }
        var ready = new SortedSet<string>(Comparer<string>.Create((a, b) => {
            var comparison = byId[a].Order.CompareTo(byId[b].Order);
            return comparison != 0 ? comparison : StringComparer.Ordinal.Compare(a, b);
        }));
        foreach (var id in orderedIds) if (needs[id] == 0) ready.Add(id);
        var result = new List<ModPackage>();
        while (ready.Count != 0) {
            var id = ready.Min;
            ready.Remove(id);
            result.Add(byId[id]);
            List<string> list;
            if (dependents.TryGetValue(id, out list))
                foreach (var dependent in list) if (--needs[dependent] == 0) ready.Add(dependent);
        }
        if (result.Count != selected.Count) {
            // Each blocked node has a blocked dependency. Follow those edges until one repeats.
            var trail = new List<string>();
            var indices = new Dictionary<string, int>(StringComparer.Ordinal);
            string at = orderedIds.First(id => needs[id] > 0);
            int start;
            while (!indices.TryGetValue(at, out start)) {
                indices.Add(at, trail.Count);
                trail.Add(at);
                at = byId[at].Dependencies.First(dep => needs[dep.Id] > 0).Id;
            }
            throw Error("Dependency cycle: " + String.Join(" -> ", trail.Skip(start).Concat(new[] { at })) + ".");
        }
        ValidateTargets(result);
        return result;
    }

    static void ValidateTargets(List<ModPackage> selected) {
        var owners = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var mod in selected) {
            var last = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (var op in mod.Operations) {
                if (op.Type == "script") {
                    foreach (var target in op.Targets)
                        RegisterTarget(mod.Id, target.Target, target.ExpectedSha256, target.ResultSha256, owners, last);
                } else RegisterTarget(mod.Id, op.Target, op.ExpectedSha256, op.ResultSha256, owners, last);
            }
        }
        foreach (var file in owners.Keys) {
            for (var i = file.IndexOf('/'); i >= 0; i = file.IndexOf('/', i + 1)) {
                var parent = file.Substring(0, i);
                if (owners.ContainsKey(parent)) throw Error("File/directory overlap: " + parent + " and " + file + ".");
            }
        }
    }

    static void RegisterTarget(string id, string target, string expected, string result, Dictionary<string, string> owners, Dictionary<string, string> previous) {
        string owner, last;
        if (owners.TryGetValue(target, out owner) && owner != id)
            throw Error("Overlapping modifications: " + owner + " and " + id + " both target " + target + ".");
        if (previous.TryGetValue(target, out last) && !String.Equals(last, expected, StringComparison.OrdinalIgnoreCase))
            throw Error(id + " operations on " + target + " do not form a matching result/precondition hash chain.");
        owners[target] = id;
        previous[target] = result;
    }

    static InvalidDataException Error(string message) { return new InvalidDataException(message); }
    static string Id(string value) {
        if (value.Length > 128 || !IdPattern.IsMatch(value))
            throw Error("Invalid ID '" + value + "'. Use lowercase letters and digits separated by dots or hyphens.");
        return value;
    }
    static string Hash(Dictionary<string, object> row, string name, bool absentAllowed) {
        var hash = Str(row, name);
        if (absentAllowed && hash == "absent") return hash;
        if (!HashPattern.IsMatch(hash)) throw Error(name + " must be a SHA-256 hash (64 hexadecimal characters)" + (absentAllowed ? " or 'absent'." : "."));
        return hash.ToUpperInvariant();
    }
    static string Rel(Dictionary<string, object> row, string name) { return ValidateRelativePath(Str(row, name)); }
    static int IntOrder(Dictionary<string, object> row) {
        var value = Integer(row, "order");
        if (value > int.MaxValue || value < int.MinValue) throw Error("order must fit a signed 32-bit integer.");
        return (int)value;
    }
    static long Integer(Dictionary<string, object> row, string name) {
        object value;
        if (row.TryGetValue(name, out value)) {
            if (value is int) return (int)value;
            if (value is long) return (long)value;
        }
        throw Error(name + " must be an integer.");
    }
    static string Str(Dictionary<string, object> row, string name, bool allowEmpty = false) {
        object value;
        if (!row.TryGetValue(name, out value) || !(value is string) || (!allowEmpty && String.IsNullOrWhiteSpace((string)value)))
            throw Error(name + " must be " + (allowEmpty ? "a string." : "a nonempty string."));
        return (string)value;
    }
    static IEnumerable<object> Rows(Dictionary<string, object> row, string name, bool required) {
        object value;
        if (!row.TryGetValue(name, out value) && !required) return Enumerable.Empty<object>();
        if (!(value is object[])) throw Error(name + " must be an array.");
        return (object[])value;
    }
    static Dictionary<string, object> Obj(object value, string name) {
        var map = value as Dictionary<string, object>;
        if (map == null) throw Error(name + " must be an object.");
        return map;
    }
    static void Keys(Dictionary<string, object> row, params string[] allowed) {
        foreach (var name in row.Keys) if (!allowed.Contains(name, StringComparer.Ordinal)) throw Error("Unknown property '" + name + "'.");
    }
}