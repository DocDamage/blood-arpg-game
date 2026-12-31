// Build articulated combat frames directly from the eight pack rotations.
// Each rig is in a 92px cell, feet at 86. Screen angles are clockwise.
#include "raylib.h"
#include <cmath>
#include <cstdio>
#include <algorithm>
#include <vector>
constexpr int N=208;
struct Rig { int hx,hy,sx,sy; };
// Wrist landmarks, ordered S, SE, E, NE, N, NW, W, SW.
struct Cast{int id;int hand[8];int height;int action;float strength;};
// action: 0 glaive, 1 blade, 2 staff, 3 unarmed, 4 greatsword,
// 5 wings, 6 walking building, 7 coils, 8 scythe
const Cast roster[]={
 {71,{26,32,45,57,68,66,43,34},58,0,1},
 {241,{76,62,54,28,21,23,33,68},46,6,.65},
 {75,{28,34,44,56,60,60,37,33},55,3,1.2},
 {166,{24,31,39,58,67,58,35,35},58,4,.94},
 {134,{23,31,44,60,64,60,40,30},54,3,1.08},
 {84,{24,26,39,58,68,61,41,32},60,3,.85},
 {195,{28,30,48,61,64,58,36,37},61,1,.95},
 {123,{29,31,43,59,63,59,32,33},57,1,1.15},
 {118,{24,30,42,59,64,58,35,30},46,2,.91},
 {251,{32,42,47,55,60,55,42,36},60,3,1.32},
 {180,{68,57,48,31,28,30,40,61},42,7,1.1},
 {31,{34,33,45,50,64,61,40,36},56,1,.94},
 {165,{26,35,42,61,67,59,35,34},55,5,1.05},
 {98,{27,32,42,56,65,62,33,33},60,1,1.12},
 {221,{21,25,42,62,68,65,31,32},62,1,.8},
 {114,{29,34,46,57,64,60,38,38},55,1,1.17},
 {11,{20,30,47,71,74,60,43,26},51,1,.90},
 {220,{57,60,58,28,30,30,36,60},45,8,.98},
 {10,{28,35,47,62,66,59,37,30},43,2,.95},
 {145,{22,24,39,56,65,66,23,29},58,1,.85}
};
Rig anchor(const Cast& model,int d){
 int x=model.hand[d],y=model.height;
 int shoulder=46+int((x-46)*.65f);
 return {x,y,shoulder,y<48?30:34};
}
// Foot stride, knee lift, pelvis drop, torso pitch, sword arm, blade angle,
// shoulder rotation in eighth turns, forward transfer and wing spread.
struct Key {float stride,lift,drop,lean,arm,blade;int turn;float drive,wing;};
const Key keys[][8]={
 {{},{0,0,0,0,2,3,0,0,2},{0,0,-1,1,3,5,0,0,4},{0,0,-1,1,4,6,0,0,6},{0,0,-1,0,3,4,0,0,5},{0,0,0,0,2,3,0,0,3},{0,0,0,0,1,1,0,0,1},{}},
 {{8,0,3,7,-10,-12,0,0,5},{5,-4,1,9,-6,-7,0,0,3},{0,-6,-2,8,0,0,0,0,0},{-5,-3,0,6,6,6,0,0,-3},{-8,0,3,5,10,12,0,0,-5},{-5,4,1,6,6,7,0,0,-3},{0,6,-2,7,0,0,0,0,0},{5,3,0,8,-6,-6,0,0,3}},
 // Overhead cleave. The off foot plants as the weapon descends.
 {{2,0,2,-3,12,20,0,0,2},{5,0,4,-9,38,65,0,-2,8},{7,0,6,-12,69,114,1,-4,14},{8,0,4,-9,90,136,1,-4,19},{10,0,0,3,70,90,0,2,10},{12,0,9,23,24,-12,0,8,-9},{9,0,11,18,7,-22,-1,6,-10},{4,0,4,9,0,-9,0,2,-4}},
 // Channel, spread the wings, then drive the focus forward.
 {{0,0,2,-3,6,10,0,0,3},{1,0,3,-7,19,25,0,0,9},{2,0,1,-8,35,44,0,0,15},{3,0,-2,-10,50,57,0,0,21},{4,0,-3,-8,60,66,0,0,26},{5,0,4,12,48,35,0,5,-2},{4,0,5,9,31,23,0,3,-6},{1,0,1,2,10,8,0,0,0}},
 // Thrust. Hand draws behind hip before a full stride.
 {{2,0,3,2,-9,-9,0,0,0},{4,0,6,5,-22,-17,0,-2,3},{6,0,10,9,-31,-24,0,-4,8},{7,0,11,11,-33,-26,0,-5,12},{10,3,7,17,-6,2,0,0,8},{13,0,6,24,41,33,0,11,-7},{10,0,7,16,34,23,0,7,-5},{6,0,4,8,12,8,0,3,-2}},
 // Buckle, kneel, then get a foot back under the hips.
 {{1,0,1,-13,12,19,0,-3,5},{3,0,5,-18,16,35,0,-5,12},{5,0,10,-7,3,7,0,-3,4},{5,0,14,12,-11,-19,0,0,-5},{4,0,16,20,-15,-26,0,1,-12},{5,0,12,16,-7,-16,0,0,-6},{4,0,7,10,-4,-8,0,0,-3},{2,0,3,4,0,-3,0,0,0}},
 // Guard and counter.
 {{1,0,2,1,7,11,0,0,0},{3,0,4,3,17,22,0,0,3},{4,0,6,5,28,40,0,0,5},{5,0,7,6,38,54,0,0,7},{5,0,7,6,38,54,0,0,7},{4,0,5,5,28,38,0,0,5},{2,0,3,4,16,19,0,0,2},{}},
 // Vault, upstroke, downstroke, dive, landing
 {{5,0,10,12,-16,-22,0,0,-12},{9,0,13,16,-26,-34,0,-2,-21},{5,6,-4,-12,45,63,0,1,33},{-5,8,-3,-8,73,104,0,3,-20},{6,-8,-2,-6,81,115,0,3,34},{10,7,1,27,47,55,0,7,-12},{13,0,12,26,5,-12,0,10,-25},{5,0,6,15,4,-6,0,4,-9}},
 // Open a gate, turn edge-on, emerge with the casting hand first
 {{1,0,0,-5,15,12,0,0,4},{4,0,-2,-10,54,55,0,0,8},{6,0,-4,-13,84,89,1,1,15},{3,0,-5,-5,94,106,2,4,17},{4,0,-4,12,74,86,-2,-4,9},{8,0,0,16,57,61,-1,-2,4},{7,0,5,8,31,34,0,1,2},{3,0,2,3,14,16,0,1,1}},
 // Shoulder rush
 {{4,0,5,-7,14,12,0,0,1},{7,0,11,-12,27,28,0,-3,4},{12,0,13,-17,39,42,0,-6,4},{11,-7,6,29,54,68,0,6,2},{-11,8,3,32,58,73,0,9,2},{14,-7,6,34,61,79,0,12,0},{12,0,11,26,36,45,0,9,-5},{5,0,5,12,17,21,0,2,-3}},
 // Turning sidestep
 {{4,0,4,4,-15,-23,0,0,0},{8,2,9,12,-31,-43,1,-3,6},{12,5,6,17,10,17,2,0,10},{5,8,3,7,43,64,3,2,14},{-6,-7,2,-6,76,95,4,3,15},{-10,-4,5,-11,88,120,5,5,11},{-6,0,8,4,57,72,6,2,5},{2,0,6,9,18,23,7,0,0}},
 // Coil, spring across the flank, settle
 {{2,0,4,7,9,12,0,0,4},{6,0,11,13,19,29,0,-2,10},{9,0,16,17,33,44,0,-5,15},{7,4,4,-16,53,76,0,-3,19},{-6,-5,-3,-19,76,88,0,0,17},{-9,-4,1,5,57,68,0,4,8},{8,0,13,24,21,34,0,7,-9},{3,0,7,12,11,14,0,2,-5}}
};
#include "boss_actions.inc"
struct P{float x,y;P operator+(P b)const{return{x+b.x,y+b.y};} P operator-(P b)const{return{x-b.x,y-b.y};}};
P rot(P p,float angle){float r=angle*DEG2RAD,c=cosf(r),s=sinf(r);return {p.x*c-p.y*s,p.y*c+p.x*s};}
struct Layer{
 Color pix[92*92]={};
 void put(int x,int y,Color c){pix[y*92+x]=c;}
 void paint(Image &out,int ox,int oy,P joint,P to,float angle,float ys=1){
  P a=rot({1,0},-angle),b={-a.y,a.x};
  for(int y=0;y<N;y++)for(int x=0;x<N;x++){
   float dx=x-104-to.x,dy=y-132-to.y;
   int u=floorf(joint.x+dx*a.x+dy*b.x+.5f),v=floorf(joint.y+(dx*a.y+dy*b.y)/ys+.5f);
   if(u<0||u>=92||v<0||v>=92)continue;
   Color c=pix[v*92+u];if(c.a>45)((Color*)out.data)[(oy+y)*out.width+ox+x]=c;
  }
 }
};
struct Body{ Layer torso,boots[2],arm,blade,wings[2];};
int main(int argc,char**argv){
 SetTraceLogLevel(LOG_ERROR);
 for(auto &model:roster){
  if(argc==2 && model.id!=atoi(argv[1]))continue;
  int b=model.action;
  std::vector<Body> parts(8); Layer lance,shaft;
  Image spear=LoadImage("assets/ui/pack_items.png");if(!spear.data)return 3;
  for(int y=10;y<=82;y++)for(int x=44;x<=48;x++){
   Color c=GetImageColor(spear,128+32+x-46,22+(y-10)*26/73);
   if(c.a>100)shaft.put(x,y,c);
  }
  UnloadImage(spear);
  for(int d=0;d<8;d++){
   char path[128];sprintf(path,"poses/%d.png",model.id*8+d);
   Image src=LoadImage(path);if(!src.data)return 1;
   ImageAlphaCrop(&src,.09f);int w=int(src.width*80.f/src.height+.5f);ImageResizeNN(&src,w,80);
   Color* data=LoadImageColors(src);Body &p=parts[d];auto r=anchor(model,d);
   int side=r.hx<46?-1:1;
   for(int j=0;j<80;j++)for(int i=0;i<w;i++){
    Color c=data[j*w+i];if(c.a<46)continue;
    int x=i+46-w/2,y=j+6;
    if(b==0){
     if(d==0 && ((x<26&&y>=57)||(x>=66&&y<34)) && abs(x+y-92)<11)lance.put(x,y,c);
     bool shaft=c.r>c.g*1.45f && c.r>c.b*1.22f && (x<30||x>62||d==4||d==5||y>60);
     if(shaft || (d==0 && ((x<25&&y>=59)||(x>=68&&y<32))) ||
         (d==1 && ((x<30&&y>59)||(x>63&&y<30))) ||
         (d==2 && y>61 && x>=44) || (d==3 && ((x<36&&y<30)||(x>59&&y>62))) ||
         (d==4 && ((x<22&&y<29)||(x>=68&&y>60))) ||
         (d==5 && ((x<24&&y<28)||(x>=68&&y>59))) ||
         (d==6 && x>54&&y<32) || (d==7 && ((x<31&&y>=56)||(x>=66&&y<31))))continue;
    }
    // Capture a complete weapon from the unobscured front view. Foreshortened
    // side views supply the grip, never a partial blade or a second hilt.
    if(d==0 && (b==1 || b==5)){
     int width=model.id==31?11:model.id==123||model.id==145?7:model.id==195?6:model.id==11?5:3;
     float slope=model.id==11?.0f:model.id==114?.53f:model.id==98?1.f:model.id==31?.92f:.82f;
     if(y>=r.hy-1 && x<=r.hx+width && fabsf(x-r.hx+(y-r.hy)*slope)<=width+1){
      lance.put(x,y,c);
     }
    }
    // Ice staff leans outward. Follow its actual centerline through the glove.
    if(model.id==118 && d==0 && abs(x-23-(y-24)*.11f)<(y<34?9:3.4f)){
     p.blade.put(x,y,c);continue;
    }
    if(model.id==118 && d==4 && x>=53 && y<34)continue;
    if(model.id==165 && d==2 && x>46 && y>=57 && abs(x-46-(y-57)*.7f)<4)continue;
    if((b==2 || b==6) && !(model.id==118&&d==0) && abs(x-r.hx)<= (y<33?9:3) && (abs(x-46)>12||y>47)){
     p.blade.put(x,y,c);continue;
    }
    if(b==8){
     // The scythe runs diagonally down to the hand. Keep the blade and haft together.
     bool right=d<=2||d==7;
     int u=right?x:92-x;
     if(y<18 || (u<31&&y<24) || (u>58&&y<30) || (u>51&&abs(u+y-101)<4)){
      if(d==0)p.blade.put(x,y,c);
      continue;
     }
    }
    if(b==4){
     int u=d==6?92-x:x;
     if((d<=2 || d==6 || d==7) && u>=r.hx-3 && abs(y-r.hy-(u-r.hx)*.36f)<7.5f){
      p.blade.put(x,y,c);continue;
     }
    }
    if((b==1 || b==5) && y>=r.hy && (x-r.hx)*side>=-4 && (x<36||x>56||d==2||d==6)){
     if(abs(x-46)>16 || abs(x-r.hx)<5){p.blade.put(x,y,c);continue;}
    }
    if(b==5 && (x<25||x>67) && y<=58){p.wings[x>46].put(x,y,c);continue;}
    float f=std::clamp((y-r.sy)/float(r.hy-r.sy),0.f,1.f);
    float mid=r.sx+(r.hx-r.sx)*f;
    if(y>=r.sy-5&&y<=r.hy+3&&fabsf(x-mid)<(b==0?5.6f:6.2f)){
     p.arm.put(x,y,c);
     if(y>r.sy+5 && (x-mid)*side>0 && abs(x-46)>12)continue;
    }
    if(y>=55)p.boots[x>=46].put(x,y,c);
    if(y<=59)p.torso.put(x,y,c);
   }
   if(b==4 || b==1 || b==5){
    // Extend only the original garment pixels occluded by the weapon.
    for(int x=30;x<=62;x++)for(int y=55;y<85;y++){
     if(!p.blade.pix[y*92+x].a)continue;
     int top=y-1,bot=y+1;
     while(top>54&&p.blade.pix[top*92+x].a)--top;
     while(bot<86&&p.blade.pix[bot*92+x].a)++bot;
     Color a=p.boots[x>=46].pix[top*92+x],z=p.boots[x>=46].pix[bot*92+x];
     if((z.a || (b==4 && a.a && y<77)) && (a.a||top==54))p.boots[x>=46].put(x,y,a.a&&(!z.a||y-top<bot-y)?a:z);
    }
   }
   UnloadImageColors(data);UnloadImage(src);
  }
  Image out=GenImageColor(26*N,32*N,BLANK);
  for(int clip=0;clip<13;clip++)for(int dir=0;dir<8;dir++)for(int frame=0;frame<8;frame++){
   Key k=clip==12?signature(model.id,frame):keys[clip][frame];
   k.lean*=model.strength;k.arm*=model.strength;k.drive*=model.strength;
   if(b==7){k.lift=k.stride=0;k.drop*=.5f;}
   if(b==6){k.lean*=.6f;k.drop*=.5f;k.stride*=.65f;}
   if(b==2 || b==6 || b==8){k.blade*=-.47f;k.arm*=.48f;}
   if(clip<7 && (b==3||b==7||b==6||b==4||b==8))k.turn=0;
   int d=(dir+k.turn+8)%8;
   int index=(clip*8+dir)*8+frame,ox=index%26*N,oy=index/26*N;
   Body &p=parts[d];auto r=anchor(model,d);
   float fx=sinf(dir*PI/4),fy=cosf(dir*PI/4),sign=r.hx<46?1.f:-1.f;
   float tilt=k.lean*fx,leanY=1-k.lean*fy*.004f;
   P hip={k.drive*fx,-30+k.drop+k.drive*fy*.58f};
   auto body=[&](float x,float y){return hip+rot({x-46,(y-56)*leanY},tilt);};
   float armAngle=tilt+k.arm*(d==2?-1.f:d==6?1.f:sign);
   P elbow=body(r.sx,r.sy),hand=elbow+rot({float(r.hx-r.sx),float(r.hy-r.sy)},armAngle);
   // Use the same joint transform for gauntlet and weapon on high lifts.
   float swingSign=d==2?-1.f:d==6?1.f:sign;
   if(d==2||d==6)armAngle=tilt+k.arm*swingSign*.80f;
   hand=elbow+rot({float(r.hx-r.sx),float(r.hy-r.sy)},armAngle);
   for(int side=0;side<2;side++){
    float s=side?1:-1;
    if(b==5)p.wings[side].paint(out,ox,oy,{46+19*s,35},body(46+19*s,35),tilt-s*k.wing);
    float stride=s*k.stride;
    p.boots[side].paint(out,ox,oy,{46,56},hip,-stride*(fx+.23f*fy),std::max(.36f,1-(hip.y+30+std::max(0.f,s*k.lift)-fy*stride*.43f)/30));
   }
   auto weapon=[&](){
    if(b==0){
     float base[]={-13,-20,-55,-96,-90,-85,-5,-2};
     float angle=base[d]+k.blade*swingSign;
     if((clip==4 || clip==2 || clip==12) && (frame==5 || frame==6)){
      float contact[]={-55,105,45,-5,-55,76,45,5};
      angle=contact[dir]+(frame==6?9:0);
     }
     shaft.paint(out,ox,oy,{46,46},hand,angle+45);
     // Both tips and the pole are cut from the Valkyrie's own weapon.
     lance.paint(out,ox,oy,{46,46},hand,angle);
    }else if(b==8){
     parts[0].blade.paint(out,ox,oy,{57,45},hand,k.blade*sign+tilt+(d>=3&&d<=6?-75:0));
    }else if(b==1||b==5||b==4||b==2||b==6){
     Rig front=anchor(model,0);
     float angle=k.blade*swingSign+tilt;
     if(b==4)angle=tilt-k.blade*swingSign+(d>=4&&d<=6?134:0);
     if(b==1||b==5){
      if(d==2||d==3||d==4||d==5)angle-=model.id==11?0:78;
      if(d==2||d==6)angle=tilt+(d==2?-1:1)*(k.blade*.72f)+(d==2?-78:0);
      lance.paint(out,ox,oy,{float(front.hx),float(front.hy)},hand,angle);
     }else {
      if(model.id==118 && (d==2||d==3||d==4))angle+=28;
      parts[0].blade.paint(out,ox,oy,{model.id==118?25.f:float(front.hx),float(front.hy)},hand,angle);
     }
    }
   };
   bool behind=d>=3&&d<=5;
   if(behind)weapon();
   p.torso.paint(out,ox,oy,{46,56},hip,tilt,leanY);
   if(!behind)weapon();
   p.arm.paint(out,ox,oy,{float(r.sx),float(r.sy)},elbow,armAngle);
   // Cull isolated fragments left by source rotations outside the body.
   if(b!=0&&b!=7&&b!=3){
    auto pixels=(Color*)out.data;
    unsigned char seen[N*N]={};int q[N*N];
    for(int y=1;y<N-1;y++)for(int x=1;x<N-1;x++){
     int a=y*N+x;if(seen[a]||!pixels[(oy+y)*out.width+ox+x].a)continue;
     q[0]=a;seen[a]=1;int n=1;
     for(int j=0;j<n;j++){
      int u=q[j]%N,v=q[j]/N;
      for(int yy=std::max(0,v-1);yy<=std::min(N-1,v+1);yy++)
       for(int xx=std::max(0,u-1);xx<=std::min(N-1,u+1);xx++){
        int z=yy*N+xx;if(!seen[z]&&pixels[(oy+yy)*out.width+ox+xx].a){seen[z]=1;q[n++]=z;}
       }
     }
     if(n<12)for(int j=0;j<n;j++)pixels[(oy+q[j]/N)*out.width+ox+q[j]%N]=BLANK;
    }
   }
  }
  char path[100];sprintf(path,"assets/cast/boss_%03d.png",model.id);
  if(!ExportImage(out,path))return 2;printf("%s\n",path);fflush(stdout);
  UnloadImage(out);
 }
}


