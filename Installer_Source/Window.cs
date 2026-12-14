using System;
using System.IO;
using System.Drawing;
using System.Windows.Forms;
using System.Reflection;
using System.Diagnostics;
using System.Threading.Tasks;

class Window : Form {
 readonly Color navy=Color.FromArgb(19,27,60), blue=Color.FromArgb(51,62,188), gray=Color.FromArgb(82,92,120);
 TextBox source,parent,name,custom,trust;
 ComboBox profile;
 Button action,planButton,chooseButton;
 Label status,preview;
 ProgressBar bar;
 string[] files;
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
  Text="Madden NFL 2005  |  Portable Setup";
  Font=new Font("Segoe UI",9);
  BackColor=Color.White;
  FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;
  StartPosition=FormStartPosition.CenterScreen;
  AutoScaleDimensions=new SizeF(96,96);AutoScaleMode=AutoScaleMode.Dpi;
  ClientSize=new Size(922,735);
  using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("cover.png"))
  using(var photo=Image.FromStream(stream)){
   var art=new PictureBox{Image=new Bitmap(photo),SizeMode=PictureBoxSizeMode.Zoom,BackColor=Color.White};
   art.SetBounds(0,0,410,735);Controls.Add(art);
  }
  TextAt("MADDEN NFL 2005    /    PC",29,22,9,blue,true);
  TextAt("Portable setup",51,53,25,navy,true);
  TextAt("Select the folder containing all three US disc images and\nPatch 6. Setup searches its subfolders automatically.",108,47,10,gray);
  source=Field("Game media folder",163,true);
  parent=Field("Install location",238,true);
  name=Field("New game folder name",313,false);
  preview=TextAt("",367,31,9,gray);
  TextAt("Installation profile",404,22,10,navy,true);
  profile=new ComboBox{DropDownStyle=ComboBoxStyle.DropDownList,AccessibleName="Installation profile"};
  profile.Items.AddRange(new object[]{"Vanilla Portable","Core Only","Full","Custom"});
  profile.SelectedIndex=0;profile.SetBounds(448,428,434,28);Controls.Add(profile);
  custom=new TextBox{AccessibleName="Selected mod IDs",ReadOnly=true};
  custom.SetBounds(448,469,290,28);Controls.Add(custom);
  chooseButton=MakeButton("Choose mods...",748,468,134,30,false);
  chooseButton.Click+=delegate{ChooseMods();};
  TextAt("Trusted script IDs (only after reviewing the scripts)",507,21,9,gray);
  trust=new TextBox{AccessibleName="Trusted script IDs"};
  trust.SetBounds(448,529,434,28);Controls.Add(trust);
  status=TextAt("Choose your media folder to begin.",578,49,10,navy);
  bar=new ProgressBar{Maximum=100,Style=ProgressBarStyle.Continuous};
  bar.SetBounds(448,631,434,6);Controls.Add(bar);
  planButton=MakeButton("Dry run",448,657,128,47,false);
  action=MakeButton("Install game",586,657,296,47,true);
  action.Click+=async delegate{await Run(false);};
  planButton.Click+=async delegate{await Run(true);};
  profile.SelectedIndexChanged+=delegate{RefreshChoices();};
  RefreshChoices();
  source.TextChanged+=delegate{files=null;action.Text="Install game";Report("Setup will verify the discs and patch before installing.",0);};
  parent.TextChanged+=delegate{Preview();};name.TextChanged+=delegate{Preview();};
  name.Text="Madden NFL 2005";
  AcceptButton=action;
  FormClosing+=delegate(object s,FormClosingEventArgs e){if(busy){e.Cancel=true;MessageBox.Show(this,"Please wait for the current operation to finish.");}};
 }
 void Preview(){preview.Text=parent.Text.Length==0?"Choose a parent folder. Setup will create the game folder.":parent.Text.TrimEnd('\\')+"\\"+name.Text;}
 void Report(string text,int percent){
  if(InvokeRequired){BeginInvoke(new Action<string,int>(Report),text,percent);return;}
  status.Text=text;bar.Value=percent;
 }
 void RefreshChoices(){
  bool select=profile.SelectedIndex==(int)InstallProfile.Custom;
  custom.Enabled=chooseButton.Enabled=select&&!busy&&done==null;
  trust.Enabled=profile.SelectedIndex!=(int)InstallProfile.VanillaPortable&&!busy&&done==null;
 }
 void ChooseMods(){
  try{
   var chosen=new System.Collections.Generic.HashSet<string>(ModInstall.ParseList(custom.Text),StringComparer.OrdinalIgnoreCase);
   var packages=ModPlanner.Discover(ModInstall.DefaultCatalog());
   using(var modal=new Form{Text="Choose mods",Width=620,Height=510,ShowInTaskbar=false,StartPosition=FormStartPosition.CenterParent}){
    var list=new ListView{View=View.Details,CheckBoxes=true,FullRowSelect=true,Dock=DockStyle.Fill};
    list.Columns.Add("Mod",275);list.Columns.Add("Type",85);list.Columns.Add("Version",85);
    list.BeginUpdate();
    foreach(var mod in packages){
     var row=new ListViewItem(mod.Name+" ("+mod.Id+")"){Tag=mod.Id,Checked=chosen.Contains(mod.Id)};
     row.SubItems.Add(mod.Category);row.SubItems.Add(mod.Version);list.Items.Add(row);
    }
    list.EndUpdate();
    var footer=new FlowLayoutPanel{Dock=DockStyle.Bottom,FlowDirection=FlowDirection.RightToLeft,Height=41,Padding=new Padding(5)};
    var apply=new Button{Text="Use selection",DialogResult=DialogResult.OK,AutoSize=true};
    var cancel=new Button{Text="Cancel",DialogResult=DialogResult.Cancel,AutoSize=true};
    footer.Controls.Add(cancel);footer.Controls.Add(apply);modal.Controls.Add(list);modal.Controls.Add(footer);
    modal.AcceptButton=apply;modal.CancelButton=cancel;
    if(modal.ShowDialog(this)==DialogResult.OK){
     var ids=new System.Collections.Generic.List<string>();
     foreach(ListViewItem row in list.CheckedItems)ids.Add((string)row.Tag);
     custom.Text=String.Join(", ",ids);
    }
   }
  }catch(Exception ex){MessageBox.Show(this,ex.Message,Text,MessageBoxButtons.OK,MessageBoxIcon.Warning);}
 }
 void ShowPlan(string summary){
  using(var modal=new Form{Text="Installation dry run",Width=830,Height=540,ShowInTaskbar=false,StartPosition=FormStartPosition.CenterParent}){
   var content=new TextBox{Text=summary,ReadOnly=true,Multiline=true,WordWrap=false,ScrollBars=ScrollBars.Both,Dock=DockStyle.Fill};
   var close=new Button{Text="Close",Dock=DockStyle.Bottom,Height=40,DialogResult=DialogResult.OK};
   modal.Controls.Add(content);modal.Controls.Add(close);modal.AcceptButton=close;modal.CancelButton=close;
   modal.ShowDialog(this);
  }
 }
 async Task Run(bool dry){
  if(busy)return;
  if(done!=null){Process.Start("explorer.exe","\""+done+"\"");return;}
  busy=true;
  foreach(Control c in Controls)if(c is Button||c is TextBox||c is ComboBox)c.Enabled=false;
  try{
   string path=Setup.Destination(parent.Text.Trim().Trim('"'),name.Text);
   string root=source.Text.Trim().Trim('"'),catalog=ModInstall.DefaultCatalog();
   var selected=(InstallProfile)profile.SelectedIndex;
   var mods=selected==InstallProfile.Custom?ModInstall.ParseList(custom.Text):new string[0];
   var scripts=selected==InstallProfile.VanillaPortable?new string[0]:ModInstall.ParseList(trust.Text);
   Report("Checking the mod catalog and assets...",0);
   var planned=await Task.Run(()=>ModInstall.Prepare(catalog,selected,mods,scripts,!dry));
   Report("Searching subfolders for official media...",0);
   files=await Task.Run(()=>Setup.Find(root,Report));
   if(dry){
    Report("Dry run complete. No files were installed.",100);
    ShowPlan("Destination: "+path+"\r\nOfficial media verified.\r\n\r\n"+ModInstall.Describe(planned,false));
   }else{
    await Task.Run(()=>Setup.InstallPlanned(files,path,planned,Report));
    done=path;Report("Installation complete. Start the game with Play.exe.",100);
    action.Text="Open game folder";
   }
  }catch(Exception ex){
   Report("Setup stopped. Check the details and try again.",0);
   MessageBox.Show(this,ex.Message,"Portable setup",MessageBoxButtons.OK,MessageBoxIcon.Warning);
  }finally{
   busy=false;
   foreach(Control c in Controls)if(c is Button||c is TextBox||c is ComboBox)c.Enabled=done==null||c==action;
   RefreshChoices();
  }
 }
}
