using System;
using System.IO;
using System.Security.Cryptography;
class XidiIniPinFixture {
 static string Sha(byte[] b) {
  using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","");
 }
 static int Main(string[] a){
  byte[] bytes=File.ReadAllBytes(a[0]);
  string ini=System.Text.Encoding.GetEncoding(28591).GetString(bytes);
  string nl=ini.Contains("[Log]\r\n")?"\r\n":"\n";
  if(!ini.Contains("[Log]"+nl+"Enabled = no") || !Player.SupportedXidiIni(Sha(bytes)))return 1;
  var old=System.Text.Encoding.GetEncoding(28591).GetBytes(ini.Replace("[Log]"+nl+"Enabled = no","[Log]"+nl+"Enabled = yes"));
  if(!Player.SupportedXidiIni(Sha(old)))return 2;
  var changed=System.Text.Encoding.GetEncoding(28591).GetBytes(ini.Replace("ButtonA = Button(1)","ButtonA = Button(2)"));
  if(Player.SupportedXidiIni(Sha(changed))||Player.SupportedXidiIni(null))return 3;
  Console.WriteLine("PASS: logging-off and logging-on configurations select the same Xidi path; a changed button binding is rejected.");
  return 0;
 }
}
