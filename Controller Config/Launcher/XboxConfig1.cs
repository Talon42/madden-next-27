using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;

// Prototype only. Patch data in the exact child started by the first-party launcher.
// Does not attach to another process or change any executable, save, or driver.
internal static class XboxConfig1 {
 const int GenericDefinitionRva=0x4b4d90, ActiveDeviceTablesRva=0x52b810, NativeSize=240, DeviceSlots=19;
 static readonly int[] Offsets={4,16,88,100,112,148,160,220};
 static readonly byte[] Old={9,8,1,0,2,6,7,2}, New={7,6,0,2,1,8,9,5};
 [DllImport("kernel32.dll",SetLastError=true)] static extern IntPtr OpenProcess(uint rights,bool inherit,int id);
 [DllImport("kernel32.dll",SetLastError=true)] static extern bool CloseHandle(IntPtr h);
 [DllImport("kernel32.dll",SetLastError=true)] static extern bool ReadProcessMemory(IntPtr h,IntPtr a,byte[] d,UIntPtr n,out UIntPtr bytes);
 [DllImport("kernel32.dll",SetLastError=true)] static extern bool WriteProcessMemory(IntPtr h,IntPtr a,byte[] d,UIntPtr n,out UIntPtr bytes);

 [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
 struct ModuleEntry {
  public uint size, moduleId, processId, globalUsage, processUsage;
  public IntPtr imageBase;
  public uint imageSize;
  public IntPtr module;
  [MarshalAs(UnmanagedType.ByValTStr,SizeConst=256)] public string name;
  [MarshalAs(UnmanagedType.ByValTStr,SizeConst=260)] public string path;
 }
 [DllImport("kernel32.dll",SetLastError=true)]
 static extern IntPtr CreateToolhelp32Snapshot(uint flags,uint processId);
 [DllImport("kernel32.dll",EntryPoint="Module32FirstW",CharSet=CharSet.Unicode,ExactSpelling=true,SetLastError=true)]
 static extern bool Module32First(IntPtr snapshot,ref ModuleEntry module);
 internal static bool TryGetImage(int pid,out IntPtr imageBase,out string path,out int error){
  imageBase=IntPtr.Zero;path=null;error=0;
  IntPtr snapshot=CreateToolhelp32Snapshot(0x18,(uint)pid);
  if(snapshot==new IntPtr(-1)){error=Marshal.GetLastWin32Error();return false;}
  try {
   var entry=new ModuleEntry{size=(uint)Marshal.SizeOf(typeof(ModuleEntry))};
   if(!Module32First(snapshot,ref entry)){error=Marshal.GetLastWin32Error();return false;}
   if(entry.processId!=(uint)pid||entry.imageBase==IntPtr.Zero||String.IsNullOrEmpty(entry.path)){error=13;return false;}
   imageBase=entry.imageBase;path=entry.path;return true;
  } finally {CloseHandle(snapshot);}
 }

 static byte[] Read(IntPtr h,IntPtr a,int n){
  var d=new byte[n];UIntPtr got;return ReadProcessMemory(h,a,d,(UIntPtr)n,out got)&&got.ToUInt64()==(ulong)n?d:null;
 }
 static bool Write(IntPtr h,IntPtr a,byte v){
  UIntPtr got;return WriteProcessMemory(h,a,new[]{v},(UIntPtr)1,out got)&&got.ToUInt64()==1;
 }
 static bool GenericLayout(byte[] b){
  if(b==null||b.Length!=NativeSize)return false;
  // 14 button rows, then two unused slots and four analog-axis rows.
  var id=new byte[]{9,8,13,14,15,16,3,1,0,2,4,5,6,7};
  for(int i=0;i<20;i++){
   int k=i*12;uint type=BitConverter.ToUInt32(b,k);
   if(i<14 && (type!=1||BitConverter.ToUInt32(b,k+4)!=id[i]||BitConverter.ToUInt32(b,k+8)!=0))return false;
   if((i==14||i==15)&&(type!=0||BitConverter.ToUInt32(b,k+4)!=0||BitConverter.ToUInt32(b,k+8)!=0))return false;
   if(i>=16 && (type!=2||BitConverter.ToUInt32(b,k+4)>7||BitConverter.ToUInt32(b,k+8)>1))return false;
  }
  return BitConverter.ToUInt32(b,220)==2 && BitConverter.ToUInt32(b,224)==0 && BitConverter.ToUInt32(b,232)==6 && BitConverter.ToUInt32(b,236)==1;
 }
 static bool Same(byte[] a,byte[] b){
  if(a==null||b==null||a.Length!=b.Length)return false;
  for(int i=0;i<a.Length;i++)if(a[i]!=b[i])return false;
  return true;
 }
 static bool Apply(IntPtr h,IntPtr b,out int count){
  count=0;
  IntPtr primary=IntPtr.Add(b,GenericDefinitionRva);
  var before=Read(h,primary,NativeSize);if(!GenericLayout(before))return false;
  var active=Read(h,IntPtr.Add(b,ActiveDeviceTablesRva),4*DeviceSlots);if(active==null)return false;
  var targets=new List<IntPtr>{primary};
  for(int i=0;i<DeviceSlots;i++){
   uint raw=BitConverter.ToUInt32(active,4*i);
   if(raw<0x10000u)continue;
   var a=new IntPtr((long)raw);
   if(!targets.Contains(a)&&Same(before,Read(h,a,NativeSize)))targets.Add(a);
  }
  // Validation and writes are limited to the generic table and exact active copies.
  var done=new List<KeyValuePair<IntPtr,byte>>();
  try {
   foreach(IntPtr t in targets){
    if(!Same(before,Read(h,t,NativeSize)))throw new IOException("Native config changed during verification.");
    for(int i=0;i<Offsets.Length;i++){
     IntPtr field=IntPtr.Add(t,Offsets[i]);
     if(!Write(h,field,New[i]))throw new IOException("Game did not accept a Config 1 field.");
     done.Add(new KeyValuePair<IntPtr,byte>(field,Old[i]));
    }
    var expected=(byte[])before.Clone();for(int i=0;i<Offsets.Length;i++)expected[Offsets[i]]=New[i];
    if(!Same(expected,Read(h,t,NativeSize)))throw new IOException("Config 1 reread did not match.");
   }
   count=targets.Count;
   return true;
  } catch {
   for(int i=done.Count-1;i>=0;i--)Write(h,done[i].Key,done[i].Value);
   throw;
  }
 }

 internal static bool XidiDigitalLayout(byte[] table) {
  if(table==null||table.Length!=NativeSize)return false;
  int[] stock={9,8,13,14,15,16,3,1,0,2,4,5,6,7};
  for(int i=0;i<20;i++){
   int k=12*i;uint kind=BitConverter.ToUInt32(table,k);
   uint key=BitConverter.ToUInt32(table,k+4), flip=BitConverter.ToUInt32(table,k+8);
   if (i<14 && (kind!=1||key!=(uint)stock[i]||flip!=0))return false;
   if (i>=14&&i<16&&(kind!=0||key!=0||flip!=0))return false;
   if (i>=16&&(kind!=2||key>7||flip>1))return false;
  }
  return BitConverter.ToUInt32(table,196)==0 && BitConverter.ToUInt32(table,200)==0 &&
         BitConverter.ToUInt32(table,208)==1 && BitConverter.ToUInt32(table,212)==1;
 }
 static bool ApplyXidi(IntPtr h,IntPtr b,out string why) {
  why="waiting for the Xidi gamepad descriptor";
  byte[] header=Read(h,IntPtr.Add(b,0xa51460),16);
  if(header==null)return false;
  uint devices=BitConverter.ToUInt32(header,0), descriptors=BitConverter.ToUInt32(header,8);
  if(devices!=3||descriptors<0x10000u||BitConverter.ToUInt32(header,12)!=8)return false;
  int slot=-1;
  for(int i=0;i<3;i++){
   var d=Read(h,new IntPtr((long)descriptors+i*48),48);
   if(d==null||BitConverter.ToUInt32(d,0)!=(uint)i)return false;
   if(BitConverter.ToUInt32(d,32)!=0x0001ffff)continue;
   uint caps=BitConverter.ToUInt32(d,36);
   if(slot!=-1||caps!=0x0004000a){why="unexpected gamepad capabilities 0x"+caps.ToString("X8");return false;}
   slot=i;
  }
  if(slot<0)return false;
  byte[] address=Read(h,IntPtr.Add(b,ActiveDeviceTablesRva+4*slot),4);
  uint p=address==null?0:BitConverter.ToUInt32(address,0);
  if(p<0x10000){why="Xidi mapping table has not been selected";return false;}
  IntPtr target=new IntPtr((long)p);
  var before=Read(h,target,NativeSize);
  if(!XidiDigitalLayout(before)){
   why="Xidi mapping table did not match stock Config 1";
   if(before!=null){
    var fields=new string[20];
    for(int i=0;i<20;i++)fields[i]=BitConverter.ToUInt32(before,12*i)+"/"+BitConverter.ToUInt32(before,12*i+4)+"/"+BitConverter.ToUInt32(before,12*i+8);
    why+=" ("+String.Join(",",fields)+")";
   }
   return false;
  }
  // The engine selects the generic pad defaults again on mode entry. Patch its
  // two verified generic defaults as well as the current per-device copy.
  var targets=new Dictionary<IntPtr,byte[]>();
  targets.Add(target,before);
  foreach(int rva in new[]{0x4b4d90,0x4b5420}){
   IntPtr preset=IntPtr.Add(b,rva);
   if(targets.ContainsKey(preset))continue;
   byte[] src=Read(h,preset,NativeSize);
   if(!XidiDigitalLayout(src)){why="generic Config 1 defaults did not match the expected stock template";return false;}
   targets.Add(preset,src);
  }
  var done=new List<KeyValuePair<IntPtr,byte>>();
  try {
   foreach(var row in targets)if(!Same(row.Value,Read(h,row.Key,NativeSize))){
     why="game reloaded Config 1 while the mapping was being verified";
     return false;
   }
   foreach(var row in targets){
    for(int i=0;i<Offsets.Length-1;i++){
      int off=Offsets[i];
      IntPtr field=IntPtr.Add(row.Key,off);
      if(!Write(h,field,New[i]))throw new IOException("Xidi map rejected Config 1 byte.");
      done.Add(new KeyValuePair<IntPtr,byte>(field,row.Value[off]));
    }
    byte[] expected=(byte[])row.Value.Clone();
    for(int i=0;i<Offsets.Length-1;i++) expected[Offsets[i]]=New[i];
    byte[] read=Read(h,row.Key,NativeSize);
    // The game may choose a different Playmaker axis during initialization.
    // Require an exact match for all 16 digital rows without touching axes.
    if(read==null || !SameDigital(expected,read))throw new IOException("Xidi Config 1 did not verify.");
   }
   return true;
  } catch {
   for(int i=done.Count-1;i>=0;i--)Write(h,done[i].Key,done[i].Value);
   throw;
  }
 }
 static bool SameDigital(byte[] expected,byte[] read){
  for(int i=0;i<16*12;++i)if(expected[i]!=read[i])return false;
  return true;
 }
 internal static string TryApply(Process p,string expectedPath,bool squareXidi=false){
  int pid=p.Id;
  IntPtr h=OpenProcess(0x438,false,pid);
  if(h==IntPtr.Zero)return "Native defaults skipped: child process unavailable (Win32 "+Marshal.GetLastWin32Error()+").";
  try{
   var timer=Stopwatch.StartNew();
   string waiting="waiting for game image";
   while(timer.ElapsedMilliseconds<22000 && !p.HasExited){
    IntPtr imageBase;string actual;int error;
    if(TryGetImage(pid,out imageBase,out actual,out error)){
     if(!String.Equals(Path.GetFullPath(actual),expectedPath,StringComparison.OrdinalIgnoreCase))
      return "Native defaults skipped: unexpected child image.";
     int n;
     if(squareXidi){
      if(ApplyXidi(h,imageBase,out waiting))return "Verified square-corrected Xidi Config 1 in default templates and active map; analog mappings unchanged.";
     }else{
      if(Apply(h,imageBase,out n))return "Verified approved shared Xbox Config 1 (L3 left/R3 right, Playmaker native slots 5/6); generic table count "+n+".";
      waiting="supported Config 1 runtime table not ready";
     }
    }else waiting="waiting for child module (Win32 "+error+")";
    Thread.Sleep(50);
   }
   return "Native defaults skipped: "+waiting+(p.HasExited?"; child exited.":"; startup timed out.");
  }catch(Exception ex){return "Native defaults unchanged after failure: "+ex;}
  finally{CloseHandle(h);}
 }
}
