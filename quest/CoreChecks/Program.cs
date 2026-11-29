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
var edge=a;edge.X1=-.1f;edge.X2=.4f;
Check(DetectionMath.Suppress(new[]{edge}).Count==1 && DetectionMath.Suppress(new[]{edge})[0].X1==0,"visible edge detection is clipped rather than discarded");
edge.X2=-.01f;
Check(DetectionMath.Suppress(new[]{edge}).Count==0,"fully offscreen detection rejected");
edge=a;edge.X2=float.PositiveInfinity;
Check(DetectionMath.Suppress(new[]{edge}).Count==0,"infinite coordinates cannot become valid by clipping");
Check(DetectionMath.SurfaceDistance(new[]{1f,1.01f,1.02f,1.03f,1.04f,1.05f,3f},1.02f).HasValue,"center-consistent depth survives a background outlier");
Check(DetectionMath.SurfaceDistance(new[]{1f,1.02f,1.03f,3f,3.1f,3.2f,3.3f,3.4f,3.5f},1f)==null,"foreground/background disagreement does not invent object range");
Check(DetectionMath.SurfaceDistance(new[]{.18f,.18f,.18f,.18f,.18f},.18f)==null,"depth below effective range rejected");
Check(DetectionMath.SurfaceDistance(new[]{5f,5f,5f,5f,5f},5f)==null,"distant unreliable numeric depth withheld");
Check(DetectionMath.SurfaceDistance(new[]{1f,1f,1f,1f,1f},null)==null,"missing center depth cannot be replaced with background distance");

var login = new LoginDraft();
Check(!login.Ready, "empty login cannot submit");
login.Set(true, " p@ss123! ");
Check(!login.Ready, "password without email cannot submit");
login.Set(false, " test@example.invalid ");
Check(login.Ready && login.Email == "test@example.invalid", "email snapshot normalized");
Check(login.Password == " p@ss123! ", "password symbols and spaces preserved");
login.Set(false, "other@example.invalid");
Check(login.Password == " p@ss123! ", "editing email cannot overwrite password snapshot");
login.Clear();
Check(!login.Ready && login.Password == "", "cancel clears draft");

// Simulate accepted native field snapshots, including replacements and backspace.
login.Set(false, "test+tag@example.invalid");
const string symbolPassword = " @!#123.ABC? ";
login.Set(true, symbolPassword);
Check(login.Ready && login.Password == symbolPassword, "symbols preserved in accepted password");
login.Set(false, "edited@example.invalid");
Check(login.Email == "edited@example.invalid" && login.Password == symbolPassword, "reopened email updates independently");
login.Set(true, "");
Check(!login.Ready, "clearing password by backspace prevents sign-in");

var camera = new CaptureLifecycle();
camera.Copied();
Check(camera.Frames == 0 && !camera.Active, "inactive camera ignores frames");
camera.Begin(); var originalGeneration = camera.Generation; camera.Copied();
Check(camera.Frames == 1 && camera.Current(originalGeneration), "consented camera records current frames");
camera.Stop();
Check(!camera.Current(originalGeneration) && camera.Frames == 0, "stop invalidates pending inference and frames");
camera.Begin();
Check(!camera.Current(originalGeneration) && camera.Frames == 0, "restart cannot publish previous-session frame");
camera.Copied();
Check(camera.Frames == 1, "restarted camera accepts fresh frames");
