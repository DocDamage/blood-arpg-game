#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
static WNDPROC original;
static HANDLE controller;
static ULONGLONG stamp;
static unsigned held,edges,pressed;
static float axes[6];
static void report(const BYTE *p,int n){
 if(n<11||p[0]!=1)return;
 int offset=n>=64?8:5;
 int h=p[offset]&15,b=p[offset+1];
 unsigned mask=0;
 if(h==7||h<=1)mask|=2;
 if(h>=1&&h<=3)mask|=4;
 if(h>=3&&h<=5)mask|=8;
 if(h>=5&&h<=7)mask|=16;
 int bits[]={128,64,32,16};
 for(int i=0;i<4;i++){
  axes[i]=p[1+i]/127.5f-1;
  if(p[offset]&bits[i])mask|=1u<<(5+i);
 }
 axes[4]=p[offset==8?5:8]/127.5f-1;
 axes[5]=p[offset==8?6:9]/127.5f-1;
 int btn[]={9,11,10,12,13,15,16,17};
 for(int i=0;i<8;i++)if(b&(1<<i))mask|=1u<<btn[i];
 if(p[offset+2]&1)mask|=1u<<14;
 if(!stamp)fprintf(stderr,"DualSense USB report received (%d bytes), sticks %d %d %d %d\n",n,p[1],p[2],p[3],p[4]);
 stamp=GetTickCount64();edges|=mask&~held;held=mask;
}
static LRESULT CALLBACK receive(HWND w,UINT msg,WPARAM wp,LPARAM lp){
 if(msg==WM_INPUT){
  RAWINPUT buf[64];UINT size=sizeof(buf);
  if(GetRawInputData((HRAWINPUT)lp,RID_INPUT,buf,&size,sizeof(RAWINPUTHEADER))!=(UINT)-1&&buf->header.dwType==RIM_TYPEHID){
   if(controller!=buf->header.hDevice){
    RID_DEVICE_INFO info={0};UINT len=info.cbSize=sizeof(info);
    if(GetRawInputDeviceInfoW(buf->header.hDevice,RIDI_DEVICEINFO,&info,&len)!=(UINT)-1&&info.hid.dwVendorId==0x54c&&info.hid.dwProductId==0xce6)controller=buf->header.hDevice;
   }
   if(controller&&controller==buf->header.hDevice){
    RAWHID *hid=&buf->data.hid;
    for(UINT i=0;i<hid->dwCount;i++)report(hid->bRawData+i*hid->dwSizeHid,hid->dwSizeHid);
   }
  }
 }
 return CallWindowProcW(original,w,msg,wp,lp);
}
void ds_init(void *window){
 RAWINPUTDEVICE d={1,5,0,(HWND)window};
 if(RegisterRawInputDevices(&d,1,sizeof(d)))original=(WNDPROC)SetWindowLongPtrW(window,GWLP_WNDPROC,(LONG_PTR)receive);
}
int ds_active(void){return stamp&&GetTickCount64()-stamp<500;}
void ds_tick(void){pressed=edges;edges=0;if(!ds_active())held=pressed=0;}
int ds_button(int btn,int edge){return btn>=0&&btn<18&&(((edge?pressed:held)>>btn)&1);}
float ds_axis(int a){return a>=0&&a<6?axes[a]:0;}
int ds_pressed_any(void){return pressed!=0;}
