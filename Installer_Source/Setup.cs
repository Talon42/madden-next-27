using System;
using System.IO;
using System.Diagnostics;
using System.Reflection;
using System.Linq;
using System.Security.Cryptography;
using System.Collections.Generic;
using System.Text.RegularExpressions;

public static class Setup {
 public const string LauncherName="MaddenNext27.exe";
 public static string ReleaseVersion(Assembly assembly){
  using(var stream=assembly.GetManifestResourceStream("InstallerReleaseVersion.txt")){
   if(stream==null)throw new IOException("Installer version resource is missing.");
   using(var reader=new StreamReader(stream)){
    var version=reader.ReadToEnd().Trim();
    if(!Regex.IsMatch(version,@"\A(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){3}\z"))
     throw new IOException("Invalid installer version.");
    return version;
   }
  }
 }
 static readonly long[] sizes={843617712,836509968,793346064,8180858};
 static readonly string[] hashes={
 "2102EB77559F5E8F8D2FA415BB24E8E80CFA8AB0CDCD7BF4869F852AB6F45080",
 "D926F6379EB5A823356EE238788C17BEFBE3B8B30D4B97A24269C6FF687CDA90",
 "9EFBA96D4C01E379D8611055C8D078CCBD09A946BA57698E66F90B09A63F771A",
 "22532205C1C7FB306C661F3919E25A617D8CEA5B85B2AB315DBF97955A05B389"};
 const string installed="D809321038AEFA0E0CEBA439475820293F5DC17A5096A52D4F0E5DD4F133CFEB";
 public static string[] MediaFingerprints(){return (string[])hashes.Clone();}
 static string Hash(Stream stream){
  using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","");
 }
 static string Hash(string path){
  using(var s=File.OpenRead(path))return Hash(s);
 }
 const string PatchResource="OfficialPatch6.exe";
 public static void VerifyEmbeddedPatch(Assembly assembly){
  using(var resource=assembly.GetManifestResourceStream(PatchResource)){
   if(resource==null||resource.Length!=sizes[3]||Hash(resource)!=hashes[3])
    throw new IOException("The embedded official Patch 6 failed verification.");
  }
 }
 public static string[] Find(string root,Action<string,int> progress){
  if(!Directory.Exists(root))throw new IOException("Choose a folder containing your original files.");
  VerifyEmbeddedPatch(Assembly.GetExecutingAssembly());
  var found=new string[3];
  var pending=new Stack<DirectoryInfo>();
  pending.Push(new DirectoryInfo(root));
  int count=0, skipped=0;
  while(pending.Count>0){
   var dir=pending.Pop();
   try{
    foreach(var item in dir.GetFileSystemInfos()){
     try{
      if((item.Attributes&FileAttributes.ReparsePoint)!=0)continue;
      if(item is DirectoryInfo){pending.Push((DirectoryInfo)item);continue;}
      int i=Array.IndexOf(sizes,((FileInfo)item).Length);
      if(i<0||i>=found.Length||found[i]!=null)continue;
      progress("Checking disc "+(i+1),count*25);
      if(Hash(item.FullName)!=hashes[i])continue;
      found[i]=item.FullName;
      if(++count==found.Length)return found;
     }catch(UnauthorizedAccessException){skipped++;}catch(IOException){skipped++;}
    }
   }catch(UnauthorizedAccessException){skipped++;}catch(IOException){skipped++;}
  }
  var names=new[]{"Disc 1","Disc 2","Disc 3"};
  throw new IOException("Missing or different US retail files: "+string.Join(", ",names.Where((n,i)=>found[i]==null))+". "+(skipped>0?"Some paths were inaccessible.":"Choose a parent folder containing all three disc images."));
 }
 public static string Destination(string parent,string name){
  if(!Directory.Exists(parent))throw new IOException("Choose an existing installation location.");
  if(string.IsNullOrWhiteSpace(name)||name!=name.Trim()||name.EndsWith(".")||name.IndexOfAny(Path.GetInvalidFileNameChars())>=0||
   Regex.IsMatch(name,@"^(CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(\.|$)",RegexOptions.IgnoreCase))
    throw new IOException("Enter one valid Windows folder name.");
  string path=Path.Combine(Path.GetFullPath(parent),name);
  if(path.Length>135)throw new IOException("Choose a shorter install path for this legacy game.");
  if(File.Exists(path)||Directory.Exists(path))throw new IOException("This folder already exists. Choose another name to keep existing files safe.");
  return path;
 }
 public static void Extract(string[] files,string dest,Action<string,int> progress){
  if(files==null||files.Length!=3)throw new IOException("Exactly three US retail disc images are required.");
  VerifyEmbeddedPatch(Assembly.GetExecutingAssembly());
  string[] list=null;
  for(int i=0;i<3;i++){
   progress("Extracting disc "+(i+1)+" of 3",5+i*25);
   if(Hash(files[i])!=hashes[i])throw new IOException("Disc changed. Scan the source again.");
   using(var disc=new Disc(files[i])){
    var wanted=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    if(i==0){
     wanted.Add("common_filelist.txt");
     disc.Scan(dest,wanted);
     list=File.ReadAllLines(Path.Combine(dest,"common_filelist.txt"));
    }
    foreach(string line in list)if(line.StartsWith((i+1)+",1,"))wanted.Add(line.Substring(4));
    if(wanted.Remove(@"EASO\commonSWF\sound\"))Directory.CreateDirectory(Path.Combine(dest,@"EASO\commonSWF\sound"));
    disc.Scan(dest,wanted);
    wanted.Remove(@"Support\*.* /s");
    if(wanted.Count>0)throw new IOException("Missing disc file: "+wanted.First());
   }
  }
  foreach(string name in new[]{LauncherName})
   using(var input=Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
   using(var output=File.Open(Path.Combine(dest,name),FileMode.CreateNew))input.CopyTo(output);

  string patch=Path.Combine(dest,"patch.exe");
  using(var input=Assembly.GetExecutingAssembly().GetManifestResourceStream(PatchResource))
  using(var output=File.Open(patch,FileMode.CreateNew,FileAccess.Write))input.CopyTo(output);
  if(Hash(patch)!=hashes[3])throw new IOException("The extracted official Patch 6 failed verification.");
 }
 [System.Runtime.InteropServices.DllImport("kernel32.dll",CharSet=System.Runtime.InteropServices.CharSet.Unicode,SetLastError=true)]
 static extern bool CreateDirectory(string path,IntPtr attributes);
 static void Cleanup(string path){
  var dir=new DirectoryInfo(path);
  if(!dir.Exists)return;
  if((dir.Attributes&FileAttributes.ReparsePoint)==0){
   foreach(var item in dir.GetFileSystemInfos()){
    if(item is DirectoryInfo)Cleanup(item.FullName);
    else{
     if((item.Attributes&FileAttributes.ReadOnly)!=0)item.Attributes&=~FileAttributes.ReadOnly;
     item.Delete();
    }
   }
  }
  dir.Delete(false);
 }
 internal static void FinishInstall(string dest){
  if(Hash(Path.Combine(dest,"mainapp.exe"))!=installed)throw new IOException("Patch 6 could not be verified.");
  using(var config=Assembly.GetExecutingAssembly().GetManifestResourceStream("version.json"))
  using(var target=File.Open(Path.Combine(dest,"version.json"),FileMode.CreateNew,FileAccess.Write))config.CopyTo(target);
  string dll=Path.Combine(dest,"version.dll");
  using(var input=Assembly.GetExecutingAssembly().GetManifestResourceStream("version.dll"))
  using(var output=File.Open(dll,FileMode.CreateNew,FileAccess.Write))input.CopyTo(output);
  if(Hash(dll)!="2E9CA4BB2C650DAFE2556176AEEEF2FB5C4D733E398B45E467FAE10C3195035B")
   throw new IOException("The installed version.dll failed verification.");
 }
 internal static List<ModFileRecord> PortableFingerprints(){
  var hashes=new List<ModFileRecord>();
  foreach(string name in new[]{LauncherName,"version.dll","version.json"}){
   using(var resource=Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
   using(var sha=SHA256.Create()){
    string expected=BitConverter.ToString(sha.ComputeHash(resource)).Replace("-","");
    hashes.Add(new ModFileRecord {path=name,sha256=expected,owner="portable-baseline"});
   }
  }
  return hashes;
 }
 public static void Install(string[] files,string dest,Action<string,int> progress){
  InstallPlanned(files,dest,ModInstall.Prepare(ModInstall.DefaultCatalog(),InstallProfile.VanillaPortable,null,null,true),progress);
 }
 internal static bool NeedsXidiRuntime(PreparedMods plan){
  return plan.Packages.Any(p=>String.Equals(p.Id,"controller-config",StringComparison.OrdinalIgnoreCase));
 }
 public static void InstallPlanned(string[] files,string dest,PreparedMods plan,Action<string,int> progress){
  ModInstall.CheckFrozen(plan);
  if(NeedsXidiRuntime(plan))XidiRuntime.RequireInstalled();
  if(!CreateDirectory(dest,IntPtr.Zero))throw new IOException("Cannot create the game folder. Choose a new name and a writable location.");
  try{
   Extract(files,dest,progress);
   progress("Applying Patch 6. Follow the Windows and EA prompts.",85);
   var start=new ProcessStartInfo(Path.Combine(dest,LauncherName),"--patch"){
    WorkingDirectory=dest,UseShellExecute=true,Verb="runas"};
   using(var p=Process.Start(start)){
    p.WaitForExit();
    if(p.ExitCode!=0){
     string log=Path.Combine(dest,"setup-error.txt");
     throw new IOException(File.Exists(log)?File.ReadAllText(log):"Patch 6 stopped unexpectedly.");
    }
   }
   progress("Verifying Patch 6",97);
   FinishInstall(dest);
   ModInstall.InstallMods(dest,plan,progress);
   ModInstall.VerifyInstall(dest);
  }catch(Exception ex){
   progress("Removing incomplete installation...",0);
   for(int i=0;;i++){
    try{Cleanup(dest);break;}
    catch(Exception problem){
     if(i==5)throw new IOException(ex.Message+"\nCleanup failed at "+dest+"\n"+problem.Message,ex);
     System.Threading.Thread.Sleep(500);
    }
   }
   throw new IOException(ex.Message+"\nThe incomplete installation was removed.",ex);
  }
 }
}
