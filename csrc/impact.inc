// Original RGBA frame strips packed by scripts/pack_effects.ps1.
static Texture2D clips[8];
static void load_clips(void) {
    const char *files[]={"5_23","1_29","5_22","7_14","3_15","3_6","7_5","7_15"};
    for (int i=0;i<8;i++) {
        clips[i]=LoadTexture(TextFormat("assets/vfx/beat_%s.png",files[i]));
        if (clips[i].id) SetTextureFilter(clips[i],TEXTURE_FILTER_POINT);
        else TraceLog(LOG_ERROR,"Missing combat clip %s",files[i]);
    }
}

void rlb_draw_impact(int32_t kind,float x,float y,float age,float scale,int32_t direction,uint32_t rgba) {
    int gate = kind==8;
    if(gate)kind=7;
    if (kind<0 || kind>=8 || age<0 || age>=1 || scale<=0) return;
    Texture2D clip=clips[kind];
    if (!clip.id || !clip.height) return;
    int n=clip.width/clip.height;
    int frame=(int)(age*n);
    float cell=(float)clip.height;
    const float sizes[]={330,248,235,270,224,270,255,248};
    float side=scale*sizes[kind];
    Rectangle src={frame*cell,0,cell,cell};
    Rectangle dst={x,y,side,side};
    Color tint=unpack_rgba(rgba);
    if(kind==0 || kind==5 || kind==7) {
        // Preserve the source's light ramp when applying weapon and elemental hues.
        tint.r=(tint.r+255)/2; tint.g=(tint.g+255)/2; tint.b=(tint.b+255)/2;
    } else tint=(Color){255,255,255,tint.a};
    if(gate) {
        dst.width=side*.68f;
        dst.height=side*1.1f;
        DrawTexturePro(clip,src,dst,(Vector2){dst.width*.5f,dst.height*.5f},0.f,tint);
        return;
    }
    DrawTexturePro(clip,src,dst,(Vector2){side*.5f,side*.5f},
                   kind==0 ? 90.f-45.f*direction : 0.f,tint);
}

void rlb_draw_weapon(int32_t id,int32_t slot,float x,float y,float angle,float length) {
    if(id<0 || id>=MAX_TEXTURES || !g_tex_used[id]) return;
    Rectangle src={(slot%8)*64,(slot/8)*64,64,64};
    Rectangle dst={x,y,length,length};
    DrawTexturePro(g_textures[id],src,dst,(Vector2){length*.5f,length*.85f},angle*RAD2DEG+90,WHITE);
}
