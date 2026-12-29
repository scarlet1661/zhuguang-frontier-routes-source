using System;
using System.IO;
using System.Drawing;
using System.Diagnostics;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Windows.Forms;

// The district process has no local pilot and outlives every UE client.
// Joining one's own system uses the exact same visitor route as a remote pilot.
public sealed class SectorWindow : Form {
    readonly Color page=Color.FromArgb(12,18,23), face=Color.FromArgb(28,39,49);
    readonly Color ink=Color.FromArgb(229,238,242), dim=Color.FromArgb(158,177,188);
    readonly Color sea=Color.FromArgb(132,226,208), sun=Color.FromArgb(255,153,94);
    readonly ChoiceButton hosts, slots;
    readonly Button start,play,back;
    readonly Timer waiting=new Timer {Interval=2500};
    readonly Label identity;
    string expectedPad;
    bool padCancel;
    readonly TextBox invite;
    readonly Label hostState,gameState;
    Process host,client;
    bool warn,down,playing;
    string localCode;
    static Font Face(int size,bool bold=false) {
        return new Font("Microsoft YaHei UI",size,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel);
    }
    T Put<T>(T c,int x,int y,int w,int h,string s,int size,Color fg) where T:Control {
        c.Text=s; c.SetBounds(x,y,w,h); c.Font=Face(size,size>=18); c.ForeColor=fg;
        c.BackColor=page; Controls.Add(c); return c;
    }
    Label Info(int x,int y,int w,string text,int size,Color tint){
        return Put(new Label {TextAlign=ContentAlignment.MiddleLeft},x,y,w,36,text,size,tint);
    }
    Button Action(int x,int y,int width,string text,Color back,Color fore) {
        var b=Put(new Button {FlatStyle=FlatStyle.Flat,Cursor=Cursors.Hand},x,y,width,42,text,16,fore);
        b.FlatAppearance.BorderSize=0;b.BackColor=back;return b;
    }
    // A dark selector for both lists. The button always paints its current
    // choice, including when using an ordinary inactive Windows accent colour.
    public sealed class ChoiceButton:Button {
        public readonly System.Collections.Generic.List<string> Items=new System.Collections.Generic.List<string>();
        public event EventHandler SelectedIndexChanged;
        int selected=-1;
        public string SelectedItem {get{return Items[selected];}}
        public int SelectedIndex {
            get{return selected;}
            set{
                if(value<0||value>=Items.Count)throw new ArgumentOutOfRangeException();
                selected=value;Text=SelectedItem+(Items.Count>1?"      ▾":"");
                if(SelectedIndexChanged!=null)SelectedIndexChanged(this,EventArgs.Empty);
            }
        }
        protected override void OnPaint(PaintEventArgs e){
            if(Enabled||selected<0){base.OnPaint(e);return;}
            // A pilot locked during admission must remain legible. No dropdown cue.
            e.Graphics.Clear(BackColor);
            TextRenderer.DrawText(e.Graphics,SelectedItem,Font,ClientRectangle,
                Color.FromArgb(177,200,211),TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter);
        }
        protected override void OnClick(EventArgs e) {
            base.OnClick(e);
            if(Items.Count<=1)return;
            var menu=new ContextMenuStrip{ShowCheckMargin=false,ShowImageMargin=false,Font=Font};
            for(int i=0;i<Items.Count;i++){
                int pick=i;
                menu.Items.Add(Items[i],null,(s,args)=>SelectedIndex=pick);
            }
            menu.Closed+=(s,args)=>menu.Dispose();
            menu.Show(this,new Point(0,Height));
        }
    }
    ChoiceButton Choice(int x,int y,int w){
        var box=Put(new ChoiceButton {FlatStyle=FlatStyle.Flat,Cursor=Cursors.Hand},x,y,w,42,"",16,ink);
        box.FlatAppearance.BorderSize=0;
        box.BackColor=face;return box;
    }
    public SectorWindow() : this(true) {}
    public SectorWindow(bool detect){
        Text="逐光：边境航线   ·   共享星域";
        BackColor=page;ClientSize=new Size(694,421);
        FormBorderStyle=FormBorderStyle.FixedSingle; MaximizeBox=false;
        AutoScaleMode=AutoScaleMode.Dpi; StartPosition=FormStartPosition.CenterScreen;
        Info(30,16,360,"逐光    /    共享星域",24,ink);
        Info(492,20,176,"独立存档    ·    试运行",14,sea);
        Info(32,76,170,"本机星域",18,ink);
        hosts=Choice(197,73,277); hosts.Items.Add("仅本机");
        if(detect){
            try {
                foreach(var n in NetworkInterface.GetAllNetworkInterfaces()){
                    if(n.OperationalStatus!=OperationalStatus.Up)continue;
                    foreach(var ip in n.GetIPProperties().UnicastAddresses){
                        var a=ip.Address;
                        if(a.AddressFamily==AddressFamily.InterNetwork && Harbour.Private(a.GetAddressBytes())
                          && !hosts.Items.Contains(a.ToString()))hosts.Items.Add(a.ToString());
                    }
                }
            }catch(NetworkInformationException){hosts.Enabled=false;}
        }
        hosts.SelectedIndex=0;
        start=Action(492,73,169,"启动星域",face,sea);
        hostState=Info(32,122,630,"已有星域码？直接在下方加入。",14,dim);
        Put(new Panel(),32,173,629,1,"",12,dim).BackColor=face;
        Info(32,188,166,"进入星域",18,ink);
        invite=Put(new TextBox {BorderStyle=BorderStyle.None,MaxLength=44,Multiline=false},
            32,238,629,37,"",17,ink);
        invite.BackColor=face;invite.Font=new Font("Consolas",19,FontStyle.Regular,GraphicsUnit.Pixel);
        slots=Choice(32,283,184);
        for(int n=1;n<=4;++n)slots.Items.Add("本机飞行员   0"+n);
        slots.SelectedIndex=0;
        identity=Info(232,289,224,"每个身份单独保存",14,dim);
        back=Action(325,283,148,"返回",face,ink);
        back.Enabled=back.Visible=false;
        back.Click+=(s,e)=>BackFromPad();
        waiting.Tick+=(s,e)=>{
            waiting.Stop();
            if(expectedPad=="BUSY"&&!padCancel&&back.Enabled&&client!=null)PadCommand("CHECK");
        };
        Disposed+=(s,e)=>waiting.Dispose();
        play=Action(492,283,169,"进入",sun,page);
        gameState=Info(32,351,630,"输入星域码，或启动本机星域。",15,dim);
        start.Click+=(s,e)=>Serve();
        play.Click+=(s,e)=>EnterSector();
        invite.KeyDown+=(s,e)=>{if(e.KeyCode==Keys.Enter){e.SuppressKeyPress=true;if(play.Enabled)EnterSector();}};
        hosts.SelectedIndexChanged+=(s,e)=>{if(host==null)hostState.Text=hosts.SelectedIndex==0?
            "仅本机可连。":"仅向可信局域网同伴分享星域码。";};
        FormClosing+=(s,e)=>{
            if(e.CloseReason!=CloseReason.UserClosing)return;
            if(client!=null){e.Cancel=true;if(back.Enabled)BackFromPad();else gameState.Text="请先退出当前飞行员。";return;}
            if(host!=null){e.Cancel=true;if(start.Enabled)Serve();}
        };
    }
    bool Write(Process p,string line){
        if(p==null)return false;
        try{p.StandardInput.WriteLine(line);p.StandardInput.Flush();return true;}
        catch(IOException){return false;}catch(InvalidOperationException){return false;}
    }
    void Spawn(bool service,string command){
        try{
            ProcessStartInfo si=Harbour.Prepare(AppDomain.CurrentDomain.BaseDirectory);
            var p=new Process{StartInfo=si};
            p.OutputDataReceived+=(s,e)=>{
                if(!IsHandleCreated||IsDisposed)return;
                try{BeginInvoke(new MethodInvoker(()=>Read(p,service,e.Data)));}
                catch(InvalidOperationException){}
            };
            p.ErrorDataReceived+=(s,e)=>{};
            p.Start();
            if(service)host=p;else client=p;
            p.BeginOutputReadLine();p.BeginErrorReadLine();
            if(!Write(p,command)){p.StandardInput.Close();throw new IOException();}
        }catch(Exception e){
            if(!(e is IOException||e is UnauthorizedAccessException||
                 e is System.ComponentModel.Win32Exception||e is InvalidOperationException))throw;
            if(service){hostState.Text="启动失败，检查组件与目录。";play.Enabled=hosts.Enabled=start.Enabled=host==null;}
            else {gameState.Text="启动失败，检查组件与目录。";start.Enabled=slots.Enabled=play.Enabled=client==null;}
        }
    }
    void Serve(){
        if(host!=null){
            if(client!=null){hostState.Text="请先退出当前飞行员。";return;}
            if(!warn){
                warn=true;start.Text="确认停止";hostState.ForeColor=sun;
                hostState.Text="停止后所有人将断开，工程进度保留。";return;
            }
            start.Enabled=play.Enabled=false;
            if(!Write(host,"STOP")){
                try{host.StandardInput.Close();}catch(InvalidOperationException){hostState.Text="星域正在停止。";}
                catch(IOException){hostState.Text="无法确认停止，等待星域状态。";}
            }
            return;
        }
        warn=false;play.Enabled=hosts.Enabled=start.Enabled=false;
        hostState.Text="正在读取星域…"; hostState.ForeColor=dim;
        Spawn(true,"sector "+(hosts.SelectedIndex==0?"127.0.0.1":hosts.SelectedItem.ToString()));
    }
    public static bool Valid(string s){return s!=null&&s.StartsWith("ZG2-",StringComparison.Ordinal)&&Harbour.IsCode("ZG1-"+s.Substring(4));}
    void PadCommand(string choice){
        if(Write(client,choice))return;
        waiting.Stop();play.Enabled=back.Enabled=false;
        gameState.Text="泊位核对中断，请重新进入。";
        try{if(client!=null)client.StandardInput.Close();}catch(InvalidOperationException){}catch(IOException){}
    }
    void BackFromPad(){
        if(!back.Enabled||client==null)return;
        waiting.Stop();padCancel=true;play.Enabled=back.Enabled=false;
        gameState.Text="正在取消…";
        PadCommand("BACK");
    }
    void ResetPad(){
        waiting.Stop();expectedPad=null;padCancel=false;
        back.Enabled=back.Visible=false;identity.Visible=true;
        gameState.ForeColor=dim;
    }
    void ShowPad(string state,string pad){
        if(padCancel)return;
        bool watch=expectedPad=="BUSY"&&!play.Enabled&&back.Enabled;
        waiting.Stop();
        var name="石脊 "+pad+" 号";
        var line=state=="READY" ?name+" 已空出   ·   仍在库，确认后回原位":
            state=="BUSY" ?name+" 占用中   ·   船已入库，货物保留":
            state=="HELD" ?name+" 停靠中   ·   原位受保护":
            state=="FINAL" ?name+" 落坪中   ·   原位受保护":
            state=="APPROACH" ?name+" 进近中   ·   接入后复核许可":
            state=="TAKEN" ?name+" 已被占用   ·   原航次保留，回到进近队列":
            name+" 留位已过   ·   原航次保留，重新候位";
        bool busy=state=="BUSY";
        expectedPad=state;invite.ReadOnly=true;
        identity.Visible=false;back.Enabled=back.Visible=true;
        back.Text=busy&&watch?"取消等待":"返回";
        play.Text=busy?(watch?"等待中…":"等待原位"):state=="READY"?"回原位":"继续航次";
        play.Enabled=!busy||!watch;gameState.Text=line;
        gameState.ForeColor=(busy||state=="EXPIRED"||state=="TAKEN")?sun:sea;
        if(watch&&busy)waiting.Start();
    }
    void EnterSector(){
        if(expectedPad!=null&&client!=null){
            if(!play.Enabled)return;
            play.Enabled=false;
            if(expectedPad=="BUSY"){
                back.Text="取消等待";play.Text="等待中…";PadCommand("CHECK");
            }else{
                back.Enabled=false;gameState.Text="正在复核原航次…";PadCommand("BOARD");
            }
            return;
        }
        var code=invite.Text.Trim();
        if(!Valid(code)){gameState.Text="请检查星域码。";return;}
        if(client!=null){
            if(down&&Write(client,"REJOIN "+code)){play.Enabled=false;gameState.Text="正在核对原星域…";}
            return;
        }
        if(warn){warn=false;start.Text="停止星域";hostState.ForeColor=sea;hostState.Text="运行中";}
        start.Enabled=slots.Enabled=play.Enabled=false;gameState.Text="正在读取飞行员…";
        Spawn(false,"resident "+(slots.SelectedIndex+1)+" "+code);
    }
    void Read(Process p,bool service,string line){
        if(p!=(service?host:client))return;
        var status=service?hostState:gameState;
        if(line==null){
            p.Dispose();
            if(service){
                if(invite.Text==localCode&&!playing)invite.Clear();
                host=null;localCode=null;play.Enabled=client==null||down;hosts.Enabled=start.Enabled=client==null;start.Text="启动星域";warn=false;
                if(status.Tag==null)status.Text="星域已停止。";
            } else {
                ResetPad();
                client=null;playing=down=false;slots.Enabled=play.Enabled=true;hosts.Enabled=host==null;start.Enabled=true;invite.ReadOnly=false;play.Text="进入";
                play.Text="进入";
                if(status.Tag==null)status.Text="已退出飞行员。";
            }
            status.Tag=null;return;
        }
        if(!service&&line.StartsWith("PAD ")){
            var fields=line.Split(' ');
            if(fields.Length==3&&(fields[2]=="01"||fields[2]=="02")&&
               Array.IndexOf(new[]{"READY","BUSY","HELD","FINAL","APPROACH","TAKEN","EXPIRED"},fields[1])>=0){
                ShowPad(fields[1],fields[2]);return;
            }
            PadCommand("BACK");return;
        }
        if(!service&&line=="BACK"){
            ResetPad();status.Text="已返回，飞船状态未变。";status.Tag=true;return;
        }
        if(!service&&(line=="BOARD -"||line=="BOARD 01"||line=="BOARD 02")){
            ResetPad();playing=true;invite.ReadOnly=true;play.Enabled=false;play.Text="游戏中";
            status.Text=line=="BOARD -"?"正在接入星域…":"石脊 "+line.Substring(6)+" 号   ·   正在接回原船…";return;
        }
        if(!service&&(line=="RESTORED 01"||line=="RESTORED 02")){
            status.Text="已回到石脊 "+line.Substring(9)+" 号   ·   原船已接回。";status.ForeColor=sea;return;
        }
        if(!service&&line.StartsWith("PARK ")){
            var spot=line.Substring(5);
            status.Text=(spot=="01"||spot=="02")?"飞船已入库   ·   返港使用石脊 "+spot+" 号泊位":
                spot=="HELD"?"飞船仍在石脊原泊位。":"暂未确认入库。下次进入时核对原泊位。";
            status.Tag=true;return;
        }
        if(line.StartsWith("ERROR ")||line.StartsWith("RETRY ")){
            string fault=line.Substring(6);
            status.Text=fault=="used"?(service?"本机星域已在运行。":"该飞行员已进入，请选择另一个身份。"):
                fault=="busy-01"||fault=="busy-02"?"石脊 "+fault.Substring(5)+" 号泊位占用中。船已入库，请稍后再进。":
                fault=="world"?"请使用原星域的新星域码。":Harbour.Problem(fault);
            if(line.StartsWith("ERROR "))status.Tag=true;else play.Enabled=true;
            return;
        }
        if(service&&line.StartsWith("WORLD ")&&Valid(line.Substring(6))){
            localCode=line.Substring(6);
            invite.Text=localCode;
            status.Text="运行中    ·    退出飞行员后星域仍开放。";status.ForeColor=sea;
            play.Enabled=start.Enabled=true;start.Text="停止星域";warn=false;
        }else if(!service&&line.StartsWith("READY ")){
            invite.ReadOnly=true;play.Enabled=false;play.Text="核对中…";
            status.Text="正在核对原泊位…";PadCommand("CHECK");
        }else if(!service&&line.StartsWith("LINK ")){
            down=line=="LINK DOWN";invite.ReadOnly=!down;play.Enabled=down;
            play.Text=down?"重新接入":"游戏中";
            status.Text=down?"连接中断，输入原星域的新码。":line=="LINK MOVED"?
                "该身份已在别处登录。":line=="LINK WAIT"?"正在恢复…":"已连接星域。";
        }
    }
    [STAThread] public static void Main(){
        Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new SectorWindow());
    }
}
