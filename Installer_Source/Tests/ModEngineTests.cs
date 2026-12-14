using System; using System.Collections.Generic; using System.IO; using System.IO.Compression; using System.Text;
internal static class ModEngineTests {
 static byte[] B(string s) { return new UTF8Encoding(false).GetBytes(s); }
 static string Set(string file,byte[] bytes) { File.WriteAllBytes(file,bytes); return ModOperations.HashFile(file); }
 static void Reject(Action a) { try { a(); } catch(IOException) { return; } throw new Exception("Unexpected success"); }
 public static int Main() {
  string root=Path.Combine(Path.GetTempPath(), "madden-ops-"+Guid.NewGuid().ToString("N"));
  try { Run(root); return 0; }
  finally { string temp=Path.GetFullPath(Path.GetTempPath()).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar; if(Path.GetFullPath(root).StartsWith(temp,StringComparison.OrdinalIgnoreCase) && Path.GetFileName(root).StartsWith("Madden",StringComparison.Ordinal) && Directory.Exists(root)) Directory.Delete(root,true); }
 }
 static void Run(string root) {
  string stage=Path.Combine(root,"stage"); Directory.CreateDirectory(stage);
  string ini=Path.Combine(stage,"game.ini"), bin=Path.Combine(stage,"game.bin"), zip=Path.Combine(stage,"game.zip"), expected=Path.Combine(root,"expected.zip");
  string h1=Set(ini,B("root=1\r\n[Graphics]\nWidth=800\r\nHeight=600"));
  string h2=Set(Path.Combine(root,"expected.ini"),B("root=1\r\n[Graphics]\nWidth=1440\r\nHeight=600"));
  string h3=Set(bin,new byte[]{2,3,5});
  string h4=Set(Path.Combine(root,"expected.bin"),new byte[]{2,7,5});
  using(var z=ZipFile.Open(zip,ZipArchiveMode.Create)) { using(var s=z.CreateEntry("cfg/game.txt").Open()) { s.WriteByte(78); } using(var s=z.CreateEntry("keep").Open()) { s.WriteByte(23); } }
  File.Copy(zip,expected);
  using(var z=ZipFile.Open(expected,ZipArchiveMode.Update)) using(var s=z.GetEntry("cfg/game.txt").Open()) { s.SetLength(0); s.WriteByte(84); s.WriteByte(85); }
  var mod=new ModPackage {Id="test",Name="Test",Root=root};
  var asset=new ModAsset {Id="entry",Path="entry",Sha256=Set(Path.Combine(root,"entry"),new byte[]{84,85})};
  mod.Assets.Add("entry",asset);
  mod.Operations.Add(new ModOperation {Type="patchIni",Target="game.ini",ExpectedSha256=h1,ResultSha256=h2,Section="Graphics",Key="Width",Value="1440"});
  mod.Operations.Add(new ModOperation {Type="binaryPatch",Target="game.bin",ExpectedSha256=h3,ResultSha256=h4,Offset=1,BeforeHex="03",AfterHex="07"});
  mod.Operations.Add(new ModOperation {Type="archiveReplace",Target="game.zip",ExpectedSha256=ModOperations.HashFile(zip),ResultSha256=ModOperations.HashFile(expected),Entry="cfg/game.txt",Asset="entry"});
  mod.Operations.Add(new ModOperation {Type="addFile",Target="sub/entry",ExpectedSha256="absent",ResultSha256=asset.Sha256,Asset="entry"});
  ModOperations.VerifyAssets(new[]{mod}); ModOperations.VerifyBaselineTargets(stage,new[]{mod});
  if(ModOperations.HashFile(ini)!=h1) throw new Exception("dry-run mutation");
  ModOperations.ApplyAll(stage,new[]{mod},null,null);
  using(var z=ZipFile.OpenRead(zip)) using(var s=z.GetEntry("keep").Open()) if(s.ReadByte()!=23) throw new Exception("ZIP modified unrelated entry");
  Reject(()=>ModOperations.VerifyBaselineTargets(stage,new[]{mod})); Reject(()=>ModOperations.SafePath(stage,"../x")); Reject(()=>ModOperations.SafePath(stage,"nul.dat")); Reject(()=>ModOperations.SafePath(stage,"game.ini:name"));
  var scripted=new ModPackage {Id="script",Name="Script",Root=root}; scripted.Operations.Add(new ModOperation {Type="script"});
  Reject(()=>ModOperations.ApplyAll(stage,new[]{scripted},new HashSet<string>(StringComparer.OrdinalIgnoreCase){"SCRIPT"},null));
  // This fixture script is generated here; never execute a script loaded from a real package.
  string script = Path.Combine(root,"fixture.ps1");
  var scriptAsset=new ModAsset {Id="fixture",Path="fixture.ps1",Sha256=Set(script,B("[IO.File]::WriteAllBytes((Join-Path $env:MADDEN_MOD_STAGE 'output.dat'), [byte[]](84,85))"))};
  scripted.Assets.Add(scriptAsset.Id, scriptAsset);
  scripted.Operations[0].Asset=scriptAsset.Id;
  scripted.Operations[0].Targets.Add(new ModScriptTarget { Target="output.dat", ExpectedSha256="absent", ResultSha256=asset.Sha256 });
  using(var identity=System.Security.Principal.WindowsIdentity.GetCurrent()) {
   if (!new System.Security.Principal.WindowsPrincipal(identity).IsInRole(System.Security.Principal.WindowsBuiltInRole.Administrator)) {
    var trusted = new HashSet<string> { "script" };
    scriptAsset.Sha256=Set(script,B("[IO.File]::WriteAllBytes((Join-Path $env:MADDEN_MOD_STAGE 'output.dat'), [byte[]](84,85)); [IO.File]::WriteAllText((Join-Path $env:MADDEN_MOD_STAGE 'undeclared.txt'), 'extra')"));
    Reject(()=>ModOperations.ApplyAll(stage,new[]{scripted},trusted,null));
    if(File.Exists(Path.Combine(stage,"output.dat"))) throw new Exception("Unvalidated script output escaped scratch.");
    scriptAsset.Sha256=Set(script,B("[IO.File]::WriteAllBytes((Join-Path $env:MADDEN_MOD_STAGE 'output.dat'), [byte[]](84,85))"));
    ModOperations.ApplyAll(stage,new[]{scripted},trusted,null);
    if(ModOperations.HashFile(Path.Combine(stage,"output.dat"))!=asset.Sha256) throw new Exception("Trusted script did not install expected output.");
    Console.WriteLine("PASS: trusted script scratch, undeclared-output rejection, and verified copy-back.");
   } else Console.WriteLine("SKIP: authorized script fixture requires a non-elevated test process.");
  }
  TestBig(root,stage,"BIGF",false);
  TestBig(root,stage,"BIG4",true);
  Console.WriteLine("PASS: ZIP/INI/binary/addFile, non-target ZIP preservation, dry-run, drift, path safety, exact script trust gate.");
 }
 static void TestBig(string root, string stage, string magic, bool littleEndian) {
  string name=magic+".big", entry="entry.dat";
  string file=Path.Combine(stage,name), assetPath=Path.Combine(root,magic+".entry");
  string baseline=Set(file,BigFixture(magic,littleEndian,false,false));
  string result=Set(Path.Combine(root,magic+".expected"),BigFixture(magic,littleEndian,true,false));
  var mod=new ModPackage {Id="big",Name="BIG fixture",Root=root};
  mod.Assets.Add("asset",new ModAsset {Id="asset",Path=magic+".entry",Sha256=Set(assetPath,new byte[]{10,11,12})});
  var op=new ModOperation {Type="archiveReplace",Target=name,Entry=entry,Asset="asset",ExpectedSha256=baseline,ResultSha256=baseline};
  mod.Operations.Add(op);
  Reject(()=>ModOperations.ApplyAll(stage,new[]{mod},null,null));
  if(ModOperations.HashFile(file)!=baseline) throw new Exception("BIG output mismatch mutated original.");
  op.ResultSha256=result;
  ModOperations.ApplyAll(stage,new[]{mod},null,null);
  if(ModOperations.HashFile(file)!=result) throw new Exception("BIG did not preserve independently constructed bytes.");
  op.ExpectedSha256=Set(file,BigFixture(magic,littleEndian,false,true));
  Reject(()=>ModOperations.ApplyAll(stage,new[]{mod},null,null));
  if(ModOperations.HashFile(file)!=op.ExpectedSha256) throw new Exception("Malformed BIG was mutated.");
  Console.WriteLine("PASS: " + magic + " member replacement, alignment, preservation, atomic hash failure and duplicate rejection.");
 }

 static byte[] BigFixture(string magic, bool littleEndian, bool replaced, bool duplicate) {
  using(var stream=new MemoryStream()) {
   var fourCc=B(magic); stream.Write(fourCc,0,fourCc.Length);
   BigNumber(stream,replaced ? 74 : 70,littleEndian);
   BigNumber(stream,2,false); BigNumber(stream,64,false);
   BigNumber(stream,64,false); BigNumber(stream,replaced ? 3 : 2,false);
   var a=B("entry.dat\0"); stream.Write(a,0,a.Length);
   BigNumber(stream,replaced ? 72 : 68,false); BigNumber(stream,1,false);
   var b=B(duplicate ? "ENTRY.DAT\0" : "keep.dat\0"); stream.Write(b,0,b.Length);
   stream.Position=63; stream.WriteByte(91); // Preserve directory-to-data metadata.
   stream.WriteByte(10); stream.WriteByte(11);
   if(replaced) { stream.WriteByte(12); stream.WriteByte(0); stream.WriteByte(0); stream.WriteByte(0); }
   stream.WriteByte(92); stream.WriteByte(93); // Preserve original inter-member gap bytes.
   stream.WriteByte(77); stream.WriteByte(94); // Preserve other payload and trailing marker.
   return stream.ToArray();
  }
 }

 static void BigNumber(Stream stream, int value, bool littleEndian) {
  for(int i=0;i<4;i++) stream.WriteByte((byte)(value >> (8*(littleEndian ? i : 3-i))));
 }
}
