using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Diagnostics;
using NAudio.CoreAudioApi;
using NAudio.Wave;
public static class ReturnBridge {
 static BufferedWaveProvider q;
 static int seq=-1,lost=0,recovered=0,accepted=0,reset=0;
 static byte[] stereo=new byte[1024];
 static int Read16(byte[] a,int i){return a[i]+256*a[i+1];}
 static bool Good(byte[] a,int i){
  return Read16(a,i+10)==256 && a[i+12]==3 && a[i+13]==16 && a[i+14]==2;
 }
 static byte[][] pending=new byte[16][];
 static int[] tags=new int[16];
 static bool[] backup=new bool[16];
 static int trims,late,empty,fade;
 static bool running;
 static int[] tail=new int[2];
 static void Put(byte[] a,int pos,int id,bool copy){
  if(((id-seq)&65535)==0||((id-seq)&65535)>32767)return;
  int i=id&15;
  if(pending[i]!=null && tags[i]==id && copy)return;
  pending[i]=a;tags[i]=id;backup[i]=copy;
 }
 static void Push(byte[] data,int pos){
  for(int j=0;j<256;j++){
   int src=pos+16+j*2;
   stereo[4*j]=data[src];stereo[4*j+1]=data[src+1];
   stereo[4*j+2]=data[src+512];stereo[4*j+3]=data[src+513];
  }
  int size=q.BufferedBytes;
  accepted++;
  if(running && size==0){empty++;fade=64;tail[0]=tail[1]=0;}
  // Shed excess delay in quiet intervals. Crossfade if the backlog becomes severe.
  if(size>=11264){
   bool quiet=true;
   for(int i=0;i<1024;i+=2)if(Math.Abs((int)(short)Read16(stereo,i))>48){quiet=false;break;}
   if(quiet||size>=16384){trims++;if(!quiet)fade=64;return;}
  }
  if(fade>0){
   for(int n=0;n<fade;n++)for(int c=0;c<2;c++){
    int i=n*4+c*2;
    int x=(tail[c]*(fade-1-n)+(short)Read16(stereo,i)*(n+1))/fade;
    stereo[i]=(byte)x;stereo[i+1]=(byte)(x>>8);
   }
   fade=0;
  }
  for(int c=0;c<2;c++)tail[c]=(short)Read16(stereo,1020+2*c);
  q.AddSamples(stereo,0,1024);
 }
 static bool Ingest(byte[] a){
     if((a.Length!=2080 && a.Length!=1040)||!Good(a,0))return false;
     int current=Read16(a,8);
     if(seq<0){Array.Clear(pending,0,16);seq=(current-1)&65535;}
     int delta=(current-seq)&65535;
     if(delta==0||delta>32767){late++;return false;}
     if(delta>15){
      Array.Clear(pending,0,16);
      int skip=delta-(a.Length==2080?2:1);
      lost+=skip;seq=(seq+skip)&65535;fade=64;
     }
     if(a.Length==2080 && Good(a,1040) && Read16(a,1048)==((current-1)&65535))
      Put(a,1040,(current-1)&65535,true);
     Put(a,0,current,false);
     // Wait up to two additional packets for reordering if playout has headroom.
     for(int d=1;d<=15;d++){
      int id=(seq+d)&65535;
      if(pending[id&15]!=null && tags[id&15]==id)delta=d;
     }
     while(delta>0){
      int id=(seq+1)&65535,i=id&15;
      if(pending[i]==null||tags[i]!=id){
       if(delta<4 && q.BufferedBytes>=4096)break;
       lost++;fade=64;
      }else{
       if(backup[i])recovered++;
       Push(pending[i],backup[i]?1040:0);pending[i]=null;
      }
      seq=id;delta--;
     }
     return true;
 }
 public static void SelfTest(){
 q=new BufferedWaveProvider(new WaveFormat(48000,16,2));q.BufferLength=32768;
 byte[] raw=new byte[2080];
 for(int j=0;j<2;j++){
  int o=j*1040;raw[o+11]=1;raw[o+12]=3;raw[o+13]=16;raw[o+14]=2;
  for(int n=0;n<256;n++){raw[o+16+n*2]=(byte)n;raw[o+17+n*2]=(byte)j;raw[o+528+n*2]=(byte)(255-n);raw[o+529+n*2]=(byte)(j+2);}
 }
 if(!Good(raw,0)||!Good(raw,1040))throw new Exception();
 raw[8]=0;raw[9]=0;raw[1048]=255;raw[1049]=255;seq=65534;
 if(!Ingest(raw)||Ingest(raw)||accepted!=2||recovered!=1||lost!=0)throw new Exception("Sequence");
 var test=new byte[2048];q.Read(test,0,test.Length);
 for(int n=0;n<512;n++){
  int j=1-n/256;
  if(test[4*n]!=(n%256)||test[4*n+1]!=j||test[4*n+2]!=255-(n%256)||test[4*n+3]!=j+2)throw new Exception("PCM");
 }
 raw[8]=255;raw[9]=255;if(Ingest(raw))throw new Exception("Order");
 raw[8]=3;raw[9]=0;raw[1048]=2;raw[1049]=0;
 q.AddSamples(new byte[6144],0,6144);
 if(!Ingest(raw)||accepted!=2)throw new Exception("Hold");
 byte[] one=(byte[])raw.Clone();one[8]=1;one[1048]=0;
 if(!Ingest(one)||accepted!=5||lost!=0||seq!=3)throw new Exception("Reorder");
 raw[8]=7;raw[1048]=6;Ingest(raw);
 if(lost!=1||seq!=4)throw new Exception("Loss");
 raw[8]=8;raw[1048]=7;Ingest(raw);
 if(lost!=2||seq!=8)throw new Exception("Resume");
 for(int n=9;n<32;n++){raw[8]=(byte)n;raw[1048]=(byte)(n-1);Ingest(raw);}
 if(trims==0||q.BufferedBytes<16384||q.BufferedBytes>17408)throw new Exception("Bound");
 q.ClearBuffer();seq=65000;accepted=lost=0;
 var scratch=new byte[3072];
 for(int n=1;n<=3000;n+=3){
  for(int m=2;m>=0;m--){
   int id=65000+n+m;byte[] p=(byte[])raw.Clone();
   p[8]=(byte)id;p[9]=(byte)(id>>8);p[1048]=(byte)(id-1);p[1049]=(byte)((id-1)>>8);
   if(m==2)q.AddSamples(new byte[4096],0,4096);
   Ingest(p);
  }
  if(lost!=0||accepted!=n+2||q.BufferedBytes!=7168)throw new Exception("Stress");
  q.Read(scratch,0,3072);q.ClearBuffer();
 }
 Console.WriteLine("Passed 3000 reordered frames");
 Console.WriteLine("Passed reorder, gap, bounded backlog and resume tests");
 Console.WriteLine("Passed stereo interleave, recovery, wraparound, duplicate and late packet tests");
}
 public static void Run(Process client,string status,string server,string source){
  var e=new MMDeviceEnumerator();
  MMDevice line=null;
  foreach(var device in e.EnumerateAudioEndPoints(DataFlow.Render,DeviceState.Active)){
   if(device.FriendlyName!="Line 1 (Virtual Audio Cable)")continue;
   if(line!=null)throw new Exception("Ambiguous return endpoint");
   line=device;
  }
  if(line==null)throw new Exception("Missing return endpoint");
  if(line.FriendlyName!="Line 1 (Virtual Audio Cable)"||line.State!=DeviceState.Active)throw new Exception("Line 1 required");
  using(var output=new WasapiOut(line,AudioClientShareMode.Shared,false,30))
  using(var remote=new UdpClient(new IPEndPoint(IPAddress.Parse(source),4464)))
  using(var local=new UdpClient(new IPEndPoint(IPAddress.Loopback,4467))){
   remote.Connect(new IPEndPoint(IPAddress.Parse(server),4464));
   local.Connect(IPAddress.Loopback,4466);
   q=new BufferedWaveProvider(new WaveFormat(48000,16,2));q.BufferLength=32768;
   output.Init(q);
   byte[] zero=new byte[1040];bool playing=false;
   var gate=Path.Combine(Path.GetDirectoryName(status),"playback.allow");
   bool allow=false;long nextCheck=0;
   var timer=Stopwatch.StartNew();long last=0,report=0;
   while(!client.HasExited){
    if(playing && output.PlaybackState==PlaybackState.Stopped)throw new IOException("Render stopped");
    if(timer.ElapsedMilliseconds>=nextCheck){
     nextCheck=timer.ElapsedMilliseconds+80;
     allow=false;
     try{
      double age=(DateTime.UtcNow-File.GetLastWriteTimeUtc(gate)).TotalSeconds;
      allow=age>=0 && age<4 && File.ReadAllText(gate)==client.Id.ToString();
     }catch(IOException){}catch(UnauthorizedAccessException){}
    }
    var src=new IPEndPoint(IPAddress.Any,0);
    if(local.Available==0 && remote.Available==0)local.Client.Poll(900,SelectMode.SelectRead);
    if(local.Available>0){
     var a=local.Receive(ref src);
     if(a.Length==1040 && Good(a,0)){
      if(!allow)Array.Clear(a,16,1024);
      remote.Send(a,a.Length);
     }
    }
    if(remote.Available>0){
     var a=remote.Receive(ref src);
     if(timer.ElapsedMilliseconds-last>1000)seq=-1;
     if(!Ingest(a)){if(timer.ElapsedMilliseconds-last>12000)break;continue;}
     last=timer.ElapsedMilliseconds;
     Buffer.BlockCopy(a,0,zero,0,16);local.Send(zero,1040);
     if(!playing&&q.BufferedBytes>=6144){output.Play();playing=true;running=true;}
    }
    if(timer.ElapsedMilliseconds-report>=1500){
     report=timer.ElapsedMilliseconds;
     try{ File.WriteAllText(status+".new",client.Id+" packets="+accepted+" recovered="+recovered+" missing="+lost+" queue="+q.BufferedBytes+" resets="+reset+" ageMs="+(report-last)+" trims="+trims+" late="+late+" empty="+empty+" sending="+(allow?1:0));
       if(File.Exists(status))File.Replace(status+".new",status,null);
       else File.Move(status+".new",status);
     }catch(IOException){}
    }
    if(timer.ElapsedMilliseconds-last>12000)break;
   }
   output.Stop();q.ClearBuffer();Array.Clear(stereo,0,stereo.Length);
  }
 }
}
