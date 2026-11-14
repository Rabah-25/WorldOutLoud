using System;
using WorldOutLoud;

void Check(bool valid, string name) { if (!valid) throw new Exception(name); Console.WriteLine("PASS " + name); }
var a = new Box{X1=.1f,Y1=.2f,X2=.5f,Y2=.6f,Confidence=.9f,ClassId=1};
Check(a.Valid,"normalized box");
Check(Math.Abs(DetectionMath.IoU(a,a)-1)<.0001,"same box IoU");
Check(DetectionMath.Suppress(new[]{a,a}).Count==1,"duplicate suppression");
var b=a; b.ClassId=2;
Check(DetectionMath.Suppress(new[]{a,b}).Count==2,"different classes retained");
b.X1=float.NaN;
Check(!b.Valid,"invalid coordinate rejected");
Check(!DetectionMath.Fresh(1,2),"stale inference rejected");
Check(!DetectionMath.Fresh(2,1),"future clock rejected");
Check(DetectionMath.Fresh(1,1.1),"fresh inference accepted");
Check(DetectionMath.Distance(new[]{1f,1.1f,1.2f})==1.1f,"median depth");
Check(DetectionMath.Distance(new[]{float.NaN,1f,1f})==null,"insufficient depth rejected");
Check(DetectionMath.Distance(new[]{1f,1.1f,4f})==null,"depth discontinuity rejected");
