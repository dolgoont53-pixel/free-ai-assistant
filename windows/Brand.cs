using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Linq;
class Brand {
    static Color c(string value) { return ColorTranslator.FromHtml("#"+value); }
    static void symbol(Graphics g,float x,float y,float w) {
        var state=g.Save();
        g.TranslateTransform(x,y);g.ScaleTransform(w/32,w/32);
        GraphicsPath bg=new GraphicsPath();
        bg.AddArc(0,0,17,17,180,90);bg.AddArc(15,0,17,17,270,90);
        bg.AddArc(15,15,17,17,0,90);bg.AddArc(0,15,17,17,90,90);bg.CloseFigure();
        g.FillPath(new SolidBrush(c("154f46")),bg);
        var pen=new Pen(c("e6f8d2"),2.45f){StartCap=LineCap.Round,EndCap=LineCap.Round,LineJoin=LineJoin.Round};
        g.DrawLines(pen,new[]{new Point(6,22),new Point(12,11),new Point(18,22)});
        g.DrawLines(pen,new[]{new Point(15,22),new Point(20,13),new Point(25,22)});
        g.FillEllipse(new SolidBrush(c("edb466")),18,5.5f,4.6f,4.6f);
        g.Restore(state);
    }
    static byte[] image(int size){
        using(var scene=new Bitmap(512,512)){
            using(var g=Graphics.FromImage(scene)){
                g.SmoothingMode=SmoothingMode.AntiAlias;symbol(g,8,8,496);
            }
            using(var scaled=new Bitmap(size,size)){
                using(var g=Graphics.FromImage(scaled)){
                    g.InterpolationMode=InterpolationMode.HighQualityBicubic;
                    g.PixelOffsetMode=PixelOffsetMode.HighQuality;
                    g.DrawImage(scene,0,0,size,size);
                }
                using(var bytes=new MemoryStream()){
                    var output=new BinaryWriter(bytes);
                    output.Write(40);output.Write(size);output.Write(size*2);
                    output.Write((ushort)1);output.Write((ushort)32);output.Write(0);
                    output.Write(size*size*4);output.Write(new byte[16]);
                    for(int j=size-1;j>=0;j--)for(int i=0;i<size;i++)output.Write(scaled.GetPixel(i,j).ToArgb());
                    output.Write(new byte[((size+31)/32)*4*size]);
                    return bytes.ToArray();
                }
            }
        }
    }
    static void Main() {
        int[] sizes={16,24,32,48,64,128,256};
        var icons=sizes.Select(image).ToArray();
        using(var output=new BinaryWriter(File.Create("assistant.ico"))){
            output.Write((ushort)0);output.Write((ushort)1);output.Write((ushort)sizes.Length);
            int pos=6+16*sizes.Length;
            for(int i=0;i<sizes.Length;i++){
                output.Write((byte)sizes[i]);output.Write((byte)sizes[i]);output.Write((ushort)0);
                output.Write((ushort)1);output.Write((ushort)32);output.Write(icons[i].Length);
                output.Write(pos);pos+=icons[i].Length;
            }
            foreach(var icon in icons)output.Write(icon);
        }
        using(var art=new Bitmap(328,628,PixelFormat.Format24bppRgb)){
            using(var g=Graphics.FromImage(art)){
                g.SmoothingMode=SmoothingMode.AntiAlias;
                g.Clear(c("f3f5e9"));g.ScaleTransform(2,2);
                symbol(g,58,34,48);
                g.FillEllipse(new SolidBrush(c("edb466")),77,146,49,49);
                g.FillPolygon(new SolidBrush(c("bed9cd")),new[]{new Point(0,198),new Point(52,159),new Point(126,218),new Point(164,174),new Point(164,314),new Point(0,314)});
                g.FillPolygon(new SolidBrush(c("74a898")),new[]{new Point(0,239),new Point(106,170),new Point(164,212),new Point(164,314),new Point(0,314)});
                var path=new GraphicsPath();path.AddBezier(-5,212,40,181,87,261,169,210);path.AddLine(169,210,169,320);path.AddLine(169,320,-5,320);path.CloseFigure();
                g.FillPath(new SolidBrush(c("154f46")),path);g.SetClip(path);
                for(int i=0;i<18;i++)g.DrawBezier(new Pen(c("75ac97"),.7f),-4,207+i*6,39,175+i*11,110,278+i*3,168,212+i*8);
            }
            art.Save("welcome.bmp",ImageFormat.Bmp);
        }
    }
}
