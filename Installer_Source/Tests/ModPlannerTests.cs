using System;
using System.IO;
using System.Linq;
using System.Web.Script.Serialization;
using System.Collections.Generic;
internal static class ModPlannerTests {
    static string root = Path.Combine(Path.GetTempPath(), "MaddenPlanner-" + Guid.NewGuid().ToString("N"));
    static string hash = new String('1',64);
    static void Write(string id,string cat,int order,string path, object dep=null, object conflict=null) {
       var dir=Path.Combine(root,id); Directory.CreateDirectory(dir);
       File.WriteAllText(Path.Combine(dir,"mod.json"),new JavaScriptSerializer().Serialize(new {
          schemaVersion=1,id=id,name=id,version="1.2.3",category=cat,order=order,
          dependencies=dep==null?new object[0]:new[]{dep}, conflicts=conflict==null?new object[0]:new[]{conflict},
          assets=new[]{new{id="sample",path="assets/sample",sha256=hash}},
          operations=new[]{new{type="addFile",target=path,expectedSha256="absent",resultSha256=hash,asset="sample"}}
       }));
    }
    static object Link(string id,string version){ return new{id=id,version=version}; }
    static string Plan(InstallProfile mode,params string[] ids){ return String.Join(",",ModPlanner.Resolve(ModPlanner.Discover(root),mode,ids).Select(m=>m.Id)); }
    static void Pass(bool result,string note){ if(!result)throw new Exception("FAILED "+note); Console.WriteLine("PASS "+note); }
    static void Fail(Action fn,string expected) {
       try{fn();}catch(Exception e){Pass(e.Message.Contains(expected),expected+" [got "+e.Message+"]");return;}
       throw new Exception("FAILED no error: "+expected);
    }
    static void Main() {
        try { Run(); }
        finally {
            // Only clean the unique test directory created directly beneath the temp root.
            var parent = Path.GetDirectoryName(Path.GetFullPath(root));
            var temp = Path.GetFullPath(Path.GetTempPath()).TrimEnd(Path.DirectorySeparatorChar);
            if (String.Equals(parent, temp, StringComparison.OrdinalIgnoreCase) &&
                Path.GetFileName(root).StartsWith("MaddenPlanner-", StringComparison.Ordinal) && Directory.Exists(root))
                Directory.Delete(root, true);
        }
    }
    static void Run(){
      Write("a","Core",100,"data/a.dat"); Write("b","Standard",0,"data/b.dat",Link("a",">=1.0.0 <2.0.0")); Write("c","Core",50,"data/c.dat");
      Pass(Plan(InstallProfile.Full)=="c,a,b","dependency priority");
      Pass(Plan(InstallProfile.CoreOnly)=="c,a","Core only");
      Pass(Plan(InstallProfile.VanillaPortable)=="","Vanilla");
      Pass(Plan(InstallProfile.Custom,"b")=="a,b","Custom dependencies");
      Fail(()=>Plan(InstallProfile.Custom,"nope"),"Unknown selected mod");
      Write("d","Core",0,"data/d",Link("b","*"));
      Fail(()=>Plan(InstallProfile.CoreOnly),"excluded by Core Only");
      Write("d","Core",0,"data/d",Link("b","2.0.0"));
      Fail(()=>Plan(InstallProfile.Full),"needs b 2.0.0");
      Write("d","Core",0,"data/d",Link("none","*"));
      Fail(()=>Plan(InstallProfile.Full),"requires missing mod");
      Write("d","Core",0,"data/d",null,Link("b","*"));
      Fail(()=>Plan(InstallProfile.Full),"conflicts with b");
      Write("d","Core",0,"DATA/B.dat");
      Fail(()=>Plan(InstallProfile.Full),"Overlapping modifications");
      Write("d","Core",0,"DATA/B.dat/file");
      Fail(()=>Plan(InstallProfile.Full),"File/directory overlap");
      Write("d","Core",0,"data/d",Link("b","*")); Write("b","Standard",0,"data/b.dat",Link("d","*"));
      Fail(()=>Plan(InstallProfile.Full),"Dependency cycle: b -> d -> b");
      Fail(()=>ModPlanner.ValidateRelativePath("../escape"),"Invalid Windows-relative");
      Fail(()=>ModPlanner.ValidateRelativePath("test/aux.txt"),"Invalid Windows-relative");
      Fail(()=>ModPlanner.ValidateRelativePath("test/foo:stream"),"Invalid Windows-relative");
      var duplicate = Path.Combine(root,"a-copy");
      Directory.CreateDirectory(duplicate);
      File.Copy(Path.Combine(root,"a","mod.json"),Path.Combine(duplicate,"mod.json"));
      Fail(()=>ModPlanner.Discover(root),"Duplicate mod ID");
      File.Delete(Path.Combine(duplicate,"mod.json"));
      var wrong = Path.Combine(root,"wrong");
      Directory.CreateDirectory(wrong);
      var badJson = Path.Combine(wrong,"mod.json");
      File.WriteAllText(badJson,"{\"schemaVersion\":2}");
      Fail(()=>ModPlanner.Discover(root),"Only schemaVersion 1");
      File.Delete(badJson);
      const string settings = "Madden 05 Display Settings.exe";
      if (!ModPlanner.Discover(root).All(m => m.FirstLaunchTarget == null)) throw new Exception("First-launch default must be absent.");
      Write("settings","Core",0,settings);
      string settingsManifest = Path.Combine(root,"settings","mod.json");
      var serializer = new JavaScriptSerializer();
      var settingsFields = serializer.Deserialize<Dictionary<string,object>>(File.ReadAllText(settingsManifest));
      Action<string> setLaunch = target => {
          settingsFields["firstLaunch"] = new { target=target };
          File.WriteAllText(settingsManifest, serializer.Serialize(settingsFields));
      };
      setLaunch(settings);
      Pass(ModPlanner.Discover(root).Single(m => m.Id == "settings").FirstLaunchTarget == settings,"First-launch executable asset");
      setLaunch("settings.cmd");
      Fail(()=>ModPlanner.Discover(root),"must be an .exe");
      setLaunch("settings.exe");
      Fail(()=>ModPlanner.Discover(root),"must match this mod");
      setLaunch(settings.ToLowerInvariant());
      Fail(()=>ModPlanner.Discover(root),"must match this mod");
      setLaunch("Play.exe");
      Fail(()=>ModPlanner.Discover(root),"reserved game or launcher");
      setLaunch(settings);
      var additional = new { type="script", asset="sample", targets=new[]{new { target=settings, expectedSha256=hash, resultSha256="absent" }} };
      settingsFields["operations"] = ((System.Collections.IEnumerable)settingsFields["operations"]).Cast<object>().Concat(new[]{ (object)additional }).ToArray();
      File.WriteAllText(settingsManifest, serializer.Serialize(settingsFields));
      Fail(()=>ModPlanner.Discover(root),"must match this mod");
      File.Delete(settingsManifest);      for(int i=0;i<5000;i++) {string id="bulk"+i; Write(id,"Standard",i,"bulk/"+i,i==0?null:Link("bulk"+(i-1),"*")); }
      Pass(Plan(InstallProfile.Custom,"bulk4999").Split(',').Length==5000,"5000 deep dependencies");
    }
}