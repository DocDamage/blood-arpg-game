#include "raylib.h"
#include <cstdio>
#include <algorithm>
// Coordinates are in the source sheet's 384-wide contact proof.
// Each module has its own cut lines for jambs, cornice and footing.
struct Module { int pack,x,y,w,h,left,top,right,bottom; };
Module source[]={
 {10,9,41,23,30,3,6,3,7}, {5,159,61,21,38,2,8,2,6},
 {2,63,42,41,40,6,6,6,5}, {5,188,61,19,38,3,7,3,6},
 {0,27,114,67,47,5,6,5,11}, {1,11,38,30,29,4,6,4,5},
 {3,179,40,24,26,3,8,3,5}, {6,169,55,44,80,7,15,7,8},
 {7,51,47,25,65,5,10,5,7}, {7,92,49,27,62,6,9,6,7},
 {9,9,37,49,22,7,6,7,5}, {9,9,73,49,22,7,5,7,5},
 {2,224,42,40,39,5,6,5,5}, {13,163,62,59,74,5,12,5,10},
 {14,24,58,38,39,5,6,4,6}, {15,12,95,33,34,5,9,5,6},
 {17,79,70,46,30,6,11,6,5}, {18,18,53,30,28,4,10,4,4},
 {19,13,33,21,24,3,6,3,5}, {20,102,57,46,23,5,7,5,4}};
int main(){
 SetTraceLogLevel(LOG_ERROR);
 Image atlas=GenImageColor(240,960,BLANK);
 for(int z=0;z<20;z++){
  Module m=source[z];char path[64];sprintf(path,"wall%d.png",m.pack);
  Image img=LoadImage(path);if(!img.data)return 2;
  Color *colors=LoadImageColors(img);
  for(int kind=0;kind<5;kind++)for(int y=0;y<48;y++)for(int x=0;x<48;x++){
   bool inner=kind==4 && (x<6||x>=42)&&(y<8||y>=42);
   bool edgeX=(kind&1)||inner,edgeY=(kind&2)||inner;
   int left=edgeX?0:m.left,right=edgeX?0:m.right,top=edgeY?0:m.top,bottom=edgeY?0:m.bottom;
   float sx=m.x+left+(x+.5f)*(m.w-left-right)/48;
   float sy=m.y+top+(y+.5f)*(m.h-top-bottom)/48;
   if(m.pack==5 && edgeX && (x<9||x>=39)){
    sx=228+(x<9?x:47-x)*.85f;
    sy=158+(edgeY?0:8)+(y+.5f)*(edgeY?30:22)/48;
   }
   int u=int(sx*img.width/384),v=int(sy*img.width/384);
   ((Color*)atlas.data)[(z*48+y)*240+kind*48+x]=colors[v*img.width+u];
  }
  UnloadImageColors(colors);UnloadImage(img);
 }
 ExportImage(atlas,"assets/ui/walls.png");
}
