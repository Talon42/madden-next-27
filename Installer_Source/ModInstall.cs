using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;

public sealed class PreparedMods {
    public InstallProfile Profile;
    public List<ModPackage> Packages;
    public HashSet<string> TrustedScripts;
    internal Dictionary<string,string> ManifestHashes;
}
public sealed class ModFileRecord {
    public string path,sha256,owner;
}
public sealed class ModAssetRecord {
    public string id,path,sha256;
}
public sealed class ModPackageRecord {
    public string id,version,category,manifestSha256;
    public List<ModAssetRecord> assets;
}
public sealed class FirstLaunchRecord {
    public string modId,version,target,sha256;
}
public sealed class PortableBuild {
    public int schemaVersion;
    public string recordKind,installerVersion,profile,baselinePatchedMainappSha256;
    public string[] retailMediaSha256;
    public List<ModPackageRecord> mods;
    public List<ModFileRecord> baselineComponents,files;
    public List<FirstLaunchRecord> firstLaunch;
}

public static class ModInstall {
    public const string ReceiptName="madden05-build.json";
    public const string Version="1.0.0";
    internal const string PatchedEngine="D809321038AEFA0E0CEBA439475820293F5DC17A5096A52D4F0E5DD4F133CFEB";
    static readonly HashSet<string> Reserved=new HashSet<string>(StringComparer.OrdinalIgnoreCase) {
        Setup.LauncherName,"Play.exe","patch.exe","version.dll","version.json","setup-error.txt",ReceiptName
    };
    static JavaScriptSerializer Json(){
        return new JavaScriptSerializer { MaxJsonLength=32*1024*1024,RecursionLimit=64 };
    }
    public static string DefaultCatalog(){
        return Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"Mods");
    }
    public static string[] ParseList(string value){
        return (value??"").Split(new[]{',',';'},StringSplitOptions.RemoveEmptyEntries).Select(x=>x.Trim())
            .Where(x=>x.Length>0).Distinct(StringComparer.OrdinalIgnoreCase).ToArray();
    }
    static IEnumerable<ModFileRecord> Affected(ModPackage p,ModOperation op){
        if(op.Type=="script"){
            foreach(var item in op.Targets)yield return new ModFileRecord {path=item.Target,sha256=item.ResultSha256,owner=p.Id};
        }else yield return new ModFileRecord {path=op.Target,sha256=op.ResultSha256,owner=p.Id};
    }
    static void CheckWritable(string rel){
        string path=ModPlanner.ValidateRelativePath(rel);
        if(Reserved.Contains(path) || Reserved.Contains(path.Split('/')[0]) || path.StartsWith(".madden05-firstlaunch-",StringComparison.OrdinalIgnoreCase))
            throw new IOException("A mod cannot modify the portable baseline component "+rel+".");
    }
    public static PreparedMods Prepare(string catalog,InstallProfile profile,IEnumerable<string> selected,
                                      IEnumerable<string> trustedScripts,bool applying){
        var wanted=new HashSet<string>(selected??new string[0],StringComparer.OrdinalIgnoreCase);
        if(wanted.Count>0 && profile!=InstallProfile.Custom)throw new IOException("Choose Custom to select individual mod IDs.");
        List<ModPackage> packages;
        if(profile==InstallProfile.VanillaPortable)packages=new List<ModPackage>();
        else{
            if(!Directory.Exists(catalog))throw new IOException("Mod catalog not found: "+catalog);
            packages=ModPlanner.Resolve(ModPlanner.Discover(catalog),profile,wanted);
        }
        var trust=new HashSet<string>(trustedScripts??new string[0],StringComparer.Ordinal);
        foreach(string id in trust)
            if(!packages.Any(x=>String.Equals(x.Id,id,StringComparison.Ordinal)&&x.Operations.Any(o=>o.Type=="script")))
                throw new IOException("Trusted script ID is not a script in this selected plan: "+id+".");
        var docs=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
        foreach(var p in packages){
            foreach(var op in p.Operations){
                foreach(var f in Affected(p,op))CheckWritable(f.path);
                if(applying && op.Type=="script" && !trust.Contains(p.Id))
                    throw new IOException("Script approval required for "+p.Id+". Read the script, then explicitly trust this mod ID.");
            }
            docs.Add(p.Id,ModOperations.HashFile(ModOperations.SafePath(p.Root,"mod.json")));
        }
        ModOperations.VerifyAssets(packages);
        return new PreparedMods {Profile=profile,Packages=packages,TrustedScripts=trust,ManifestHashes=docs};
    }
    public static void CheckFrozen(PreparedMods plan){
        foreach(var p in plan.Packages){
            string current=ModOperations.HashFile(ModOperations.SafePath(p.Root,"mod.json"));
            if(!String.Equals(current,plan.ManifestHashes[p.Id],StringComparison.OrdinalIgnoreCase))
                throw new IOException("Manifest changed after planning: "+p.Id+". Review a new plan.");
        }
        ModOperations.VerifyAssets(plan.Packages);
    }
    public static string Describe(PreparedMods plan,bool baselineChecked){
        var s=new StringBuilder();
        s.AppendLine("Profile: "+plan.Profile);
        s.AppendLine("Baseline: US retail discs, official Patch 6, "+Setup.LauncherName+", and unchanged portable loader/configuration.");
        s.AppendLine(plan.Packages.Count+" mods in resolved order; payload checksums verified.");
        s.AppendLine(baselineChecked?"Existing baseline file preconditions checked.":"Initial game-file preconditions will be checked after applying Patch 6. No destination was changed.");
        int n=0;
        foreach(var p in plan.Packages){
            s.AppendLine().AppendLine((++n)+". "+p.Id+" "+p.Version+" ("+p.Category+")");
            if(!String.IsNullOrEmpty(p.FirstLaunchTarget))s.AppendLine("   first-launch tool (user confirmation): "+p.FirstLaunchTarget);
            foreach(var op in p.Operations){
                if(op.Type=="script")s.AppendLine("   trusted local script: "+(plan.TrustedScripts.Contains(p.Id)?"explicitly approved":"approval required"));
                foreach(var f in Affected(p,op)){
                    string expected=op.Type=="script" ? op.Targets.First(t=>t.Target==f.path).ExpectedSha256 : op.ExpectedSha256;
                    s.AppendLine("   "+op.Type+" "+f.path+"  "+expected+" -> "+f.sha256);
                }
            }
        }
        return s.ToString();
    }
    public static PortableBuild Record(PreparedMods plan){
        var files=new Dictionary<string,ModFileRecord>(StringComparer.OrdinalIgnoreCase);
        foreach(var p in plan.Packages)foreach(var op in p.Operations)foreach(var f in Affected(p,op))files[f.path]=f;
        return new PortableBuild {
            schemaVersion=1, recordKind="plan",installerVersion=Version, profile=plan.Profile.ToString(),
            baselinePatchedMainappSha256=PatchedEngine,retailMediaSha256=Setup.MediaFingerprints(),baselineComponents=Setup.PortableFingerprints(),
            mods=plan.Packages.Select(p=>new ModPackageRecord{
                id=p.Id, version=p.Version, category=p.Category,manifestSha256=plan.ManifestHashes[p.Id],
                assets=p.Assets.Values.OrderBy(x=>x.Id,StringComparer.Ordinal).Select(x=>new ModAssetRecord{
                    id=x.Id,path=x.Path,sha256=x.Sha256}).ToList()}).ToList(),
            files=files.Values.OrderBy(x=>x.path,StringComparer.OrdinalIgnoreCase).ToList(),
            firstLaunch=plan.Packages.Where(x=>!String.IsNullOrEmpty(x.FirstLaunchTarget)).Select(x=>new FirstLaunchRecord {
                modId=x.Id,version=x.Version,target=x.FirstLaunchTarget,sha256=files[x.FirstLaunchTarget].sha256
            }).ToList()
        };
    }
    public static void WriteJson(string path,PortableBuild build){
        using(var stream=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None))
        using(var writer=new StreamWriter(stream,new UTF8Encoding(false)))writer.WriteLine(Json().Serialize(build));
    }
    public static PortableBuild Load(string path){
        if(new FileInfo(path).Length>32*1024*1024)throw new IOException("Build record is too large.");
        PortableBuild b=Json().Deserialize<PortableBuild>(File.ReadAllText(path));
        if(b==null||b.schemaVersion!=1||b.files==null||b.mods==null||
           !String.Equals(b.baselinePatchedMainappSha256,PatchedEngine,StringComparison.OrdinalIgnoreCase))
            throw new IOException("Not a supported Patch 6 build record.");
        return b;
    }
    public static void InstallMods(string target,PreparedMods plan,Action<string,int> progress){
        CheckFrozen(plan);
        ModOperations.VerifyBaselineTargets(target,plan.Packages);
        ModOperations.ApplyAll(target,plan.Packages,plan.TrustedScripts,progress);
        var record=Record(plan);
        record.recordKind="installation";
        VerifyBaseline(target,record);
        VerifyOutputs(target,record);
        WriteJson(Path.Combine(target,ReceiptName),record);
    }
    static void CheckHash(string root,string path,string expected){
        if(!String.Equals(ModOperations.HashFile(ModOperations.SafePath(root,path)),expected,StringComparison.OrdinalIgnoreCase))
            throw new IOException("Installed file differs from its recorded SHA-256: "+path+".");
    }
    public static void VerifyOutputs(string root,PortableBuild record){
        foreach(var f in record.files)CheckHash(root,f.path,f.sha256);
    }
    static void VerifyBaseline(string root,PortableBuild b){
        var names=new HashSet<string>(new[]{Setup.LauncherName,"version.dll","version.json"},StringComparer.OrdinalIgnoreCase);
        if(b.recordKind!="installation"||b.baselineComponents==null||b.baselineComponents.Count!=names.Count)
            throw new IOException("Not a completed install record with all portable components.");
        foreach(var f in b.baselineComponents){
            if(!names.Remove(String.Equals(f.path,"Play.exe",StringComparison.OrdinalIgnoreCase)?Setup.LauncherName:f.path))throw new IOException("Unexpected portable component in the record: "+f.path+".");
            CheckHash(root,f.path,f.sha256);
        }
    }
    public static void VerifyInstall(string root){
        PortableBuild b=Load(ModOperations.SafePath(root,ReceiptName));
        VerifyBaseline(root,b);
        if(!b.files.Any(x=>String.Equals(x.path,"mainapp.exe",StringComparison.OrdinalIgnoreCase)))
            CheckHash(root,"mainapp.exe",PatchedEngine);
        VerifyOutputs(root,b);
    }
    public static void StageCatalog(string source,string destination){
        var packages=ModPlanner.Discover(source);
        ModOperations.VerifyAssets(packages);
        if(Directory.Exists(destination)||File.Exists(destination))throw new IOException("Choose a new catalog staging directory.");
        Directory.CreateDirectory(destination);
        foreach(var p in packages){
            string dest=ModOperations.SafePath(destination,p.Id);
            Directory.CreateDirectory(dest);
            File.Copy(ModOperations.SafePath(p.Root,"mod.json"),Path.Combine(dest,"mod.json"),false);
            foreach(var a in p.Assets.Values){
                string output=ModOperations.SafePath(dest,a.Path);
                Directory.CreateDirectory(Path.GetDirectoryName(output));
                File.Copy(ModOperations.SafePath(p.Root,a.Path),output,false);
                CheckHash(dest,a.Path,a.Sha256);
            }
        }
    }
}
