
using System;
using System.Reflection;
using System.IO;
using System.Collections;
using System.Collections.Generic;
using System.Web.Script.Serialization;
class FirstLaunchTests {
 static string root=Path.Combine(ScratchParent(),"m05-fl-"+Guid.NewGuid().ToString("N"));
 const BindingFlags flags=BindingFlags.Static|BindingFlags.NonPublic;
 static MethodInfo pending=typeof(Player).GetMethod("PendingTools",flags), path=typeof(Player).GetMethod("SafeExecutable",flags);
 static IList Items(){return (IList)pending.Invoke(null,null);}
 static void Count(int expected) {if(Items().Count!=expected)throw new Exception("Count mismatch: "+expected);}
 static void Reject(Action op){try{op();}catch(TargetInvocationException ex){if(ex.InnerException is IOException)return;throw;}throw new Exception("Accepted invalid fixture");}
 static void Put(object[] tools,object[] files) {
  File.WriteAllText(Path.Combine(root,"madden05-build.json"),new JavaScriptSerializer().Serialize(new { schemaVersion=1,recordKind="installation",firstLaunch=tools, files=files }));
 }
 static string ScratchParent(){
  string path=Path.GetFullPath(Path.GetTempPath());
  // .NET Framework's legacy MAX_PATH can be hit by sandbox-expanded temp paths.
  return path.Length<135?path:Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
 }
 static void CheckCleanup(){
  var expected=Path.GetFullPath(ScratchParent()).TrimEnd(Path.DirectorySeparatorChar);
  var actual=Path.GetFullPath(root);
  var name=Path.GetFileName(actual);
  Guid id;
  if(!String.Equals(Path.GetDirectoryName(actual),expected,StringComparison.OrdinalIgnoreCase)||
     !name.StartsWith("m05-fl-",StringComparison.Ordinal)||!Guid.TryParseExact(name.Substring(7),"N",out id)||
     (File.GetAttributes(actual)&FileAttributes.ReparsePoint)!=0)
   throw new IOException("Refusing to clean up unverified test fixture path.");
  // No recursive deletion or glob matching; permit only the files the fixture itself created.
  foreach(string file in new[]{ "madden05-build.json", "Madden 05 Display Settings.exe", "MaddenDisplay.ini", "d3d9.dll", @"Saves\madden.ini", markerPath }){
   if(String.IsNullOrEmpty(file))continue;
   string target=Path.Combine(actual,file);
   if(File.Exists(target)){
    if((File.GetAttributes(target)&FileAttributes.ReparsePoint)!=0)
     throw new IOException("Refusing to delete linked test fixture file.");
    File.Delete(target);
   }
  }
  string saves=Path.Combine(actual,"Saves");
  if(Directory.Exists(saves))Directory.Delete(saves,false);
  string music=Path.Combine(actual,"Music");
  if(Directory.Exists(music))Directory.Delete(music,false);
  Directory.Delete(actual,false);
 }
 static string markerPath;
 public static void Main(){
  Directory.CreateDirectory(root);
  try{ Run(); }
  finally{ CheckCleanup(); }
 }
 static void Run(){
  typeof(Player).GetField("root",flags).SetValue(null,root);
  Count(0); Put(new object[0],new object[0]); Count(0);
  string tool="Madden 05 Display Settings.exe";
  File.WriteAllText(Path.Combine(root,tool),"fixture only; never executed");
  string sha;
  using(var file=File.OpenRead(Path.Combine(root,tool))) using(var hash=System.Security.Cryptography.SHA256.Create())sha=BitConverter.ToString(hash.ComputeHash(file)).Replace("-","");
  var fileRow=new{path=tool,owner="test.mod",sha256=sha};
  var entry=new{modId="test.mod",version="1.0.0",target=tool,sha256=sha};
  Put(new object[]{entry},new object[]{fileRow});Count(1);
  object item=Items()[0];
  string marker=(string)item.GetType().GetField("Marker").GetValue(item);
  if(!String.Equals(Path.GetDirectoryName(marker),root,StringComparison.OrdinalIgnoreCase))
   throw new IOException("First-launch marker escaped fixture root.");
  markerPath=Path.GetFileName(marker);
  File.WriteAllText(marker,"");
  Count(0);
  var newEntry=new{modId="test.mod",version="1.0.1",target=tool,sha256=sha};
  Put(new object[]{newEntry},new object[]{fileRow});Count(1);
  Put(new object[]{entry},new object[]{new{path=tool,owner="other.mod",sha256=sha}});
  Reject(()=>pending.Invoke(null,null));
  Put(new object[]{entry},new object[]{fileRow,fileRow});
  Reject(()=>pending.Invoke(null,null));
  foreach(string value in new[]{@"..\test.exe",@"C:\test.exe","test.exe:stream.exe","CON.exe",@"folder.\test.exe","LPT1.dat.exe",@"\test.exe","test.cmd","play.exe","MaddenNext27.exe","mainapp.exe","patch.exe"})
   Reject(()=>path.Invoke(null,new object[]{value}));
  TestBorderlessProfile();
  TestPortableMusicPath();
  TestCombinedCatalogSelection();
  Console.WriteLine("PASS: missing/empty Vanilla receipt, valid first-launch setup, marker skips same version, new version prompts, owner and duplicates rejected, 11 unsafe/reserved executable cases rejected");
 }
 static void TestCombinedCatalogSelection(){
  const string hash="0123456789ABCDEFFEDCBA98765432100123456789ABCDEFFEDCBA9876543210";
  const string baseline="D809321038AEFA0E0CEBA439475820293F5DC17A5096A52D4F0E5DD4F133CFEB";
  var combined=new Dictionary<string,object>{{"path","MaddenMods.dll"},{"owner","borderless-window"},{"sha256",hash}};
  var legacy=new Dictionary<string,object>{{"path","d3d9.dll"},{"owner","borderless-window"},{"sha256",hash}};
  var reshade=new Dictionary<string,object>{{"path","d3d9.dll"},{"owner","user-reshade"},{"sha256",hash}};
  var otherOwner=new Dictionary<string,object>(combined);otherOwner["owner"]="unrelated";
  var mod=new Dictionary<string,object>{{"id","borderless-window"},{"manifestSha256",hash}};
  var doc=new Dictionary<string,object>{{"baselinePatchedMainappSha256",baseline},{"mods",new object[]{mod}}};
  var select=typeof(Player).GetMethod("CombinedDigest",flags);
  if(Player.CombinedDigest(null)!=null||Player.CombinedDigest(doc)!=null)
   throw new Exception("Vanilla profile unexpectedly selects combined runtime.");
  doc["files"]=new object[]{legacy};
  if(Player.CombinedDigest(doc)!=null)throw new Exception("Legacy profile unexpectedly selects combined runtime.");
  doc["files"]=new object[]{combined,reshade};
  if(Player.CombinedDigest(doc)!=hash)throw new Exception("Valid combined profile with ReShade was rejected.");
  foreach(object[] invalid in new[]{new object[]{combined,combined},new object[]{combined,legacy},new object[]{otherOwner}}){
   doc["files"]=invalid;
   Reject(()=>select.Invoke(null,new object[]{doc}));
  }
  doc["files"]=new object[]{combined};
  doc["mods"]=new object[0];
  Reject(()=>select.Invoke(null,new object[]{doc}));
  doc["mods"]=new object[]{mod,mod};
  Reject(()=>select.Invoke(null,new object[]{doc}));
  doc["mods"]=new object[]{mod};
  doc["baselinePatchedMainappSha256"]="not-patch-6";
  Reject(()=>select.Invoke(null,new object[]{doc}));
  Console.WriteLine("PASS: vanilla and legacy direct launch, valid combined catalog with optional ReShade, and invalid runtime receipts rejected.");
 }
 static void TestPortableMusicPath(){
  string saves=Path.Combine(root,"Saves"),music=Path.Combine(root,"Music"),ini=Path.Combine(saves,"madden.ini");
  Directory.CreateDirectory(saves);
  if(File.Exists(ini))File.Delete(ini);
  if(Player.GameInstallDirectory(root)!=root+Path.DirectorySeparatorChar||
     Player.GameInstallDirectory(root+Path.DirectorySeparatorChar)!=root+Path.DirectorySeparatorChar)
   throw new Exception("Wrong legacy Install Dir separator");
  if(Player.RepairDefaultMusicPath()||File.Exists(ini))throw new Exception("Fresh profile was created");
  string head="// keep \u00e9\r\nMP3 Path String [1024] = \"",tail="\"  // keep this\r\nMP3 Selection [Off/Sequential/Random] = Random\r\n";
  string bad=head+root+"Music"+tail;
  var enc=System.Text.Encoding.GetEncoding(28591);
  File.WriteAllBytes(ini,enc.GetBytes(bad));
  if(Player.RepairDefaultMusicPath())throw new Exception("Missing Music directory unexpectedly accepted");
  Directory.CreateDirectory(music);
  if(!Player.RepairDefaultMusicPath()||enc.GetString(File.ReadAllBytes(ini))!=head+music+tail||
     Player.RepairDefaultMusicPath())throw new Exception("Legacy music path did not normalize exactly once");
  foreach(string value in new[]{head+@"C:\Personal Music"+tail,bad+bad}){
   File.WriteAllBytes(ini,enc.GetBytes(value));
   if(Player.RepairDefaultMusicPath()||enc.GetString(File.ReadAllBytes(ini))!=value)
    throw new Exception("Custom or ambiguous audio path was changed");
  }
  Console.WriteLine("PASS: legacy Install Dir separator and exact existing music-path repair; custom and ambiguous paths preserved.");
 }

 static void TestBorderlessProfile(){
  string cfg=Path.Combine(root,"MaddenDisplay.ini"),dll=Path.Combine(root,"d3d9.dll"),saves=Path.Combine(root,"Saves");
  string ini=Path.Combine(saves,"madden.ini");
  Directory.CreateDirectory(saves);
  File.WriteAllText(cfg,"[Display]\r\nMode=3\r\n");
  File.WriteAllText(dll,"fixture bytes; never loaded");
  string sha;
  using(var stream=File.OpenRead(dll))
  using(var digest=System.Security.Cryptography.SHA256.Create())sha=BitConverter.ToString(digest.ComputeHash(stream)).Replace("-","");
  Put(new object[0],new object[]{new{path="d3d9.dll",owner="borderless-window",sha256=sha}});
  if(Player.PrepareBorderlessProfile()||File.Exists(ini))throw new Exception("Fresh stock profile was created.");
  const string stock="// preserve byte \u00e9\r\nWindowed Mode [Yes/No] = No  // keep this\r\nVideo Resolution = 1024";
  var enc=System.Text.Encoding.GetEncoding(28591);
  File.WriteAllBytes(ini,enc.GetBytes(stock));
  if(!Player.PrepareBorderlessProfile()||enc.GetString(File.ReadAllBytes(ini))!=stock.Replace("= No","= Yes")||Player.PrepareBorderlessProfile())
   throw new Exception("Wrong stock INI edit or not idempotent.");
  File.WriteAllText(cfg,"[Display]\r\nMode=0\r\n");
  File.WriteAllBytes(ini,enc.GetBytes(stock));
  if(Player.PrepareBorderlessProfile()||enc.GetString(File.ReadAllBytes(ini))!=stock)throw new Exception("Mod-disabled INI changed.");
  File.WriteAllText(cfg,"[Display]\r\nMode=3\r\n");
  Put(new object[0],new object[0]);
  if(Player.PrepareBorderlessProfile())throw new Exception("Untracked DLL triggered stock INI edit.");
  Put(new object[0],new object[]{new{path="d3d9.dll",owner="borderless-window",sha256=sha}});
  File.WriteAllBytes(ini,enc.GetBytes(stock+"\r\nWindowed Mode [Yes/No] = No"));
  if(Player.PrepareBorderlessProfile())throw new Exception("Ambiguous INI edited.");
  Console.WriteLine("PASS: repeat-launch changes only the stock Windowed Mode byte range, and skips clean, disabled, untracked or ambiguous profiles.");
 }
}
