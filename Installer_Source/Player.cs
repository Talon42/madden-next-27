using System;
using System.IO;
using System.Threading;
using System.Diagnostics;
using System.Windows.Forms;
using System.Security.Cryptography;
using Microsoft.Win32;
using System.Collections.Generic;
using System.Web.Script.Serialization;

class Player {
 const string key=@"SOFTWARE\EA SPORTS\Madden NFL 2005";
 const string patched="D809321038AEFA0E0CEBA439475820293F5DC17A5096A52D4F0E5DD4F133CFEB";
 static string root=AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
 static string Hash(string name){
  using(var s=File.OpenRead(Path.Combine(root,name)))
  using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(s)).Replace("-","");
 }
 static bool EngineMatchesInstall(){
  string actual=Hash("mainapp.exe");
  if(actual==patched)return true;
  string receipt=Path.Combine(root,"madden05-build.json");
  if(!File.Exists(receipt)||new FileInfo(receipt).Length>32*1024*1024)return false;
  // Local integrity receipt, not a security signature or a game authentication change.
  var json=new JavaScriptSerializer{MaxJsonLength=32*1024*1024,RecursionLimit=64};
  var doc=json.DeserializeObject(File.ReadAllText(receipt)) as IDictionary<string,object>;
  object version,kind,baseline,files;
  if(doc==null||!doc.TryGetValue("schemaVersion",out version)||!(version is int)||(int)version!=1||
     !doc.TryGetValue("recordKind",out kind)||(kind as string)!="installation"||
     !doc.TryGetValue("baselinePatchedMainappSha256",out baseline)||!String.Equals(baseline as string,patched,StringComparison.OrdinalIgnoreCase)||
     !doc.TryGetValue("files",out files)||!(files is object[]))return false;
  int matches=0;
  foreach(object row in (object[])files){
   var entry=row as IDictionary<string,object>;object path,owner,hash;
   if(entry!=null&&entry.TryGetValue("path",out path)&&String.Equals(path as string,"mainapp.exe",StringComparison.OrdinalIgnoreCase)){
    if(!entry.TryGetValue("sha256",out hash)||!String.Equals(hash as string,actual,StringComparison.OrdinalIgnoreCase)||
       !entry.TryGetValue("owner",out owner)||String.IsNullOrEmpty(owner as string))return false;
    matches++;
   }
  }
  return matches==1;
 }
 sealed class FirstLaunchTool{
  public string Id,Version,Target,Path,Hash,Marker;
 }
 static IDictionary<string,object> ReadReceipt(){
  string receipt=Path.Combine(root,"madden05-build.json");
  if(!File.Exists(receipt))return null;
  if(new FileInfo(receipt).Length>32*1024*1024||
     (File.GetAttributes(receipt)&FileAttributes.ReparsePoint)!=0)
   throw new IOException("The installation receipt is not a normal file.");
  var serializer=new JavaScriptSerializer{MaxJsonLength=32*1024*1024,RecursionLimit=64};
  var doc=serializer.DeserializeObject(File.ReadAllText(receipt)) as IDictionary<string,object>;
  object version;
  if(doc==null||!doc.TryGetValue("schemaVersion",out version)||!(version is int)||(int)version!=1||
     Field(doc,"recordKind")!="installation")throw new IOException("Invalid Madden installation receipt.");
  return doc;
 }
 static string Field(IDictionary<string,object> doc,string key){
  object value;
  return doc!=null&&doc.TryGetValue(key,out value)?value as string:null;
 }
 static bool Same(string a,string b){return String.Equals(a,b,StringComparison.OrdinalIgnoreCase);}
 static bool IsDigest(string value){
  if(value==null||value.Length!=64)return false;
  foreach(char c in value)if(!Uri.IsHexDigit(c))return false;
  return true;
 }
 static string Sha(Stream stream){
  using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","");
 }
 static string SafeExecutable(string relative){
  if(String.IsNullOrEmpty(relative)||relative.IndexOf(':')>=0||Path.IsPathRooted(relative)||
     !Same(Path.GetExtension(relative),".exe"))
   throw new IOException("An installed first-launch tool does not have a safe relative executable path.");
  string full=root;
  // Verify the installation itself is not reached through a junction or symlink.
  for(var folder=new DirectoryInfo(root);folder!=null;folder=folder.Parent)
   if((folder.Attributes&FileAttributes.ReparsePoint)!=0)throw new IOException("Move the installed game out of the linked folder before running setup.");
  string[] parts=relative.Replace('/','\\').Split('\\');
  if(Same(parts[0],"play.exe")||Same(parts[0],"MaddenNext27.exe")||Same(parts[0],"mainapp.exe")||Same(parts[0],"patch.exe"))
   throw new IOException("A first-launch tool cannot be the installed launcher, patch, or game.");
  foreach(string segment in parts){
   string device=segment.Split('.')[0].TrimEnd(' ').ToUpperInvariant();
   bool reserved=device=="CON"||device=="PRN"||device=="AUX"||device=="NUL"||device=="CONIN$"||device=="CONOUT$"||
    (device.Length==4&&(device.StartsWith("COM",StringComparison.Ordinal)||device.StartsWith("LPT",StringComparison.Ordinal))&&
     "0123456789\u00B9\u00B2\u00B3".IndexOf(device[3])>=0);
   if(segment.Length==0||segment.EndsWith(".",StringComparison.Ordinal)||segment.EndsWith(" ",StringComparison.Ordinal)||
      segment.IndexOfAny(Path.GetInvalidFileNameChars())>=0||reserved)
    throw new IOException("An installed first-launch tool has an unsafe path component.");
   full=Path.Combine(full,segment);
   if((File.GetAttributes(full)&FileAttributes.ReparsePoint)!=0)throw new IOException("An installed first-launch tool uses a linked path.");
  }
  if((File.GetAttributes(full)&FileAttributes.Directory)!=0)throw new IOException("An installed first-launch tool is not a file.");
  return full;
 }
 static List<FirstLaunchTool> PendingTools(){
  var result=new List<FirstLaunchTool>();
  var doc=ReadReceipt();
  object raw;
  if(doc==null||!doc.TryGetValue("firstLaunch",out raw))return result;
  var rows=raw as object[];
  if(rows==null)throw new IOException("Invalid first-launch entries in the Madden installation receipt.");
  if(rows.Length==0)return result;
  if(!doc.TryGetValue("files",out raw)||!(raw is object[]))throw new IOException("No installed file records for Madden first-launch setup.");
  var installed=new Dictionary<string,IDictionary<string,object>>(StringComparer.OrdinalIgnoreCase);
  foreach(object row in (object[])raw){
   var file=row as IDictionary<string,object>;
   string path=Field(file,"path");
   if(!String.IsNullOrEmpty(path)){
    path=path.Replace('/','\\');
    if(installed.ContainsKey(path))throw new IOException("Duplicate installed file in the Madden installation receipt.");
    installed.Add(path,file);
   }
  }
  var targets=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
  foreach(object row in rows){
   var entry=row as IDictionary<string,object>;
   var tool=new FirstLaunchTool{Id=Field(entry,"modId"),Version=Field(entry,"version"),Target=Field(entry,"target"),Hash=Field(entry,"sha256")};
   if(String.IsNullOrWhiteSpace(tool.Id)||String.IsNullOrWhiteSpace(tool.Version)||!IsDigest(tool.Hash)||String.IsNullOrEmpty(tool.Target))
    throw new IOException("Incomplete first-launch entry in the Madden installation receipt.");
   tool.Target=tool.Target.Replace('/','\\');
   IDictionary<string,object> file;
   if(!targets.Add(tool.Target)||!installed.TryGetValue(tool.Target,out file)||!Same(Field(file,"owner"),tool.Id)||
      !Same(Field(file,"sha256"),tool.Hash))throw new IOException("First-launch tool does not match its installed file record.");
   using(var value=new MemoryStream(System.Text.Encoding.UTF8.GetBytes(tool.Id.ToUpperInvariant()+"\0"+tool.Version+"\0"+tool.Target.ToUpperInvariant()+"\0"+tool.Hash.ToUpperInvariant())))
    tool.Marker=Path.Combine(root,".madden05-firstlaunch-"+Sha(value)+".done");
   if(File.Exists(tool.Marker)&&(File.GetAttributes(tool.Marker)&(FileAttributes.ReparsePoint|FileAttributes.Directory))==0)continue;
   tool.Path=SafeExecutable(tool.Target);
   result.Add(tool);
  }
  return result;
 }
 static bool FirstLaunch(bool elevated){
  var tools=PendingTools();
  if(tools.Count==0)return true;
  if(elevated)return MessageBox.Show(
   "First-launch settings cannot run with administrator rights. Close this and open MaddenNext27.exe normally to run setup, or choose Yes to start Madden without running setup now.",
   "Madden first-launch setup",MessageBoxButtons.YesNo,MessageBoxIcon.Information,MessageBoxDefaultButton.Button2)==DialogResult.Yes;
  foreach(var tool in tools){
   // Deny writers/deletion through verification and Process.Start.
   using(var input=new FileStream(tool.Path,FileMode.Open,FileAccess.Read,FileShare.Read)){
    if(!Same(Sha(input),tool.Hash))throw new IOException("First-launch tool has changed since installation: "+tool.Target);
    var choice=MessageBox.Show("Open "+tool.Target+" ("+tool.Id+") before starting Madden?\n\nYes: Open settings now.\nNo: Skip this first-launch step.\nCancel: Do not start Madden.",
     "Madden first-launch setup",MessageBoxButtons.YesNoCancel,MessageBoxIcon.Question,MessageBoxDefaultButton.Button1);
    if(choice==DialogResult.Cancel)return false;
    if(choice==DialogResult.Yes){
     var info=new ProcessStartInfo(tool.Path){UseShellExecute=false,WorkingDirectory=root};
     using(var process=Process.Start(info)){
      process.WaitForExit();
      if(process.ExitCode!=0)throw new IOException(tool.Target+" exited with code "+process.ExitCode+". First-launch setup was not marked complete.");
     }
    }
   }
   // Create only; never follow or overwrite an existing marker.
   using(var marker=new FileStream(tool.Marker,FileMode.CreateNew,FileAccess.Write,FileShare.Read)){}
  }
  return true;
 }
 static bool IsElevated(){
  using(var identity=System.Security.Principal.WindowsIdentity.GetCurrent()){
   return new System.Security.Principal.WindowsPrincipal(identity).IsInRole(System.Security.Principal.WindowsBuiltInRole.Administrator);
  }
 }
 static Process StartElevated(string arg){
  var info=new ProcessStartInfo(Application.ExecutablePath,arg){UseShellExecute=true,Verb="runas",WorkingDirectory=root};
  return Process.Start(info);
 }
 static int Elevate(string arg){
  using(var process=StartElevated(arg)){process.WaitForExit();return process.ExitCode;}
 }
 static int Start(string file,string args){
  var info=new ProcessStartInfo(Path.Combine(root,file),args){UseShellExecute=false,WorkingDirectory=root};
  using(var process=Process.Start(info)){process.WaitForExit();return process.ExitCode;}
 }
 static void Link(string path,string saves){
  Directory.CreateDirectory(saves);
  var info=new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"cmd.exe"),"/d /v:off /c mklink /J \"%M05LINK%\" \"%M05SAVES%\""){
   CreateNoWindow=true,UseShellExecute=false};
  info.EnvironmentVariables["M05LINK"]=path;
  info.EnvironmentVariables["M05SAVES"]=saves;
  using(var p=Process.Start(info)){p.WaitForExit();if(p.ExitCode!=0)throw new IOException("Cannot link the portable Saves folder.");}
 }
 static void CheckGameClosed(){
  foreach(string name in new[]{"mainapp","Madden05","patch"})
   if(Process.GetProcessesByName(name).Length>0)throw new IOException("Close "+name+".exe and try again.");
 }
 static void WithTemporaryRegistry(bool patch,Action action){
  using(var lm=RegistryKey.OpenBaseKey(RegistryHive.LocalMachine,RegistryView.Registry32)){
   using(var existing=lm.OpenSubKey(key)){
    if(existing!=null)throw new IOException("An existing Madden registry installation would conflict with portable setup. No registry settings were changed.");
   }
   bool created=false;
   try{
    using(var k=lm.CreateSubKey(key)){
     created=true;
     k.SetValue("Install Dir",patch ? root : GameInstallDirectory(root));
     k.SetValue("Locale","en_us");
     k.SetValue("Language","English");
     k.SetValue("DisplayName","Madden NFL 2005");
     k.SetValue("Installed",1);
    }
    action();
   }finally{if(created)lm.DeleteSubKeyTree(key,false);}
  }
 }
 static void ApplyOfficialPatch(){
  if(Hash("patch.exe")!="22532205C1C7FB306C661F3919E25A617D8CEA5B85B2AB315DBF97955A05B389" ||
     Hash("mainapp.exe")!="EB097CDDC415670506E996929993B50718DCA01F7B7A8E0DCDC231EDA08455B3")throw new IOException("Unexpected patch or base game version.");
  CheckGameClosed();
  WithTemporaryRegistry(true,delegate{
   int result=Start("patch.exe","");
   if(result!=0||Hash("mainapp.exe")!=patched)throw new IOException("Patch 6 could not be verified. EA exit code "+result+".");
  });
 }
 static string SessionEvent(Guid nonce,string kind){
  return @"Local\Madden05Portable-"+nonce.ToString("N")+"-"+kind;
 }
 static void RunRegistryHelper(int parentId,Guid nonce){
  using(var parent=Process.GetProcessById(parentId))
  using(var current=Process.GetCurrentProcess()){
   if(parent.HasExited||parent.SessionId!=current.SessionId||
      !Same(parent.MainModule.FileName,Application.ExecutablePath))
    throw new IOException("The temporary registry helper requires the active Madden launcher.");
   using(var ready=EventWaitHandle.OpenExisting(SessionEvent(nonce,"Ready"),System.Security.AccessControl.EventWaitHandleRights.Modify))
   using(var done=EventWaitHandle.OpenExisting(SessionEvent(nonce,"Done"),System.Security.AccessControl.EventWaitHandleRights.Synchronize)){
    if(done.WaitOne(0)||parent.HasExited)return;
    CheckGameClosed();
    WithTemporaryRegistry(false,delegate{
     ready.Set();
     while(!done.WaitOne(200)&&!parent.HasExited){}
     // If the launcher was closed unexpectedly, do not tear down setup under a running game.
     if(parent.HasExited&&!done.WaitOne(0))
      foreach(var p in Process.GetProcessesByName("mainapp"))
       using(p){
        try{if(p.SessionId==current.SessionId&&Same(p.MainModule.FileName,Path.Combine(root,"mainapp.exe")))p.WaitForExit();}
        catch(InvalidOperationException){if(!p.HasExited)throw;}
       }
    });
   }
  }
 }
 const string CombinedDll="MaddenMods.dll";
 const string CombinedOwner="borderless-window";
 const uint SearchOnlyModDirectoryAndSystem32=0x00000100|0x00000800;
 internal static string CombinedDigest(IDictionary<string,object> doc){
  object rows;
  if(doc==null||!doc.TryGetValue("files",out rows)||!(rows is object[]))return null;
  string digest=null;
  bool legacyDisplay=false;
  foreach(var row in (object[])rows){
   var entry=row as IDictionary<string,object>;
   if(Same(Field(entry,"path"),"d3d9.dll")&&Same(Field(entry,"owner"),CombinedOwner))legacyDisplay=true;
   if(Same(Field(entry,"path"),CombinedDll)){
    if(digest!=null||!Same(Field(entry,"owner"),CombinedOwner)||!IsDigest(Field(entry,"sha256")))
     throw new IOException("Invalid or duplicate MaddenMods.dll record in the installation receipt.");
    digest=Field(entry,"sha256");
   }
  }
  if(digest==null)return null;
  if(legacyDisplay||!Same(Field(doc,"baselinePatchedMainappSha256"),patched)||
     !doc.TryGetValue("mods",out rows)||!(rows is object[]))
   throw new IOException("The installation receipt does not describe a valid combined display runtime.");
  int owners=0;
  foreach(var row in (object[])rows){
   var mod=row as IDictionary<string,object>;
   if(Same(Field(mod,"id"),CombinedOwner)){
    if(!IsDigest(Field(mod,"manifestSha256")))
     throw new IOException("The display runtime is missing its installed mod manifest fingerprint.");
    owners++;
   }
  }
  if(owners!=1)throw new IOException("The combined runtime does not match an installed display mod.");
  return digest;
 }
 static FileStream OpenVerifiedCombined(string digest,out string path){
  if(IntPtr.Size!=4)throw new IOException("The combined runtime requires the x86 Madden launcher.");
  path=Path.Combine(root,CombinedDll);
  for(var folder=new DirectoryInfo(root);folder!=null;folder=folder.Parent)
   if((folder.Attributes&FileAttributes.ReparsePoint)!=0)throw new IOException("MaddenMods.dll cannot be loaded through a linked directory.");
  if(!Plain(path,false))throw new IOException("The display mod is missing a normal MaddenMods.dll file. Reinstall the same mod selection.");
  var locked=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read);
  try{
   if(!Same(Sha(locked),digest))throw new IOException("MaddenMods.dll does not match the installation receipt. Reinstall the same mod selection.");
   return locked;
  }catch{locked.Dispose();throw;}
 }
 [System.Runtime.InteropServices.DllImport("kernel32.dll",CharSet=System.Runtime.InteropServices.CharSet.Unicode,ExactSpelling=true,SetLastError=true)]
 static extern IntPtr LoadLibraryExW(string path,IntPtr reserved,uint flags);
 [System.Runtime.InteropServices.DllImport("kernel32.dll",CharSet=System.Runtime.InteropServices.CharSet.Ansi,ExactSpelling=true,SetLastError=true)]
 static extern IntPtr GetProcAddress(IntPtr module,string symbol);
 [System.Runtime.InteropServices.DllImport("kernel32.dll",ExactSpelling=true,SetLastError=true)]
 static extern bool FreeLibrary(IntPtr module);
 [System.Runtime.InteropServices.UnmanagedFunctionPointer(System.Runtime.InteropServices.CallingConvention.StdCall)]
 delegate uint LaunchCombined(out uint exitCode);
 static int StartGameWithInstalledMods(string digest){
  string path;
  using(var locked=OpenVerifiedCombined(digest,out path)){
   IntPtr module=LoadLibraryExW(path,IntPtr.Zero,SearchOnlyModDirectoryAndSystem32);
   if(module==IntPtr.Zero)throw new System.ComponentModel.Win32Exception(System.Runtime.InteropServices.Marshal.GetLastWin32Error(),"Could not load the verified combined Madden runtime.");
   try{
    IntPtr entry=GetProcAddress(module,"MaddenModsLaunchV1");
    if(entry==IntPtr.Zero)throw new IOException("The combined Madden runtime has no supported launch entry point.");
    var launch=(LaunchCombined)System.Runtime.InteropServices.Marshal.GetDelegateForFunctionPointer(entry,typeof(LaunchCombined));
    uint exitCode;
    uint error=launch(out exitCode);
    if(error!=0)throw new System.ComponentModel.Win32Exception(unchecked((int)error),"The Madden runtime could not start or monitor the game.");
    return unchecked((int)exitCode);
   }finally{FreeLibrary(module);}
  }
 }
 static int RunGameAsInvoker(){
  if(IsElevated())throw new IOException("Open MaddenNext27.exe normally, not with Run as administrator. Windows will ask separately for the temporary Madden setup.");
  if(!EngineMatchesInstall())throw new IOException("mainapp.exe does not match Patch 6 or this install's recorded modded executable.");
  CheckGameClosed();
  string docs=Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
  if(docs.Length==0)throw new IOException("Documents is unavailable.");
  string link=Path.Combine(docs,"Madden NFL 2005");
  if(Directory.GetFileSystemEntries(docs,"Madden NFL 2005").Length!=0)
   throw new IOException("An existing Documents folder or link would conflict with portable saves. Move it aside first.");
  string saves=Path.Combine(root,"Saves");
  Guid nonce=Guid.NewGuid();
  using(var current=Process.GetCurrentProcess())
  using(var ready=new EventWaitHandle(false,EventResetMode.ManualReset,SessionEvent(nonce,"Ready")))
  using(var done=new EventWaitHandle(false,EventResetMode.ManualReset,SessionEvent(nonce,"Done")))
  using(var helper=StartElevated("--prepare-game "+current.Id+" "+nonce.ToString("N"))){
   while(!ready.WaitOne(100)){
    if(helper.HasExited)throw new IOException("Temporary Madden registry setup did not complete. The game was not started.");
   }
   bool linked=false;
   try{
    if(helper.HasExited)throw new IOException("Temporary Madden registry setup stopped before the game could start.");
    CheckGameClosed();
    RepairDefaultMusicPath();
    Link(link,saves);linked=true;
    if(helper.HasExited)throw new IOException("Temporary Madden registry setup stopped before the game could start.");
    string combined=CombinedDigest(ReadReceipt());
    int result=combined!=null?StartGameWithInstalledMods(combined):Start("mainapp.exe","-launcher");
    foreach(var p in Process.GetProcessesByName("mainapp"))using(p)p.WaitForExit();
    return result;
   }finally{
    try{if(linked&&(File.GetAttributes(link)&FileAttributes.ReparsePoint)!=0)Directory.Delete(link,false);}
    finally{
     done.Set();
     helper.WaitForExit();
     if(helper.ExitCode!=0)throw new IOException("The Madden registry helper reported an error during shutdown.");
    }
   }
  }
 }
 [System.Runtime.InteropServices.DllImport("kernel32.dll",CharSet=System.Runtime.InteropServices.CharSet.Unicode)]
 static extern uint GetPrivateProfileInt(string section,string name,int fallback,string path);
 static bool Plain(string path,bool directory){
  if(directory?!Directory.Exists(path):!File.Exists(path))return false;
  return (File.GetAttributes(path)&FileAttributes.ReparsePoint)==0;
 }
 internal static string GameInstallDirectory(string path){
  // EA appends some relative defaults (including Music) directly to this value.
  return Path.GetFullPath(path).TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)+Path.DirectorySeparatorChar;
 }
 internal static bool RepairDefaultMusicPath(){
  string saves=Path.Combine(root,"Saves"), music=Path.Combine(root,"Music");
  string ini=Path.Combine(saves,"madden.ini");
  for(var folder=new DirectoryInfo(root);folder!=null;folder=folder.Parent)
   if((folder.Attributes&FileAttributes.ReparsePoint)!=0)return false;
  if(!Plain(saves,true)||!Plain(music,true)||!Plain(ini,false)||new FileInfo(ini).Length>65536)return false;
  var encoding=System.Text.Encoding.GetEncoding(28591);
  string text=encoding.GetString(File.ReadAllBytes(ini));
  if(text.IndexOf('\0')>=0)return false;
  var options=System.Text.RegularExpressions.Regex.Matches(text,
   "(?m)^MP3 Path String \\[1024\\][ \\t]*=[ \\t]*\"([^\"\\r\\n]*)\"[ \\t]*(?://[^\\r\\n]*)?\\r?$");
  if(options.Count!=1)return false;
  var value=options[0].Groups[1];
  string bad=GameInstallDirectory(root).TrimEnd(Path.DirectorySeparatorChar)+"Music";
  if(!String.Equals(value.Value,bad,StringComparison.OrdinalIgnoreCase))return false;
  // Keep the existing ANSI-encoded prefix exactly; only insert the separator.
  string corrected=value.Value.Insert(value.Length-"Music".Length,Path.DirectorySeparatorChar.ToString());
  string next=text.Substring(0,value.Index)+corrected+text.Substring(value.Index+value.Length);
  string temp=Path.Combine(saves,".m05-music-"+Guid.NewGuid().ToString("N")+".tmp");
  try{
   using(var f=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
    byte[] bytes=encoding.GetBytes(next);
    f.Write(bytes,0,bytes.Length);
   }
   File.Replace(temp,ini,null);
  }finally{if(File.Exists(temp))File.Delete(temp);}
  return true;
 }

 internal static bool PrepareBorderlessProfile(){
  // Never create a stock profile or choose a graphics device on the player's behalf.
  // Only normalize the known option of an existing profile for the installed mod.
  for(var folder=new DirectoryInfo(root);folder!=null;folder=folder.Parent)
   if((folder.Attributes&FileAttributes.ReparsePoint)!=0)return false;
  string config=Path.Combine(root,"MaddenDisplay.ini"),saves=Path.Combine(root,"Saves");
  string stock=Path.Combine(saves,"madden.ini");
  if(!Plain(config,false)||!Plain(saves,true)||!Plain(stock,false)||
     GetPrivateProfileInt("Display","Mode",0,config)!=3||new FileInfo(stock).Length>65536)
   return false;
  var receipt=ReadReceipt();
  string combined=CombinedDigest(receipt);
  if(combined!=null){
   // Never treat an optional ReShade d3d9.dll as an installed display mod.
   string dll;
   using(var verified=OpenVerifiedCombined(combined,out dll)){}
  }else{
   string dll=Path.Combine(root,"d3d9.dll");
   if(!Plain(dll,false))return false;
   object rows;
   if(receipt==null||!receipt.TryGetValue("files",out rows)||!(rows is object[]))return false;
   int matches=0;
   foreach(var row in (object[])rows){
    var entry=row as IDictionary<string,object>;
    if(Same(Field(entry,"path"),"d3d9.dll")&&Same(Field(entry,"owner"),"borderless-window")&&
       Same(Field(entry,"sha256"),Hash("d3d9.dll")))matches++;
   }
   if(matches!=1)return false;
  }
  var encoding=System.Text.Encoding.GetEncoding(28591);
  string contents=encoding.GetString(File.ReadAllBytes(stock));
  if(contents.IndexOf('\0')>=0)return false;
  var options=System.Text.RegularExpressions.Regex.Matches(contents,
   @"(?m)^(Windowed Mode \[Yes/No\][ \t]*=[ \t]*)(Yes|No)(?=[ \t]*(?://[^\r\n]*)?\r?$)");
  if(options.Count!=1 || options[0].Groups[2].Value!="No")return false;
  var value=options[0].Groups[2];
  string adjusted=contents.Substring(0,value.Index)+"Yes"+contents.Substring(value.Index+value.Length);
  string temp=Path.Combine(saves,".m05-profile-"+Guid.NewGuid().ToString("N")+".tmp");
  try{
   using(var f=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
    byte[] bytes=encoding.GetBytes(adjusted);
    f.Write(bytes,0,bytes.Length);
   }
   File.Replace(temp,stock,null);
  }finally{if(File.Exists(temp))File.Delete(temp);}
  return true;
 }
 [STAThread] static int Main(string[] args){
  bool patch=args.Length==1&&args[0]=="--patch";
  int parentId=0; Guid nonce=Guid.Empty;
  bool helper=args.Length==3&&args[0]=="--prepare-game"&&Int32.TryParse(args[1],out parentId)&&parentId>0&&
   Guid.TryParseExact(args[2],"N",out nonce)&&nonce!=Guid.Empty;
  try{
   if(args.Length!=0&&!patch&&!helper)throw new IOException("Unknown Madden launcher argument.");
   bool elevated=IsElevated();
   if(!patch&&!helper){
    if(elevated)throw new IOException("Open MaddenNext27.exe normally, not with Run as administrator.");
    if(XidiRuntime.UsesWrapper(root))XidiRuntime.RequireInstalled();
    bool firstLaunchOwner;
    using(var firstLaunchGate=new Mutex(true,@"Local\Madden05PortableFirstLaunch",out firstLaunchOwner)){
     if(!firstLaunchOwner)throw new IOException("A Madden launcher is already active.");
     if(!FirstLaunch(false))return 0;
     if(Process.GetProcessesByName("mainapp").Length==0)PrepareBorderlessProfile();
     return RunGameAsInvoker();
    }
   }
   if(!elevated){
    if(patch)return Elevate("--patch");
    throw new IOException("The temporary registry helper must be approved through Windows UAC.");
   }
   bool owner;
   using(var gate=new Mutex(true,@"Global\Madden05PortableSession",out owner)){
    if(!owner)throw new IOException("A Madden session is already active.");
    if(patch)ApplyOfficialPatch();
    else RunRegistryHelper(parentId,nonce);
   }
   return 0;
  }catch(System.ComponentModel.Win32Exception ex){
   if(ex.NativeErrorCode==1223&&!patch&&!helper)return 1; // User cancelled UAC.
   if(patch)File.WriteAllText(Path.Combine(root,"setup-error.txt"),ex.Message);
   else MessageBox.Show(ex.Message,"Madden NFL 2005",MessageBoxButtons.OK,MessageBoxIcon.Warning);
   return 1;
  }catch(Exception ex){
   if(patch)File.WriteAllText(Path.Combine(root,"setup-error.txt"),ex.Message);
   else MessageBox.Show(ex.Message,"Madden NFL 2005",MessageBoxButtons.OK,MessageBoxIcon.Warning);
   return 1;
  }
 }
}
