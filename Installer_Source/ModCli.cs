using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

public static class ModCli {
    public static int Main(string[] args){
        try{
            if(args.Length==0 || args[0]=="--help" || args[0]=="help") { Help();return 0; }
            var opts=Read(args);
            string verb=args[0].ToLowerInvariant();
            string catalog=Get(opts,"mods",ModInstall.DefaultCatalog());
            if(verb=="bundle"){
                Keys(opts,"mods","dest");BundledCatalog.Build(catalog,Required(opts,"dest"));
                Console.WriteLine("Verified catalog bundled, using only manifest-declared payloads.");
                return 0;
            }
            if(verb=="verify-bundle"){
                Keys(opts,"setup");
                var assembly=System.Reflection.Assembly.LoadFile(Required(opts,"setup"));
                var version=Setup.ReleaseVersion(assembly);
                Setup.VerifyEmbeddedPatch(assembly);
                BundledCatalog.Verify(assembly);
                Console.WriteLine("Installer v"+version+": embedded official Patch 6, catalog and all mod asset checksums verified.");
                return 0;
            }
            if(verb=="verify"){
                Keys(opts,"dest");ModInstall.VerifyInstall(Required(opts,"dest"));
                Console.WriteLine("Portable baseline components and all recorded mod outputs verified.");
                return 0;
            }
            if(verb=="catalog"){
                Keys(opts,"mods","dest");
                ModInstall.StageCatalog(catalog,Required(opts,"dest"));
                Console.WriteLine("Catalog staged; only verified manifests and declared assets were copied.");
                return 0;
            }
            bool install=verb=="install";
            if(verb!="plan" && !install)throw new IOException("Unknown command: "+verb+". Use --help.");
            if(install)Keys(opts,"mods","profile","select","trust-script","media","dest");
            else Keys(opts,"mods","profile","select","trust-script","media","baseline","manifest");
            InstallProfile profile;
            string selectedProfile=Get(opts,"profile","VanillaPortable").Replace(" ","");
            if(!Enum.TryParse<InstallProfile>(selectedProfile,true,out profile) || !Enum.IsDefined(typeof(InstallProfile),profile) ||
                !Enum.GetNames(typeof(InstallProfile)).Any(x=>String.Equals(x,selectedProfile,StringComparison.OrdinalIgnoreCase)))
                throw new IOException("Choose VanillaPortable, CoreOnly, Full, or Custom.");
            var plan=ModInstall.Prepare(catalog,profile,ModInstall.ParseList(Get(opts,"select",null)),
                ModInstall.ParseList(Get(opts,"trust-script",null)),install);
            var report=new Action<string,int>((m,i)=>Console.Error.WriteLine(m));
            if(install){
                string dest=Required(opts,"dest");
                dest=Setup.Destination(Path.GetDirectoryName(dest),Path.GetFileName(dest));
                var media=Setup.Find(Required(opts,"media"),report);
                Console.WriteLine(ModInstall.Describe(plan,false));
                Setup.InstallPlanned(media,dest,plan,report);
                Console.WriteLine("Installed and verified "+dest);
                return 0;
            }
            if(opts.ContainsKey("media")){Setup.Find(Required(opts,"media"),report);Console.WriteLine("Official media SHA-256 hashes verified.");}
            if(opts.ContainsKey("baseline"))ModOperations.VerifyBaselineTargets(Required(opts,"baseline"),plan.Packages);
            Console.WriteLine(ModInstall.Describe(plan,opts.ContainsKey("baseline")));
            if(opts.ContainsKey("manifest"))ModInstall.WriteJson(Required(opts,"manifest"),ModInstall.Record(plan));
            return 0;
        }catch(Exception e){
            Console.Error.WriteLine("Error: "+e.Message);
            return 1;
        }
    }
    static void Help(){
        Console.WriteLine("Madden 05 Mod Tool "+ModInstall.Version);
        Console.WriteLine("  plan [--mods <catalog>] [--profile <profile>] [--select ids] [--baseline <stock game>] [--media <owned media folder>] [--manifest <new JSON file>]");
        Console.WriteLine("  install --media <owned media folder> --dest <new game folder> [--mods <catalog>] [--profile <profile>] [--select ids] [--trust-script ids]");
        Console.WriteLine("  verify --dest <completed game folder>");
        Console.WriteLine("  catalog --mods <catalog> --dest <new local staged catalog>");
        Console.WriteLine("  bundle --mods <catalog> --dest <new bundle.zip>");
        Console.WriteLine("  verify-bundle --setup <MaddenNext27_Installer.exe>");
        Console.WriteLine("Profiles: VanillaPortable (default), CoreOnly, Full, Custom. Separate exact mod IDs with commas.");
        Console.WriteLine("Plan never launches Patch 6 or scripts, and does not write to the game/destination.");
    }
    static Dictionary<string,string> Read(string[] args){
        var parsed=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
        for(int i=1;i<args.Length;i+=2){
            if(i+1>=args.Length||!args[i].StartsWith("--",StringComparison.Ordinal)||args[i].Length<3||
                args[i+1].StartsWith("--",StringComparison.Ordinal)||String.IsNullOrWhiteSpace(args[i+1]))
                throw new IOException("Supply --option value for every option.");
            string key=args[i].Substring(2);
            if(parsed.ContainsKey(key))throw new IOException("Duplicate option --"+key+".");
            parsed.Add(key,args[i+1]);
        }
        return parsed;
    }
    static void Keys(Dictionary<string,string> dict,params string[] allowed){
        foreach(string k in dict.Keys)if(!allowed.Contains(k,StringComparer.OrdinalIgnoreCase))
            throw new IOException("Unexpected option --"+k+".");
    }
    static string Get(Dictionary<string,string> d,string key,string fallback){
        string value;
        return d.TryGetValue(key,out value)?value:fallback;
    }
    static string Required(Dictionary<string,string> d,string key){
        string value;
        if(!d.TryGetValue(key,out value))throw new IOException("Missing --"+key+".");
        return Path.GetFullPath(value);
    }
}
