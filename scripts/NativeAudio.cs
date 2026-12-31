using System;
using System.IO;
using NAudio.CoreAudioApi;
using NAudio.Wave;
public static class NativeStream {
 public static void Run(MMDevice endpoint,bool send){
  Stream input=Console.OpenStandardInput();
  Stream output=Console.OpenStandardOutput();
  if(send){
   using(var c=new WasapiCapture(endpoint)){
    var f=c.WaveFormat;
    if(f.SampleRate!=48000 || f.Channels!=2 || (f.BitsPerSample!=32 && f.BitsPerSample!=16))throw new Exception("48 kHz stereo required");
    var ext=f as WaveFormatExtensible;
    bool floating=f.Encoding==WaveFormatEncoding.IeeeFloat || (ext!=null && ext.SubFormat==new Guid("00000003-0000-0010-8000-00aa00389b71"));
    if(floating!=(f.BitsPerSample==32))throw new Exception("Unsupported format");
    c.DataAvailable+=(s,e)=>{
     if(!floating)output.Write(e.Buffer,0,e.BytesRecorded);
     else{
      byte[] pcm=new byte[e.BytesRecorded/2];
      for(int i=0;i<e.BytesRecorded;i+=4){
       int v=(int)Math.Max(-32768,Math.Min(32767,BitConverter.ToSingle(e.Buffer,i)*32768));
       pcm[i/2]=(byte)v;pcm[i/2+1]=(byte)(v>>8);
      }
      output.Write(pcm,0,pcm.Length);
     }
    };
    c.RecordingStopped+=(s,e)=>Environment.Exit(1);
    c.StartRecording();
    input.ReadByte();
   }
  }else{
   using(var p=new WasapiOut(endpoint,AudioClientShareMode.Shared,false,35)){
    var q=new BufferedWaveProvider(new WaveFormat(48000,16,2));
    q.BufferLength=38400;
    p.Init(q);
    p.PlaybackStopped+=(s,e)=>Environment.Exit(1);
    p.Play();
    output.WriteByte(1);
    output.Flush();
    byte[] b=new byte[3840];
    int n;
    while((n=input.Read(b,0,b.Length))>0){
     if(q.BufferedBytes>19200)q.ClearBuffer();
     q.AddSamples(b,0,n);
    }
   }
  }
 }
}
