#include "raylib.h"
#include <cmath>
#include <algorithm>
#include <cstdio>
// Each key describes foot travel, lifted foot, shoulders, wrist elevation, drive and height.
struct Key {float step,lift,turn,hand,drive,rise;};
const Key keys[][8]={
 {{},{0,0,0,1,0,.4},{0,0,.4,1,0,1},{0,0,.4,1,0,1},{0,0,0,0,0,.5},{},{},{}},
 {{4,0,-1,0,1,0},{3,-2,-1,1,1,-1},{0,-3,0,1,1,1},{-3,-1,1,0,1,2},{-4,0,1,0,1,0},{-3,2,1,1,1,-1},{0,3,0,1,1,1},{3,1,-1,0,1,2}},
 {{0,0,-1,2,-1,0},{1,0,-2,4,-2,-1},{2,0,-3,6,-2,-2},{3,0,1,4,3,1},{4,0,3,0,6,-2},{3,0,2,-1,4,-3},{2,0,1,0,2,-2},{1,0,0,0,1,-1}},
 {{0,0,1,0,-2,0},{1,0,2,1,-4,1},{1,0,2,1,-5,0},{1,0,1,0,-3,-2},{0,0,0,-1,-2,-2},{0,0,0,-1,-1,-1},{},{}},
 {{0,0,-1,1,0,-2},{2,0,-2,2,1,-4},{4,1,-2,2,4,-6},{4,-1,0,2,5,-5},{2,-2,1,1,4,-4},{1,0,1,1,2,-3},{0,0,0,0,1,-1},{}},
 {{},{0,0,-1,1,0,-1},{0,0,-1,3,0,0},{0,0,-1,5,0,1},{0,0,0,6,1,2},{0,0,1,4,2,1},{0,0,1,2,1,0},{}}
};
float ramp(float x){return std::clamp(x,0.f,1.f);}
int main(int argc,char**argv){
 SetTraceLogLevel(LOG_ERROR);
 for(int id=atoi(argv[1]);id<atoi(argv[2]);++id){
 Image sheet=GenImageColor(512,3072,BLANK);
 for(int d=0;d<8;d++){
 char path[80];sprintf(path,"poses/%d.png",8*id+d);
 Image src=LoadImage(path);if(!src.data)return 1;
 ImageAlphaCrop(&src,.09f);Color *pixels=LoadImageColors(src);
 float scale=std::min(45.f/src.height,50.f/src.width);
 float fx=sin(d*PI/4),fy=cos(d*PI/4);
 for(int a=0;a<6;a++)for(int c=0;c<8;c++){
 Key k=keys[a][c];
 for(int y=0;y<64;y++)for(int x=0;x<64;x++){
 float X=x+.5f-32,Y=y+.5f-51;
 float u=X,v=Y;
 for(int it=0;it<3;it++){
 float h=-v/(scale*src.height),legs=ramp((.34f-h)*3.4f),top=ramp(h*2.8f);
 float side=std::clamp(u*.5f,-1.f,1.f),arm=ramp((fabs(u)-4)/6)*ramp((.86f-h)*5)*ramp((h-.2f)*6);
 float foot=legs*side*k.step, swing=arm*side*(k.turn-k.step*.45f);
 u=X-fx*(foot+top*k.drive+swing)-fy*k.turn*top*.5f;
 v=Y-fy*(foot*.65f+top*k.drive*.58f+swing)+top*k.rise+legs*std::max(0.f,k.lift*side)+arm*k.hand*(side>0?.65f:1.f);
 }
 int ix=floor(u/scale+src.width*.5f),iy=floor(v/scale+src.height);
 if(ix>=0&&iy>=0&&ix<src.width&&iy<src.height)
 ((Color*)sheet.data)[(y+(8*a+d)*64)*512+64*c+x]=pixels[iy*src.width+ix];
 }}
 UnloadImageColors(pixels);UnloadImage(src);
 }
 char dst[80];sprintf(dst,"assets/cast/%03d.png",id);if(!ExportImage(sheet,dst))return 2;
 UnloadImage(sheet);}
}
