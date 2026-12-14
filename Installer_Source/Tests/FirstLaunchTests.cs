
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
  foreach(string file in new[]{ "madden05-build.json", "Madden 05 Display Settings.exe", markerPath }){
   if(String.IsNullOrEmpty(file))continue;
   string target=Path.Combine(actual,file);
   if(File.Exists(target)){
    if((File.GetAttributes(target)&FileAttributes.ReparsePoint)!=0)
     throw new IOException("Refusing to delete linked test fixture file.");
    File.Delete(target);
   }
  }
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
  foreach(string value in new[]{@"..\test.exe",@"C:\test.exe","test.exe:stream.exe","CON.exe",@"folder.\test.exe","LPT1.dat.exe",@"\test.exe","test.cmd","play.exe","mainapp.exe","patch.exe"})
   Reject(()=>path.Invoke(null,new object[]{value}));
  Console.WriteLine("PASS: missing/empty Vanilla receipt, valid first-launch setup, marker skips same version, new version prompts, owner and duplicates rejected, 11 unsafe/reserved executable cases rejected");
 }
}
