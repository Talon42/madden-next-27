using System;
using System.IO;
using System.Drawing;
using System.Windows.Forms;
using System.Reflection;
using System.Diagnostics;
using System.Threading.Tasks;

class Window : Form {
 readonly Color navy=Color.FromArgb(19,27,60), blue=Color.FromArgb(51,62,188), gray=Color.FromArgb(82,92,120);
 TextBox source,parent,name;
 readonly BundledCatalog bundled=new BundledCatalog();
 Button action;
 Label status,preview;
 ProgressBar bar;
 string done;
 bool busy;
 [STAThread] static void Main(){
  Application.EnableVisualStyles();
  Application.SetCompatibleTextRenderingDefault(false);
  Application.Run(new Window());
 }
 Label TextAt(string text,int y,int height,float size,Color color,bool bold=false){
  var l=new Label{Text=text,ForeColor=color,Font=new Font("Segoe UI",size,bold?FontStyle.Bold:FontStyle.Regular),AutoEllipsis=true};
  l.SetBounds(446,y,440,height);Controls.Add(l);return l;
 }
 Button MakeButton(string text,int x,int y,int w,int h,bool primary){
  var b=new Button{Text=text,FlatStyle=FlatStyle.Flat,BackColor=primary?blue:Color.FromArgb(234,237,251),
   ForeColor=primary?Color.White:blue,Font=new Font("Segoe UI",10,FontStyle.Bold),Cursor=Cursors.Hand};
  b.FlatAppearance.BorderSize=0;
  b.SetBounds(x,y,w,h);Controls.Add(b);return b;
 }
 TextBox Field(string title,int y,bool browse){
  TextAt(title,y,23,10,navy,true);
  var t=new TextBox{Font=new Font("Segoe UI",11),ForeColor=navy,AccessibleName=title};
  t.SetBounds(448,y+27,browse?328:434,30);Controls.Add(t);
  if(browse){
   var b=MakeButton("Browse...",787,y+24,95,33,false);
   b.Click+=delegate{
    using(var dialog=new FolderBrowserDialog{Description=title,SelectedPath=t.Text,ShowNewFolderButton=t!=source}){
     if(dialog.ShowDialog(this)==DialogResult.OK)t.Text=dialog.SelectedPath;
    }
   };
  }
  return t;
 }
 public Window(){
  string release=Setup.ReleaseVersion(Assembly.GetExecutingAssembly());
  Text="MaddenNext27 | Portable Setup | v"+release;
  Font=new Font("Segoe UI",9);
  BackColor=Color.White;
  FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;
  StartPosition=FormStartPosition.CenterScreen;
  AutoScaleDimensions=new SizeF(96,96);AutoScaleMode=AutoScaleMode.Dpi;
  ClientSize=new Size(922,565);
  using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("cover.png"))
  using(var photo=Image.FromStream(stream)){
   var art=new PictureBox{Image=new Bitmap(photo),SizeMode=PictureBoxSizeMode.Zoom,BackColor=Color.White};
   art.SetBounds(0,0,410,565);Controls.Add(art);
  }
  TextAt("MADDEN NEXT 27    /    PC    /    v"+release+"",29,22,9,blue,true);
  TextAt("Portable setup",51,53,25,navy,true);
  TextAt("Select the folder with all three US disc images.\nOfficial Patch 6 is included in this installer.",108,47,10,gray);
  source=Field("Game media folder",163,true);
  parent=Field("Install location",238,true);
  name=Field("New game folder name",313,false);
  preview=TextAt("",367,31,9,gray);
  TextAt("Setup installs all included mods automatically.",407,33,10,gray);
  status=TextAt("Choose your media folder to begin.",449,37,10,navy);
  bar=new ProgressBar{Maximum=100,Style=ProgressBarStyle.Continuous};
  bar.SetBounds(448,488,434,6);Controls.Add(bar);
  action=MakeButton("Install game",448,510,434,40,true);
  action.Click+=async delegate{await Run();};
  source.TextChanged+=delegate{action.Text="Install game";Report("Setup will verify the discs and included patch.",0);};
  parent.TextChanged+=delegate{Preview();};name.TextChanged+=delegate{Preview();};
  name.Text="MaddenNext27";
  AcceptButton=action;
  FormClosing+=delegate(object s,FormClosingEventArgs e){if(busy){e.Cancel=true;MessageBox.Show(this,"Please wait for the current operation to finish.");}};
 }
 protected override void Dispose(bool disposing){
  if(disposing)bundled.Dispose();
  base.Dispose(disposing);
 }
 void Preview(){preview.Text=parent.Text.Length==0?"Choose a parent folder. Setup will create the game folder.":parent.Text.TrimEnd('\\')+"\\"+name.Text;}
 void Report(string text,int percent){
  if(InvokeRequired){BeginInvoke(new Action<string,int>(Report),text,percent);return;}
  status.Text=text;bar.Value=percent;
 }
 async Task Run(){
  if(busy)return;
  if(done!=null){Process.Start("explorer.exe","\""+done+"\"");return;}
  busy=true;
  foreach(Control c in Controls)if(c is Button||c is TextBox)c.Enabled=false;
  try{
   string path=Setup.Destination(parent.Text.Trim().Trim('"'),name.Text);
   string root=source.Text.Trim().Trim('"');

   Report("Checking the mod catalog and assets...",0);
   var planned=await Task.Run(()=>{
    string catalog=bundled.Open(Assembly.GetExecutingAssembly());
    return ModInstall.Prepare(catalog,InstallProfile.Full,null,null,true);
   });
   Report("Searching subfolders for official media...",0);
   var files=await Task.Run(()=>Setup.Find(root,Report));
   if (Setup.NeedsXidiRuntime(planned) && !XidiRuntime.Installed()) {
    if (MessageBox.Show(this,
        "Xbox controller support needs a newer Microsoft Visual C++ x86 runtime. Install the verified Microsoft prerequisite now?",
        "Controller prerequisite",MessageBoxButtons.YesNo,MessageBoxIcon.Information)!=DialogResult.Yes) {
     Report("Install stopped before creating the game folder.",0);
     return;
    }
    Report("Installing the Microsoft Visual C++ x86 runtime...",80);
    await Task.Run(()=>XidiRuntime.Install(Assembly.GetExecutingAssembly(),bundled.Root));
   }
   await Task.Run(()=>Setup.InstallPlanned(files,path,planned,Report));
   done=path;Report("Installation complete. Start the game with "+Setup.LauncherName+".",100);
   action.Text="Open game folder";
  }catch(Exception ex){
   Report("Setup stopped. Check the details and try again.",0);
   MessageBox.Show(this,ex.Message,"Portable setup",MessageBoxButtons.OK,MessageBoxIcon.Warning);
  }finally{
   busy=false;
   foreach(Control c in Controls)if(c is Button||c is TextBox)c.Enabled=done==null||c==action;
  }
 }
}
