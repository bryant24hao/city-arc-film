// Copyright (C) 2026 bryant24hao and contributors
// SPDX-License-Identifier: AGPL-3.0-only
#include <cstdio>
#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <thread>
#include <array>
#include <random>
#include <cassert>
#include <atomic>
#include <stdexcept>
#include <limits>
#include <ft2build.h>
#include FT_FREETYPE_H

using namespace std;
constexpr float PI=3.14159265f, R=2345.62359551f;
constexpr int W=OUTPUT_WIDTH,H=OUTPUT_WIDTH*9/16;
float fps=25.f;
constexpr float S=W/1280.f;
using RGB = float __attribute__((ext_vector_type(3)));
constexpr RGB sun={1,.68,.315}, white={1,.97,.93}, cool={.67,.84,1},gold={1,.83,.51};
float clamp1(float x){return max(0.f,min(1.f,x));}
float sq(float x){return x*x;}
float lum(RGB a){return a.x*.271f+a.y*.624f+a.z*.105f;}
float sc(float a){a=clamp1(a);return a*a*(3-2*a);}
float smooth(float a,float b,float x){return sc((x-a)/(b-a));}
float mix(float a,float b,float t){return a+(b-a)*t;}
RGB mix(RGB a,RGB b,float t){return a+(b-a)*t;}
float negexp(float x){if(x>9.f)return 0;float b=1.f-x*.015625f;return sq(sq(sq(sq(sq(sq(b))))));}
float g(float x){return negexp(x*x);}
float spot(float x,float y,float sx,float sy){return negexp(sq(x/sx)+sq(y/sy));}
float hash1(uint32_t a){a^=a>>16;a*=0x7feb352d;a^=a>>15;a*=0x846ca68b;a^=a>>16;return float(a>>8)*(1.f/16777216);}
uint8_t tobyte(float v){return (uint8_t)min(255.f,max(0.f,v+.5f));}
float field[256][256];
float rand01(){static mt19937 gen(7235);return (gen()+.5f)/4294967296.f;}
float noise(float x,float y){
 int X=(int)floorf(x),Y=(int)floorf(y);float dx=sc(x-X),dy=sc(y-Y);
 float* f0=field[Y&255],*f1=field[(Y+1)&255];return mix(mix(f0[X&255],f0[(X+1)&255],dx),mix(f1[X&255],f1[(X+1)&255],dx),dy);}
float fbm(float x,float y){return .55f*noise(x,y)+.26f*noise(x*1.87f+y*.81f,2*y-x*.8f)+.13f*noise(x*4.2f,y*3.95f)+.06f*noise(-y*8.5f,x*8.f);}
float horizon(float x){return 349+R-sqrtf(R*R-sq(x-640));}
struct Photo{
 int w=0,h=0;
 vector<RGB> pixels;
 void load(string path){
  FILE *f=fopen(path.c_str(),"rb");if(!f)throw runtime_error("file "+path);
  w=W;h=H;
  pixels.resize(W*H);vector<unsigned char> data(W*H*3);
  if(fread(data.data(),1,data.size(),f)!=data.size())throw runtime_error("missing image data");
  fclose(f);
  for(int j=0;j<w*h;j++)pixels[j]=RGB{float(data[3*j]),float(data[3*j+1]),float(data[3*j+2])};
 }
 static RGB hermite(RGB a,RGB b,RGB c,RGB d,float t){
  return b+(.5f*t)*(c-a+t*(a*2.f-b*5.f+c*4.f-d+t*((b-c)*3.f-a+d)));}
 RGB sample(float x,float y)const{
  x=(x+.5f)*S-.5f;y=(y+.5f)*S-.5f;
  x=min(W-2.01f,max(1.f,x)); y=min(H-2.01f,max(1.f,y));
  int ix=x,iy=y;auto p=&pixels[iy*w+ix];x-=ix;y-=iy;
  auto row=[&](int k){auto q=p+k*w;return hermite(q[-1],q[0],q[1],q[2],x);};
  return hermite(row(-1),row(0),row(1),row(2),y);
 }
 RGB fast(float x,float y)const{
  x=(x+.5f)*S-.5f;y=(y+.5f)*S-.5f;
  x=min(W-1.01f,max(0.f,x)); y=min(H-1.01f,max(0.f,y));int ix=x,iy=y;auto p=&pixels[iy*w+ix];x-=ix;y-=iy;
  return mix(mix(p[0],p[1],x),mix(p[w],p[w+1],x),y);
 }
};
FT_Face face;
struct Title{
 vector<float> type,shade;
 int left=0,top=0,w=0,h=0;
 bool ink;
 void make(const string& s,bool dark,bool final){
  if(s.empty())return;
  ink=dark;
  vector<unsigned> codes;
  for(size_t i=0;i<s.size();){
   unsigned char a=s[i++];int n=a<128?0:a<224?1:a<240?2:3;
   unsigned code=a&(n==0?127:n==1?31:n==2?15:7);
   if(i+n>s.size())throw runtime_error("Invalid UTF-8 title");
   while(n-->0)code=code*64+(s[i++]&63);
   if(!FT_Get_Char_Index(face,code))throw runtime_error("Missing font glyph in "+s);
   codes.push_back(code);
  }
  int pix=lroundf((final?51:44)*S);
  vector<int> pens;
  int pen;
  const bool cjk=codes[0]>=0x2e80;
  for(;;){
   if(pix<19*S)throw runtime_error("Shorten the title: "+s);
   FT_Set_Pixel_Sizes(face,0,pix);pens.clear();pen=0;
   for(unsigned code:codes){
    if(FT_Load_Char(face,code,FT_LOAD_NO_HINTING))throw runtime_error("Cannot measure title");
    int adv=(face->glyph->advance.x+32)>>6;
    int step=cjk?lroundf(pix*(final?1.105f:1.055f)):adv+lroundf(.012f*pix);
    pens.push_back(pen+(step-adv)/2);
    pen+=step;
   }
   if(pen<.84f*W)break;
   pix-=max(1,int(pix*(1-.84f*W/pen)));
  }
  w=pen+2*pix;h=3*pix;
  type.assign(w*h,0);shade=type;
  int minX=w,minY=h,maxX=0,maxY=0;
  for(int i=0;i<codes.size();i++){
   if(FT_Load_Char(face,codes[i],FT_LOAD_RENDER|FT_LOAD_NO_HINTING))throw runtime_error("Cannot render title");
   auto glyph=face->glyph;
   auto &b=glyph->bitmap;int xoff=pix+pens[i]+glyph->bitmap_left,yoff=pix*3/2-glyph->bitmap_top;
   for(int j=0;j<b.rows;j++)for(int k=0;k<b.width;k++){
    float value=b.buffer[j*b.pitch+k]/255.f;if(value==0)continue;
    int x=xoff+k,y=yoff+j;if(x<0||x>=w||y<0||y>=h)throw runtime_error("Font overflow");
    minX=min(minX,x);maxX=max(maxX,x);minY=min(minY,y);maxY=max(maxY,y);
    type[x+y*w]=value;
   }
  }
  left=lroundf(W*.5f-(minX+maxX+1)*.5f);top=lroundf(297*S-(minY+maxY+1)*.5f);
  if(top+maxY>=349*S-12*S||left+minX<0||minX>maxX)throw runtime_error("Check title bounds");
  for(int y=5;y<h-6;++y)for(int x=5;x<w-5;++x){float sum=0;for(int j=-4;j<=4;++j)for(int i=-4;i<=4;++i)sum+=type[(y+j)*w+x+i]*negexp(.12f*(i*i+j*j));shade[(y+1)*w+x]=sum*.018f;}
  cerr<<"title "<<s<<" center "<<left+(minX+maxX+1)*.5<<" "<<top+(minY+maxY+1)*.5<<" width "<<maxX-minX+1<<"\n";
 }
 RGB compose(int x,int y,RGB base,float a)const{
  int j=y-top,i=x-left;if(i<0||i>=w||j<0||j>=h)return base;
  int p=i+j*w;return mix(mix(base,ink?RGB{255,230,194}:RGB{27,19,5},shade[p]*a*(ink?.48f:.82f)),ink?RGB{34,25,17}:RGB{255,252,244},type[p]*a);
 }
};
struct Scene{int id,first,last,asset;bool dark,hero,tag,custom;float offset,travel,beginZoom,endZoom,light;string name;Photo pic;Title label;};
struct P{float x,y,z,vx,vy,az,r,birth,roll;};
vector<P> particles;
void setupParticles(){
 for(int n=0;n<320;n++){particles.push_back(P{rand01(),rand01(),rand01(),rand01()-.5f,rand01(),rand01(),rand01(),rand01(),rand01()*PI});}
 for(auto &line:field)for(float &v:line)v=rand01();
}
// Motion is measured along an arc at the hero plane. Project each prop from
// the same circular rail with a distinct angular velocity, depth and light.
struct Move{float arc,beg,end,energy;};
Move blocking[]={{0,1,1,0},
 {0,1.0,1.048,0},{-19,1.068,1.035,0},{-21,1.024,1.066,0},{-24,1.047,1.097,.45},
 {34,1.10,1.048,.78},{43,1.08,1.052,.85},{54,1.10,1.062,.36},{53,1.057,1.11,.81},
 {0,1.12,1.021,.21},{116,1.18,1.168,.65},{53,1.077,1.12,.93},{-88,1.10,1.085,.42},
 {160,1.24,1.198,.78},{-58,1.07,1.088,.52},{-53,1.096,1.065,1.07},{45,1.048,1.101,.47},
 {0,1.012,1.021,0},{49,1.094,1.049,.89},{66,1.111,1.068,1.12},{41,1.06,1.086,.77},
 {31,1.057,1.068,.87},{-39,1.038,1.096,.52},{18,1.057,1.027,.42},{0,1.018,1.054,.05},{0,1.04,1.002,0}};
struct Render{
 const Scene& sh;const Photo &im;int id,fr;float u,sec,dt,p,a,zoom,delta,rad,focus,glow,rate,energy;
 Render(const Scene&s,int f):sh(s),im(s.pic),id(s.id),fr(f){
   int len=sh.last-sh.first;u=float(f-sh.first)/max(1,len-1);dt=(f-sh.first)/fps;sec=f/fps;
   p=.64f*u+.36f*sc(u);
   Move m=blocking[id];
   float travel=min(1.f,len/(.56f*fps));
   m.arc*=travel;m.end=mix(m.beg,m.end,travel);
   if(id==25&&sh.hero)m=Move{0,1.125,1.068,0};
   if(sh.custom)m=Move{sh.travel,sh.beginZoom,sh.endZoom,sh.light};
   zoom=mix(m.beg,m.end,p);energy=m.energy;
   a=1;
   if(id==1){p=smooth(-.06f,1.29f,u);zoom=mix(m.beg,m.end,p);a=1;}
   if(id==9)zoom+=.022f*sinf(57*dt)*expf(-8*dt);
   if(id==10||id==13)p=1-powf(1-u,2.6f);
   if(id==13)p+=.028f*sinf(11*u)*sinf(PI*u);
   if(id==25){p=1-sq(1-u);zoom=mix(m.beg,m.end,p);a=1;dt+=sh.offset;}
   delta=m.arc*(p-.5f);
   rad=delta/R;focus= -320+1960*(.82f*u+.18f*sc(u));
   rate=(id==17?530.f:0.f);
   glow=id==1?smooth(0,.73f,u):id==24?smooth(.07f,.96f,u):.24f+.76f*smooth(0,.45f,u);
 }
 // Both tree and rock hold focus; advected layers render at different depths.
 RGB atmosphere(float x,float y,float d,RGB c)const{
   float X=x-640,Y=y-349;
   float sky=clamp1((c.z-30)/120.f);
   float w=0;
   if(id==1||id==2){
    float bed=smooth(0,48,d)*smooth(401,235,d);
    if(bed>0){
     float f=fbm((x+63*dt)*.0077f,(y-39*dt)*.015f);
     float h=fbm((x+122*dt)*.012f+f,(y-21*dt)*.020f-f);
     w=bed*smooth(.30,.75,h)*(.24f+.18f*sky);
     c=mix(c,id==1?RGB{251,191,136}:RGB{251,222,208},w);
    }
   }else if(id==25&&y>356){
    float bed=smooth(355,400,y)*smooth(80,180,lum(c)+c.z*.25f)*smooth(-.10,.20,(c.z-c.x+43.f)/150.f);
    if(bed>.01f){
      float f=fbm((x-62*dt)*.008f,3.4f+y*.014f+dt*.31f);
      float h=fbm(x*.011f-dt*.82f+f,y*.023f+dt*.36f-f*.61f);
      c=mix(c,RGB{255,229,207},bed*.46f*smooth(.32,.78,h));
    }
   }
   if(id==1||id==25){
     float t=id==1?glow:smooth(0,1.4f,dt);
     if(id==1)c*=.62f+t*.41f;else c*=.923f+t*.077f;
     float v=Y+(id==1?t*6:0);
     float xx=spot(X,v,200,116)*(.10f+.7f*glow);
     float rays=0;
     if(fabsf(Y)<200&&fabsf(X)<280){float th=atan2f(v,X);rays=(.6f+.20f*sinf(22*th+u)+.14f*sinf(35*th-.6f*u)+.08f*cosf(th*42));}
     c+=sun*(xx*(37+21*rays)+glow*(64*g(v/2.55f)*g(X/182.f)+115*spot(X,v,24,13)));
     if(id==1)c=mix(c,RGB{255,255,235},glow*smooth(9,4,sqrtf(X*X+v*v)));
     float dx=X+(id==1?244:320)-u*65;
     float dy=Y-136+u*24;
     c+=gold*(glow*9*spot(dx,dy,29,29));
   }
   return c;
 }
 // Specular highlights track the material, as a broad side light moves.
 RGB illuminate(float x,float y,float d,RGB c,float tx,float ty)const{
  float l=lum(c),xn=(x-640)/640.f;
  float phase=(id==6||id==8||id==13||id==15||id==20)?1280-focus:focus;
  float e=x-phase+.31f*(y-390)+45*xn*xn;
  float lamp=energy*(.34f+.66f*smooth(-4,9,d));
  float bright=smooth(55,240,l),clip=1-.80f*smooth(180,255,l);
  float rim=g(d/8);
  float wide=g(e/298.f),spec=g(e/64.f);
  if(id==5||id==6||id==8||id==11||id==13||id==15||id==16||id==18||id==19||id==20||id==21){
   RGB tint=(id==18||id==19)?RGB{.56,.83,1}:gold;
   float micro=0;
   if(d>0&&wide>.06f){
    RGB n=im.fast(tx-2.45f,ty+.9f)-im.fast(tx+2.45f,ty-.9f);
    micro=smooth(3,42,lum(n));
   }
   c*=1-.096f*lamp;
   c+=lamp*tint*(wide*(4+bright*36+micro*52)*clip+spec*(14*bright+micro*73+rim*40));
  }else{
   c*=1+lamp*(wide*.17f-.067f);
   c+=gold*(wide*lamp*clip*(19*bright+9*rim));
  }
  if(id==12){
    float luma=(.61f+.42f*smooth(0,.56f,u)+.055f*sinf(4*PI*u))*smooth(-7,5,d);
    c=mix(c,c*RGB{1.02f,.94f,.82f}*(luma+.1f),smooth(-1,2,d));
    c+=sun*(spot(x-940+200*u,d-185,330,226)*(36+31*u));
  }
  if(id==14){
    float s=spot(x-1180+1300*u,d-136,345,145);
    c+=RGB{19,15,9}*s;
  }
  if(id==18&&d>89){
    float f=smooth(-.02,.12,u-x*.00056f)*smooth(70,8,c.z-c.x)*smooth(105,220,d);
    c+=sun*(f*67.f*smooth(55,172,lum(c)));
  }
  if(id==19){float e2=x+73*sinf(.015f*d)-1630*p+95;float a2=g(e2/134);
    c+=cool*(a2*(8.f+65.f*bright)*smooth(0,28,d));}
  return c;
 }
 RGB river(float x,float y,float d)const{
   // Boat heads upstream. The camera follows the shore rather than the wake.
   float aMove=dt*107.f-13.f, ax=x+aMove,ay=y+aMove*.427f;
   float u1=clamp1((x-980)*.01f);
   float fx=x+u1*aMove,fy=y+u1*aMove*.427f;
   fx=min(fx,1277.f);
   float jitter=fbm(x*.018f,y*.062f+dt*1.7f);
   RGB river=im.sample(fx,min(fy,horizon(fx)-5.f));
   if(ax>1238&&x>1030){
     float eta=ay-350-(ax-1225)*.405f;
     float l=ax-1227,spread=l*.385f;
     float edge=abs(eta)-spread-3.0f*(jitter-.5f);
     float parallel=g(edge/3.8f)+.62f*g((edge+6.f)/3.f)+.30f*g((edge+13.2f)/2.5f);
     float foam=g((eta-1.2f*sinf(l*.2f+6*dt))/(3.7f+l*.042f))*g(l/106);
     float ripple=(.54f+.46f*sq(cosf(eta*.47f+dt*5+x*.12f)))*g(eta/(4.f+.22f*l));
     float qx=918+ax-1227; RGB water=im.fast(qx,min(ay*.759f,horizon(qx)-18.f));
     water+=cool*((parallel*42.f+foam*81.f+ripple*13.f)*(.38f+.82f*jitter));
     river=mix(river,water,smooth(1238,1273,ax));
   }
   float normal=fbm(x*.033f+dt*1.65f,y*.139f+dt);
   float shine=smooth(.57,.85,normal)*smooth(.49,.84,jitter);
   return river+white*(64*shine)+RGB{2,11,14}*(normal-.5f);
 }
 RGB rail(float x,float y,float d,RGB c)const{
   // Cylindrical carriage coordinates on a fixed viaduct. The couplers repeat.
   float ax=x-640.f;float carH=126+ax*ax*.000094f;
   float t=(d-.15f)/carH;
   if(t>1.04f||d<0)return c;
   float phi=asinf(ax/R);
   // 144-degree shutter motion sampling, arc-length coupling.
   float turn=phi*R-490*(dt-.319f);
   constexpr float section=571.f;
   RGB cab=RGB{0,0,0};
   for(int h=-3;h<=3;h++){
    float rel=turn-18.f+h*1.16f;
    float cx=rel-section*floorf(rel/section+.5f);
    float xs=658.f+R*sinf(cx/R)*(1.f-.048f*t);
    float ys=horizon(xs)+t*(126+sq(xs-640)*.000091f);
    cab+=im.fast(xs,ys);
   }
   cab/=7.f;
   if(t>.38&&t<.86)cab+=cool*(29.f*g((x-500-350*u)/140.f));
   return mix(c,cab,smooth(-.25,1.3,d)*smooth(1.013,.978,t));
 }
 RGB kitchen(float x,float y,float d,RGB c)const{
   float X=x-640.f,Y=y-349.f;
   float temp=spot(X,Y,650,340);
   if(y<590&&temp>.01f){
    // Backlit steam: integrate the density of three drifting convection layers.
    float density=0;
    for(int i=0;i<3;i++){
     float time=dt+i*4.1f;
     float h=(503-y)*.006f;
     float f=fbm(.0054f*x+i*7.3f+.18f*time,y*.0085f+time*.95f);
     float xx=(x-(367+i*262)+61.f*sinf(h*2.86f+time*.99f)+95*(f-.5f))/(98+38*h);
     float curl=fbm(xx*.76f+7.3f*i+f*.77f,y*.013f+1.41f*time);
     float whorl=fbm(xx*1.74f-curl*1.7f,y*.019f+time*2.29f);
     float m=.53f*curl+.47f*whorl;
     density+=g(xx*.81f)*smooth(.31f,.8f,m)*(.21f+g((m-.56f)/.091f)*.67f);
    }
    float opacity=temp*.39f*density*smooth(553,341,y)*smooth(-70,160,y);
    c=mix(c,RGB{248,224,191},opacity);
   }
   float flare=glow*(.4f+.6f*u);
   c+=sun*(flare*(spot(X,Y,150,79)*68+spot(X,Y,227,2.8f)*92+spot(X,Y,25,9)*143));
   if(d>104){
     float phase=fbm(x/44+dt*.61f,y/13+dt);
     float l=lum(c);
     c+=gold*(smooth(.59,.83,phase)*smooth(160,228,l)*46);
   }
   return c;
 }
 RGB renderPoint(float x,float y)const{
   float h=horizon(x),d=y-h,X=x-640.f;
   float tx=x,ty=y;
   float plane=d>=0?1:.14f;
   float k=1.f/zoom;
   // Sample the physical disc in polar coordinates so its crest is stationary.
   if(id==25){
     tx=640+X*k;ty=349+(y-349)*k;
     if(sh.hero){tx-=min(37.f,638.f*(1-k))*(1-.62f*p);}
   }else{
     float dist=R-(y-349);
     float ca=cosf(rad*plane),sa=sinf(rad*plane);
     float xp=ca*X-sa*dist;
     float z=dist*ca+X*sa;
     float radial=R-sqrtf(xp*xp+z*z);
     float sinc=xp/(R-radial);

     float factor=k*(R-radial)/(R-radial*k);
     float st=sinc*factor;
     tx=640+(R-radial*k)*st;
     ty=349+R-(R-radial*k)*sqrtf(max(.01f,1-st*st));
     if(d<0){ // The background is its own distant plane.
       float ks=1/(1+(zoom-1)*.48f);
       if(id==1||id==2)ks=k;
       tx=640+(X-delta*.155f)*ks;
       ty=horizon(tx)+d*ks;
       // preserve the horizon at the extreme edges
       ty=min(ty,horizon(tx)-.25f);
     }
   }
   if(id==7||id==8){ // Keep the paper and clay horses in matching positions at the cut.
    float shift=(id==7?(p-1)*43.f:p*43.f);
    tx=640+(X-shift)*(id==7?mix(.909f,.93f,p):mix(.93f,.904f,p));
    ty=horizon(tx)+d*(id==7?mix(.909f,.93f,p):mix(.93f,.904f,p));
   }
   RGB col=im.sample(tx,ty);
   if((id==10||id==13)&&d>0){
     float kernel=(id==13?2.25f:1.84f)*powf(1-u,1.6f);
     RGB blur=col;
     for(int n=-2;n<=2;n++)if(n)blur+=im.fast(tx+n*kernel,ty+n*kernel*(tx-640)/R);
     col=mix(col,blur*.2f,clamp1(kernel*1.35f));
   }
   if(id==3&&d<1){
    col=mix(river(x,y,d),col,smooth(-2,1,d));
   }
   if(id==1||id==2||id==25)col=atmosphere(x,y,d,col);
   if(id==17)col=rail(x,y,d,col);
   if(id==24)col=kitchen(x,y,d,col);
   if(energy>.001f)col=illuminate(x,y,d,col,tx,ty);
   if(id==9){
    col+=sun*(21*expf(-12*dt)*spot(x-550,d-60,610,124));
   }
   if(id==11){
    // Moving pearl reflections are confined to the enamel setting.
    float xs[]={59,167,270,404,505,623,714,827,930,1032,1144};
    float ys[]={456,432,406,390,374,371,383,391,411,422,447};
    for(int i=1;i<11;++i){
     float dx=tx-xs[i],dy=ty-ys[i];
     if(fabsf(dx)<74&&fabsf(dy)<64){
      float intensity=g((u-.055f-.087f*i)/.095f);
      col+=gold*intensity*(72*spot(dx,dy,18,18)+120*spot(dx,dy,43,1.6f)+66*spot(dx,dy,1.6f,22));
     }
    }
   }
   if(id==21&&tx>540&&tx<1020&&ty>486){
     // A bead gathers on the pear, accelerates, then leaves a narrow wet track.
     float fall=96.f*u*u,yy=538+fall;
     float xx=656.f+fall*.25f+3.f*sinf(4*u);
     float dx=tx-xx,dy=ty-yy;
     float rx=20.f-3*u,ry=16+7*u;
     float r2=sq(dx/rx)+sq(dy/ry);
     float trail=smooth(535,560,ty)*smooth(yy,yy-19,ty)*g((dx-.245f*dy)/5.5f);
     col=mix(col,col*RGB{.85,.82,.78}+gold*11.f,trail);
     col+=white*(22*trail*g((dx-.245f*dy+3)/1.25f));
     if(r2<1.5f){
       float normal=sqrtf(max(0.f,1-r2));
       RGB through=im.fast(tx-dx*normal*.74f,ty-dy*normal*.85f);
       RGB shade=through*(.77f+.24f*normal+.08f*dy/ry);
       shade+=gold*(84*spot(dx-4,dy-9,9,6));
       shade+=white*(194*spot(dx+9,dy+7,3.4f,5.6f)+55*g((r2-.80f)/.16f)*g((dy+9)/9.f));
       col=mix(col,shade,smooth(1.21f,.84f,r2)*smooth(-.1,.23,u));
     }
   }
   if(id==20||id==21){
     float sp=smooth(170,234,lum(col))*g((x-focus+.2f*(d-150))/128.f);
     col+=white*sp*52;
   }
   // A soft lens falloff, rolled highlights and one exposure for all cameras.
   float vign=1-.055f*(sq(X/640.f)+sq((y-360)/360.f));
   col*=vign*1.022f;
   col=mix(RGB(lum(col)),col,1.023f);
   for(int k=0;k<3;k++)if(col[k]>228)col[k]=228+28*(1-1.f/(1+(col[k]-228)*.041f));
   return col;
 }
 void particlesPass(vector<RGB> &canvas)const{
   auto dot=[&](float x,float y,float rx,float ry,float angle,float intensity,RGB tint,int style){
    x*=S;y*=S;rx*=S;ry*=S;
    float r=max(rx,ry)*1.85f+2.f;
    if(x<-r||y<-r||x>W+r||y>H+r)return;
    int l=max(0,int(x-r)),right=min(W-1,int(x+r)),t0=max(0,int(y-r)),b0=min(H-1,int(y+r));
    auto co=cosf(angle),si=sinf(angle);
    for(int iy=t0;iy<=b0;iy++)for(int ix=l;ix<=right;ix++){
      float px=(ix+.5f)-x,py=(iy+.5f)-y;
      float a=(px*co+py*si)/rx,b=(py*co-px*si)/ry;
      float rho=a*a+b*b;RGB& base=canvas[iy*W+ix];
      if(style==1){
       float edge=smooth(1.12f,.41f,rho+.092f*sinf(a*7+angle));
       base=mix(base,tint*(.71f-.19f*b),intensity*edge);
      }else if(style==2){
       float edge=smooth(1.10f,.69f,a*a+fabsf(b));
       base=mix(base,tint*(.66f+.15f*b+.23f*g(5*b)),edge*intensity);
      }else base+=tint*intensity*negexp(rho*1.33f);
    }
   };
   if(id==4){ // Rain streaks stop on the roof line.
    for(auto &q:particles){
     float x=q.x*1490-105+dt*72,y=fmodf(q.y*760+(310+440*q.z)*dt,760)-100;
     if(y>horizon(x)+24||q.z<.40f)continue;
     dot(x,y,.50f+q.z*.97f,7.f+q.vy*21.f,-.12f,48*q.vy*q.z,white,0);
    }
   }
   if(id==9||id==23||id==22){
    bool tea=id==22,drum=id==9;
    for(unsigned i=0;i<(drum?260:tea?23:82);i++){
     auto &q=particles[i];
     float tt=dt-(drum?.021f:tea?.044f:.083f)*q.birth;if(tt<0)continue;
     float dx=(q.x-.5f)*(drum?934.f:tea?1170.f:690.f);
     float x=640+dx+tt*(q.vx*495+128),v0=drum?520:tea?715:670;
     float y=horizon(x)+(drum?16:tea?121:47)+25*q.y-tt*(v0*(.44f+.63f*q.vy)-tt*(drum?845:tea?941:822));
     float r=drum?(.5f+1.65f*q.r):tea?(10+22*q.r):(1.4f+5.2f*q.r);
     float amp=smooth(.51f,.98f,q.z)*.54f+.41f;
     float depth=max(.1f,.4f+.6f*abs(cosf(q.roll+dt*7.53f)));
     float alpha=amp*smooth(tea?.72f:drum?.52f:.68f,tea?.53f:drum?.28f:.29f,tt)*smooth(0,.048f,tt);
     // Keep small pieces out of the label aperture.
     alpha*=1-.98f*smooth(221.f,124.f,fabsf(x-640))*smooth(85,26,fabsf(y-297));
     if(alpha<=0||y>horizon(x)+211)continue;
     if(tea)dot(x,y,r,depth*r*.21f,q.roll+dt*(3.f+8*q.vy),alpha,RGB{138,156,32}*(.5f+.68f*q.az),2);
     else if(drum)dot(x,y,r,r,0,alpha*230.f,gold,0);
     else dot(x,y,r,depth*r*.73f,q.roll+dt*5,alpha,RGB{255,173,65}*(.89f+.39f*q.az),1);
    }
   }
   if(id==7||id==8||id==12||id==15||id==16||id==25){
    for(int i=0;i<38;++i){
     const P &q=particles[i];
     float a=q.roll*8+dt*3,x=1280*q.x+dt*(17+q.vx*41),y=53+q.y*624-dt*18+q.az*4*sinf(a);
     if(id==25&&y<340)continue;
     float radius=.5f+q.z*q.z*2.3f;
     dot(x,y,radius,radius,0,(.53f+.42f*sinf(a))*q.r*(id==25?42:65),gold,0);
    }
   }
 }
 void draw(uint8_t* out)const{
   vector<RGB> surf(W*H);
   for(int y=0;y<H;y++)for(int x=0;x<W;x++){
    surf[y*W+x]=renderPoint((x+.5f)/S-.5f,(y+.5f)/S-.5f);
   }
   particlesPass(surf);
   for(int j=0;j<H;++j)for(int i=0;i<W;++i){
     int idx=j*W+i;
     RGB c=surf[idx];
     if(i>2&&i<W-3&&j>2&&j<H-3){
       RGB b=(surf[idx+2]+surf[idx-2]+surf[idx+2*W]+surf[idx-2*W])*.25f;
       float acutance=.275f*min(1.f,15.f/(fabsf(lum(c)-lum(b))+.01f));
       c+=(c-b)*acutance;
     }
     float grain=(hash1(uint32_t(idx)+uint32_t(fr)*34322331u)-.5f)*3.75f;
     c+=grain;
     c=sh.label.compose(i,j,c,a);
     for(int k=0;k<3;k++)out[3*idx+k]=tobyte(c[k]);
   }
 }
};
int main(int argc,char**argv)try{
 if(argc!=5)return 2;
 setupParticles();
 FT_Library lib;FT_Init_FreeType(&lib);
 if(FT_New_Face(lib,argv[1],atoi(argv[2]),&face))throw runtime_error("Font or face not found");
 fps=stof(argv[3]);
 const int threads=max(1,min(12,atoi(argv[4])));
 vector<vector<uint8_t>> buffers(threads,vector<uint8_t>(W*H*3));
 ifstream fin("cues.txt");
 Scene s;
 while(fin>>s.first>>s.last>>s.dark>>s.asset>>s.id>>s.hero>>s.tag>>s.offset
          >>s.custom>>s.travel>>s.beginZoom>>s.endZoom>>s.light){
  fin.get();
  getline(fin,s.name);
  if(s.id<0||s.id>=size(blocking)||s.last<=s.first)throw runtime_error("Invalid cue");
  s.label=Title();
  s.label.make(s.name,s.dark,s.tag);
  s.pic.load(to_string(s.asset)+".rgb");
  for(int k=s.first;k<s.last;k+=threads){
    vector<thread> pool;int n=min(threads,s.last-k);
    for(int t=0;t<n;t++)pool.emplace_back([&,t]{Render(s,k+t).draw(buffers[t].data());});
    for(auto& th:pool)th.join();
    for(int i=0;i<n;i++)if(fwrite(buffers[i].data(),1,W*H*3,stdout)!=W*H*3)return 5;
  }
 }
 FT_Done_Face(face);FT_Done_FreeType(lib);return 0;
}catch(const exception& ex){cerr<<ex.what()<<"\n";return 8;}
