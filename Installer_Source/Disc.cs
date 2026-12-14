using System;
using System.IO;
using System.Text;
public class Disc : IDisposable {
 FileStream file;
 bool joliet;
 byte[] sector = new byte[2048];
 public Disc(string path){file=File.OpenRead(path);}
 public void Dispose(){file.Dispose();}
 void Read(int block){
  file.Position=2352L*block+16;
  if(file.Read(sector,0,2048)!=2048)throw new EndOfStreamException();
 }
 public void Scan(string dest, System.Collections.Generic.HashSet<string> wanted){
  Read(16);
  if(Encoding.ASCII.GetString(sector,1,5)!="CD001")throw new InvalidDataException();
  for(int i=17;i<24;i++){
   Read(i);
   if(sector[0]==255){Read(16);break;}
   if(sector[0]==2){joliet=true;break;}
  }
  Walk("",BitConverter.ToInt32(sector,158),BitConverter.ToInt32(sector,166),dest,wanted);
 }
 void Walk(string root,int start,int size,string dest,System.Collections.Generic.HashSet<string> wanted){
  if(root.Length>240||size<0||size>16777216)throw new InvalidDataException();
  for(int i=0;i<size;i+=2048){
   Read(start+i/2048);
   var d=(byte[])sector.Clone();
   for(int p=0;p<2048&&d[p]!=0;p+=d[p]){
    int n=d[p+32];
    if(n==1&&d[p+33]<2)continue;
    string name=(joliet?Encoding.BigEndianUnicode:Encoding.ASCII).GetString(d,p+33,n).Split(';')[0].TrimEnd('.');
    if(name.Length==0||name.IndexOfAny(Path.GetInvalidFileNameChars())>=0||name.Trim()!=name)throw new InvalidDataException(name);
    string path=Path.Combine(root,name);
    int block=BitConverter.ToInt32(d,p+2),len=BitConverter.ToInt32(d,p+10);
    if((d[p+25]&2)!=0){Walk(path,block,len,dest,wanted);continue;}
    if(!wanted.Remove(path) && !(wanted.Contains(@"Support\*.* /s") && path.StartsWith(@"Support\",StringComparison.OrdinalIgnoreCase)))continue;
    if(String.IsNullOrEmpty(dest))continue;
    string target=Path.Combine(dest,path);
    Directory.CreateDirectory(Path.GetDirectoryName(target));
    using(var output=new FileStream(target,FileMode.CreateNew,FileAccess.Write))
     for(int j=0;j<len;j+=2048){Read(block+j/2048);output.Write(sector,0,Math.Min(2048,len-j));}
   }
  }
 }
}
