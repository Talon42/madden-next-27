using System;
using System.IO;
using System.Linq;
using System.Text;

internal static class RuntimeBundleTests {
    static void Check(bool ok,string reason) {
        if(!ok)throw new InvalidDataException(reason);
    }
    static bool Has(PreparedMods plan,string target) {
        return plan.Packages.Any(p=>p.Operations.Any(o=>o.Target==target));
    }
    static PreparedMods Plan(string path,InstallProfile profile,params string[] ids) {
        return ModInstall.Prepare(path,profile,ids,null,true);
    }
    static uint Get(string tag,byte[] bytes,int at) {
        Check(Encoding.ASCII.GetString(bytes,at,4)==tag,"Wrong bundle tag.");
        return BitConverter.ToUInt32(bytes,at+4);
    }
    static void AssertPlan(PreparedMods plan,uint mask,byte[] owner) {
        var bytes=plan.RuntimeBundle;
        Check(bytes!=null && Encoding.ASCII.GetString(bytes,0,4)=="MNXT","Missing runtime bundle.");
        Check(BitConverter.ToUInt32(bytes,4)==1 && BitConverter.ToUInt32(bytes,8)==(owner==null?1u:2u),"Unexpected bundle header.");
        Check(Get("FEAT",bytes,16)==4 && BitConverter.ToUInt32(bytes,24)==mask,"Wrong feature membership.");
        Check(!Has(plan,"MaddenMods.NEXT") && !plan.Packages.Any(p=>p.Operations.Any(o=>o.Target.EndsWith(".enabled",StringComparison.OrdinalIgnoreCase))),"A loose payload is still installed.");
        if(owner!=null)Check(bytes.Skip(28).SequenceEqual(owner.Skip(16)),"Owner artwork changed.");
        else Check(bytes.Length==28,"Unexpected Owner Mode payload.");
        ModInstall.CheckFrozen(plan);
    }
    public static int Main(string[] args) {
        var path=args[0];
        var vanilla=Plan(path,InstallProfile.VanillaPortable);
        var core=Plan(path,InstallProfile.CoreOnly);
        Check(vanilla.RuntimeBundle==null && core.RuntimeBundle==null,"Stock profile unexpectedly received feature flags.");
        var owner=Plan(path,InstallProfile.Custom,"owner-mode-city-ui");
        Check(owner.RuntimeBundle==null && Has(owner,"MaddenMods.NEXT"),"Owner-only selection should retain its original data bundle.");
        var o=owner.Packages.Single(p=>p.Id=="owner-mode-city-ui");
        var ownerBytes=File.ReadAllBytes(Path.Combine(o.Root,o.Assets[o.Operations.Single(x=>x.Target=="MaddenMods.NEXT").Asset].Path));
        AssertPlan(Plan(path,InstallProfile.Full),7,ownerBytes);
        AssertPlan(Plan(path,InstallProfile.Custom,"gameplay-kickoff"),2,null);
        AssertPlan(Plan(path,InstallProfile.Custom,"franchise-2026"),3,null);
        AssertPlan(Plan(path,InstallProfile.Custom,"startup-videos"),6,null);
        AssertPlan(Plan(path,InstallProfile.Custom,"gameplay-kickoff","owner-mode-city-ui"),2,ownerBytes);
        var legacy=Plan(args[1],InstallProfile.Full);
        Check(legacy.RuntimeBundle==null && Has(legacy,"Franchise2026.enabled") &&
            Has(legacy,"FranchiseHistory.enabled") && Has(legacy,"SkipStartupVideos.enabled") &&
            Has(legacy,"MaddenMods.NEXT"),"An old catalog lost its legacy marker contract.");
        File.WriteAllBytes(args[2],Plan(path,InstallProfile.Full).RuntimeBundle);
        Console.WriteLine("Runtime bundle: Full, Core, Vanilla, five Custom selections and legacy catalog passed.");
        return 0;
    }
}
