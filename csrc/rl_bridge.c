#include "raylib.h"
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_TEXTURES 256
#define MAX_SFX 32
#define MAX_MUSIC 26
#define MAX_LIGHTS 16
#define VIRTUAL_W 1280
#define VIRTUAL_H 720

static Texture2D g_textures[MAX_TEXTURES];
static int g_tex_used[MAX_TEXTURES];
static Texture2D g_tex_normal[MAX_TEXTURES];
static int g_tex_has_normal[MAX_TEXTURES];
static Texture2D g_tex_emissive[MAX_TEXTURES];
static int g_tex_has_emissive[MAX_TEXTURES];
static int g_tex_count = 0;

static Sound g_sfx[MAX_SFX];
static int g_sfx_ready[MAX_SFX];
static Music g_music[MAX_MUSIC];
static int g_music_ready[MAX_MUSIC];
static int g_current_music = -1;
static int g_audio_ready = 0;
static float g_master_vol = 0.85f;
static float g_ost_vol = 0.55f;
static float g_sfx_vol = 0.80f;

static RenderTexture2D g_canvas;
static int g_canvas_ready = 0;
static int g_using_gamepad = 0;
static int g_last_key_pressed = 0;
static int g_stick_nav_x = 0;
static int g_stick_nav_y = 0;
static float g_stick_rep_x = 0.0f;
static float g_stick_rep_y = 0.0f;
static int g_stick_pulse[4] = { 0, 0, 0, 0 }; // 0=up, 1=down, 2=left, 3=right
static float g_view_x = 0.0f;
static float g_view_y = 0.0f;
static float g_view_scale = 1.0f;

static Font g_font;
static int g_font_ready = 0;

// 2D Normal-Map Lighting + Emissive Glow Shader
static Shader g_lit_shader;
static int g_lit_shader_ready = 0;
static int g_loc_normal_map = -1;
static int g_loc_emissive_map = -1;
static int g_loc_has_normal = -1;
static int g_loc_has_emissive = -1;
static int g_loc_flip_x = -1;
static int g_loc_canvas_size = -1;
static int g_loc_ambient = -1;
static int g_loc_dir_light_dir = -1;
static int g_loc_dir_light_col = -1;
static int g_loc_light_count = -1;
static int g_loc_lights_pos = -1;
static int g_loc_lights_col = -1;

static float g_ambient[3] = { 0.66f, 0.62f, 0.74f };
static float g_dir_light_dir[3] = { -0.35f, 0.55f, 0.75f };
static float g_dir_light_col[3] = { 1.0f, 0.96f, 0.90f };
static int g_light_count = 0;
static int g_lights_dirty = 1;
static float g_lights_pos[MAX_LIGHTS * 4];
static float g_lights_col[MAX_LIGHTS * 4];

static const char *LIT_SPRITE_FRAG =
    "#version 330\n"
    "in vec2 fragTexCoord;\n"
    "in vec4 fragColor;\n"
    "uniform sampler2D texture0;\n"
    "uniform sampler2D normalMap;\n"
    "uniform sampler2D emissiveMap;\n"
    "uniform vec4 colDiffuse;\n"
    "uniform int hasNormal;\n"
    "uniform int hasEmissive;\n"
    "uniform float flipX;\n"
    "uniform vec2 canvasSize;\n"
    "uniform vec3 ambientColor;\n"
    "uniform vec3 dirLightDir;\n"
    "uniform vec3 dirLightCol;\n"
    "uniform int lightCount;\n"
    "uniform vec4 lightsPosRad[16];\n"
    "uniform vec4 lightsCol[16];\n"
    "out vec4 finalColor;\n"
    "void main() {\n"
    "    vec4 texel = texture(texture0, fragTexCoord);\n"
    "    if (texel.a < 0.01) discard;\n"
    "    vec4 base = texel * colDiffuse * fragColor;\n"
    "    vec3 N = vec3(0.0, 0.0, 1.0);\n"
    "    if (hasNormal == 1) {\n"
    "        vec4 nSample = texture(normalMap, fragTexCoord);\n"
    "        if (nSample.a > 0.05) {\n"
    "            N = normalize(nSample.rgb * 2.0 - 1.0);\n"
    "            N.x *= flipX;\n"
    "        }\n"
    "    }\n"
    "    vec3 lit = ambientColor;\n"
    "    if (hasNormal == 1) {\n"
    "        vec3 dirL = normalize(dirLightDir);\n"
    "        float ndl = clamp(dot(N, dirL) * 0.5 + 0.5, 0.0, 1.0);\n"
    "        float toon = mix(0.76, 1.14, smoothstep(0.30, 0.68, ndl));\n"
    "        float rim = pow(1.0 - max(N.z, 0.0), 2.0) * 0.28;\n"
    "        lit = ambientColor * toon + dirLightCol * rim;\n"
    "    }\n"
    "    // Dynamic point lights in virtual canvas coordinates\n"
    "    vec2 screenPos = vec2(gl_FragCoord.x, canvasSize.y - gl_FragCoord.y);\n"
    "    float lz = (hasNormal == 1) ? 44.0 : 56.0;\n"
    "    for (int i = 0; i < 16; i++) {\n"
    "        if (i >= lightCount) break;\n"
    "        vec3 toLight = vec3(lightsPosRad[i].x - screenPos.x, screenPos.y - lightsPosRad[i].y, lz);\n"
    "        float dist = length(toLight.xy);\n"
    "        float rad = max(lightsPosRad[i].z, 1.0);\n"
    "        if (dist < rad) {\n"
    "            float att = clamp(1.0 - dist / rad, 0.0, 1.0);\n"
    "            att = att * att;\n"
    "            float diff = 1.0;\n"
    "            if (hasNormal == 1) {\n"
    "                vec3 L = normalize(toLight);\n"
    "                diff = clamp(dot(N, L) * 0.65 + 0.35, 0.15, 1.0);\n"
    "            }\n"
    "            lit += lightsCol[i].rgb * (diff * att * lightsPosRad[i].w);\n"
    "        }\n"
    "    }\n"
    "    vec3 rgb = base.rgb * clamp(lit, vec3(0.38), vec3(1.65));\n"
    "    if (hasEmissive == 1) {\n"
    "        vec4 em = texture(emissiveMap, fragTexCoord);\n"
    "        float lum = max(em.r, max(em.g, em.b));\n"
    "        if (em.a > 0.05 && lum > 0.14) {\n"
    "            rgb += em.rgb * em.a * 1.15;\n"
    "        }\n"
    "    }\n"
    "    finalColor = vec4(clamp(rgb, 0.0, 1.0), base.a);\n"
    "}\n";

static Color unpack_rgba(uint32_t rgba) {
    Color c;
    c.r = (unsigned char)((rgba >> 24) & 0xFF);
    c.g = (unsigned char)((rgba >> 16) & 0xFF);
    c.b = (unsigned char)((rgba >> 8) & 0xFF);
    c.a = (unsigned char)(rgba & 0xFF);
    return c;
}

static Sound make_tone(float freq0, float freq1, float duration, float vol, int wave_type) {
    int sample_rate = 22050;
    int frames = (int)(sample_rate * duration);
    if (frames < 64) frames = 64;
    short *samples = (short *)malloc((size_t)frames * sizeof(short));
    if (!samples) {
        Sound empty = {0};
        return empty;
    }
    double phase = 0.0;
    uint32_t rng = 0x12345678u;
    for (int i = 0; i < frames; i++) {
        float t = (float)i / (float)frames;
        float env = (1.0f - t) * (1.0f - t);
        if (i < 120) env *= (float)i / 120.0f;
        float freq = freq0 + (freq1 - freq0) * t;
        phase += 6.28318530718 * (double)freq / (double)sample_rate;
        float s = 0.0f;
        if (wave_type == 0) {
            s = (float)sin(phase);
        } else if (wave_type == 1) {
            s = sin(phase) >= 0.0 ? 0.8f : -0.8f;
        } else if (wave_type == 2) {
            rng = rng * 1664525u + 1013904223u;
            float noise = ((float)(rng & 0xFFFF) / 32768.0f) - 1.0f;
            s = noise * 0.7f + (float)sin(phase) * 0.3f;
        } else {
            double p2 = phase * 1.5;
            s = (float)(sin(phase) * 0.6 + sin(p2) * 0.4);
        }
        float val = s * env * vol * 28000.0f;
        if (val > 32767.0f) val = 32767.0f;
        if (val < -32767.0f) val = -32767.0f;
        samples[i] = (short)val;
    }
    Wave w = {0};
    w.frameCount = (unsigned int)frames;
    w.sampleRate = (unsigned int)sample_rate;
    w.sampleSize = 16;
    w.channels = 1;
    w.data = samples;
    Sound snd = LoadSoundFromWave(w);
    free(samples);
    return snd;
}

static void load_sfx_slot(int id, const char *path, float f0, float f1, float dur, float vol, int wave) {
    if (id < 0 || id >= MAX_SFX) return;
    if (FileExists(path)) {
        g_sfx[id] = LoadSound(path);
        g_sfx_ready[id] = 1;
    } else {
        g_sfx[id] = make_tone(f0, f1, dur, vol, wave);
        g_sfx_ready[id] = 1;
    }
    SetSoundVolume(g_sfx[id], g_sfx_vol * g_master_vol);
}

static void load_music_slot(int id, const char *path) {
    if (id < 0 || id >= MAX_MUSIC) return;
    if (FileExists(path)) {
        g_music[id] = LoadMusicStream(path);
        g_music[id].looping = true;
        SetMusicVolume(g_music[id], g_ost_vol * g_master_vol);
        g_music_ready[id] = 1;
    }
}

void rlb_init(int32_t width, int32_t height, const char *title, int32_t target_fps) {
    SetTraceLogLevel(LOG_WARNING);
    SetConfigFlags(FLAG_WINDOW_RESIZABLE | FLAG_VSYNC_HINT);
    InitWindow(width, height, title);
    SetTargetFPS(target_fps);
    SetExitKey(KEY_NULL);
    g_canvas = LoadRenderTexture(VIRTUAL_W, VIRTUAL_H);
    SetTextureFilter(g_canvas.texture, TEXTURE_FILTER_POINT);
    g_canvas_ready = 1;

    // Load crisp gothic serif TTF font (bundled or Windows fallback)
    const char *font_paths[] = {
        "assets/ui/gothic_font.ttf",
        "C:/Windows/Fonts/palab.ttf",
        "C:/Windows/Fonts/constanb.ttf",
        "C:/Windows/Fonts/georgia.ttf"
    };
    for (int i = 0; i < 4; i++) {
        if (FileExists(font_paths[i])) {
            g_font = LoadFontEx(font_paths[i], 36, NULL, 0);
            if (g_font.texture.id > 0) {
                SetTextureFilter(g_font.texture, TEXTURE_FILTER_BILINEAR);
                g_font_ready = 1;
                break;
            }
        }
    }

    // Compile 2D Normal-Map Lighting + Emissive Glow shader
    g_lit_shader = LoadShaderFromMemory(NULL, LIT_SPRITE_FRAG);
    if (g_lit_shader.id > 0) {
        g_loc_normal_map = GetShaderLocation(g_lit_shader, "normalMap");
        g_loc_emissive_map = GetShaderLocation(g_lit_shader, "emissiveMap");
        g_loc_has_normal = GetShaderLocation(g_lit_shader, "hasNormal");
        g_loc_has_emissive = GetShaderLocation(g_lit_shader, "hasEmissive");
        g_loc_flip_x = GetShaderLocation(g_lit_shader, "flipX");
        g_loc_canvas_size = GetShaderLocation(g_lit_shader, "canvasSize");
        g_loc_ambient = GetShaderLocation(g_lit_shader, "ambientColor");
        g_loc_dir_light_dir = GetShaderLocation(g_lit_shader, "dirLightDir");
        g_loc_dir_light_col = GetShaderLocation(g_lit_shader, "dirLightCol");
        g_loc_light_count = GetShaderLocation(g_lit_shader, "lightCount");
        g_loc_lights_pos = GetShaderLocation(g_lit_shader, "lightsPosRad");
        g_loc_lights_col = GetShaderLocation(g_lit_shader, "lightsCol");
        float csz[2] = { (float)VIRTUAL_W, (float)VIRTUAL_H };
        SetShaderValue(g_lit_shader, g_loc_canvas_size, csz, SHADER_UNIFORM_VEC2);
        SetShaderValue(g_lit_shader, g_loc_ambient, g_ambient, SHADER_UNIFORM_VEC3);
        SetShaderValue(g_lit_shader, g_loc_dir_light_dir, g_dir_light_dir, SHADER_UNIFORM_VEC3);
        SetShaderValue(g_lit_shader, g_loc_dir_light_col, g_dir_light_col, SHADER_UNIFORM_VEC3);
        g_lit_shader_ready = 1;
    }
}

void rlb_toggle_fullscreen(void) {
    ToggleBorderlessWindowed();
}

void rlb_set_target_fps(int32_t fps) {
    SetTargetFPS(fps);
}

void rlb_init_audio(void) {
    if (g_audio_ready) return;
    InitAudioDevice();
    if (!IsAudioDeviceReady()) return;
    g_audio_ready = 1;

    load_sfx_slot(0,  "assets/audio/sfx/slash.wav",     520.0f, 140.0f, 0.11f, 0.45f, 2);
    load_sfx_slot(1,  "assets/audio/sfx/hit.wav",       180.0f, 55.0f,  0.14f, 0.65f, 2);
    load_sfx_slot(2,  "assets/audio/sfx/dodge.wav",     240.0f, 420.0f, 0.12f, 0.35f, 2);
    load_sfx_slot(3,  "assets/audio/sfx/spell.wav",     320.0f, 780.0f, 0.24f, 0.45f, 3);
    load_sfx_slot(4,  "assets/audio/sfx/hurt.wav",      150.0f, 70.0f,  0.20f, 0.60f, 1);
    load_sfx_slot(5,  "assets/audio/sfx/levelup.wav",   440.0f, 880.0f, 0.42f, 0.50f, 3);
    load_sfx_slot(6,  "assets/audio/sfx/pickup.wav",    660.0f, 990.0f, 0.12f, 0.40f, 0);
    load_sfx_slot(7,  "assets/audio/sfx/boss_roar.wav", 110.0f, 42.0f,  0.55f, 0.75f, 2);
    load_sfx_slot(8,  "assets/audio/sfx/ui_click.wav",  520.0f, 680.0f, 0.07f, 0.35f, 0);
    load_sfx_slot(9,  "assets/audio/sfx/summon.wav",    260.0f, 620.0f, 0.32f, 0.48f, 3);
    load_sfx_slot(10, "assets/audio/sfx/parry.wav",     880.0f, 1320.0f,0.18f, 0.70f, 3);
    load_sfx_slot(11, "assets/audio/sfx/ceramic.wav",   420.0f, 180.0f, 0.16f, 0.55f, 2);
    load_sfx_slot(12, "assets/audio/sfx/chain.wav",     600.0f, 380.0f, 0.20f, 0.50f, 2);
    load_sfx_slot(13, "assets/audio/sfx/fire.wav",      300.0f, 120.0f, 0.22f, 0.50f, 2);
    load_sfx_slot(14, "assets/audio/sfx/ice.wav",       900.0f, 450.0f, 0.20f, 0.48f, 3);
    load_sfx_slot(15, "assets/audio/sfx/door.wav",      140.0f, 90.0f,  0.30f, 0.50f, 2);

    char mpath[64];
    for (int i = 0; i < 20; i++) {
        snprintf(mpath, sizeof(mpath), "assets/audio/ost/realm_%02d.mp3", i);
        load_music_slot(i, mpath);
    }
    load_music_slot(20, "assets/audio/ost/boss.mp3");
    load_music_slot(21, "assets/audio/ost/crypt.mp3");
    load_music_slot(22, "assets/audio/ost/hub.mp3");
    load_music_slot(23, "assets/audio/ost/cloister.mp3");
    load_music_slot(24, "assets/audio/ost/marsh.mp3");
}

void rlb_set_volumes(float master, float ost, float sfx) {
    g_master_vol = master;
    g_ost_vol = ost;
    g_sfx_vol = sfx;
    if (!g_audio_ready) return;
    for (int i = 0; i < MAX_SFX; i++) {
        if (g_sfx_ready[i]) SetSoundVolume(g_sfx[i], g_sfx_vol * g_master_vol);
    }
    for (int i = 0; i < MAX_MUSIC; i++) {
        if (g_music_ready[i]) SetMusicVolume(g_music[i], g_ost_vol * g_master_vol);
    }
}

void rlb_play_music(int32_t track_id) {
    if (!g_audio_ready) return;
    if (track_id == g_current_music) return;
    if (g_current_music >= 0 && g_current_music < MAX_MUSIC && g_music_ready[g_current_music]) {
        StopMusicStream(g_music[g_current_music]);
    }
    g_current_music = track_id;
    if (track_id >= 0 && track_id < MAX_MUSIC && g_music_ready[track_id]) {
        SetMusicVolume(g_music[track_id], g_ost_vol * g_master_vol);
        PlayMusicStream(g_music[track_id]);
    }
}

void rlb_update_music(void) {
    if (!g_audio_ready) return;
    if (g_current_music >= 0 && g_current_music < MAX_MUSIC && g_music_ready[g_current_music]) {
        UpdateMusicStream(g_music[g_current_music]);
    }
}

void rlb_play_sfx(int32_t id) {
    if (!g_audio_ready) return;
    if (id >= 0 && id < MAX_SFX && g_sfx_ready[id]) {
        PlaySound(g_sfx[id]);
    }
}

void rlb_close(void) {
    if (g_lit_shader_ready) {
        UnloadShader(g_lit_shader);
        g_lit_shader_ready = 0;
    }
    if (g_font_ready) {
        UnloadFont(g_font);
        g_font_ready = 0;
    }
    if (g_canvas_ready) {
        UnloadRenderTexture(g_canvas);
        g_canvas_ready = 0;
    }
    for (int i = 0; i < MAX_TEXTURES; i++) {
        if (g_tex_used[i]) {
            UnloadTexture(g_textures[i]);
            g_tex_used[i] = 0;
        }
        if (g_tex_has_normal[i]) {
            UnloadTexture(g_tex_normal[i]);
            g_tex_has_normal[i] = 0;
        }
        if (g_tex_has_emissive[i]) {
            UnloadTexture(g_tex_emissive[i]);
            g_tex_has_emissive[i] = 0;
        }
    }
    g_tex_count = 0;
    if (g_audio_ready) {
        for (int i = 0; i < MAX_SFX; i++) {
            if (g_sfx_ready[i]) {
                UnloadSound(g_sfx[i]);
                g_sfx_ready[i] = 0;
            }
        }
        for (int i = 0; i < MAX_MUSIC; i++) {
            if (g_music_ready[i]) {
                StopMusicStream(g_music[i]);
                UnloadMusicStream(g_music[i]);
                g_music_ready[i] = 0;
            }
        }
        CloseAudioDevice();
        g_audio_ready = 0;
    }
    CloseWindow();
}

int32_t rlb_should_close(void) {
    return WindowShouldClose() ? 1 : 0;
}

float rlb_get_frame_time(void) {
    float dt = GetFrameTime();
    if (dt > 0.05f) dt = 0.05f;
    // Update last-input device tracker and capture single-frame key press for rebinding
    g_last_key_pressed = GetKeyPressed();
    if (g_last_key_pressed != 0 || IsMouseButtonPressed(0) || IsMouseButtonPressed(1)) {
        g_using_gamepad = 0;
    }
    g_stick_pulse[0] = 0;
    g_stick_pulse[1] = 0;
    g_stick_pulse[2] = 0;
    g_stick_pulse[3] = 0;
    if (IsGamepadAvailable(0)) {
        if (GetGamepadButtonPressed() != GAMEPAD_BUTTON_UNKNOWN) {
            g_using_gamepad = 1;
        }
        float ax = GetGamepadAxisMovement(0, GAMEPAD_AXIS_LEFT_X);
        float ay = GetGamepadAxisMovement(0, GAMEPAD_AXIS_LEFT_Y);
        if (fabsf(ax) > 0.35f || fabsf(ay) > 0.35f) {
            g_using_gamepad = 1;
        }
        // Left-stick directional menu pulses (initial trigger at 0.55, repeat every 0.18s)
        int dx = (ax > 0.55f) ? 1 : ((ax < -0.55f) ? -1 : 0);
        int dy = (ay > 0.55f) ? 1 : ((ay < -0.55f) ? -1 : 0);
        if (dx == 0 && fabsf(ax) < 0.30f) { g_stick_nav_x = 0; g_stick_rep_x = 0.0f; }
        else if (dx != 0) {
            if (dx != g_stick_nav_x) {
                g_stick_nav_x = dx;
                g_stick_rep_x = 0.34f;
                g_stick_pulse[dx < 0 ? 2 : 3] = 1;
            } else {
                g_stick_rep_x -= dt;
                if (g_stick_rep_x <= 0.0f) {
                    g_stick_rep_x = 0.18f;
                    g_stick_pulse[dx < 0 ? 2 : 3] = 1;
                }
            }
        }
        if (dy == 0 && fabsf(ay) < 0.30f) { g_stick_nav_y = 0; g_stick_rep_y = 0.0f; }
        else if (dy != 0) {
            if (dy != g_stick_nav_y) {
                g_stick_nav_y = dy;
                g_stick_rep_y = 0.34f;
                g_stick_pulse[dy < 0 ? 0 : 1] = 1;
            } else {
                g_stick_rep_y -= dt;
                if (g_stick_rep_y <= 0.0f) {
                    g_stick_rep_y = 0.18f;
                    g_stick_pulse[dy < 0 ? 0 : 1] = 1;
                }
            }
        }
    } else {
        g_stick_nav_x = 0;
        g_stick_nav_y = 0;
    }
    return dt;
}

int32_t rlb_screen_width(void) {
    return VIRTUAL_W;
}

int32_t rlb_screen_height(void) {
    return VIRTUAL_H;
}

void rlb_begin_drawing(void) {
    if (g_canvas_ready) {
        BeginTextureMode(g_canvas);
    } else {
        BeginDrawing();
    }
}

void rlb_end_drawing(void) {
    if (g_canvas_ready) {
        EndTextureMode();
        BeginDrawing();
        ClearBackground(BLACK);
        int sw = GetScreenWidth();
        int sh = GetScreenHeight();
        float sx = (float)sw / (float)VIRTUAL_W;
        float sy = (float)sh / (float)VIRTUAL_H;
        float scale = sx < sy ? sx : sy;
        float dw = (float)VIRTUAL_W * scale;
        float dh = (float)VIRTUAL_H * scale;
        float dx = ((float)sw - dw) * 0.5f;
        float dy = ((float)sh - dh) * 0.5f;
        g_view_x = dx;
        g_view_y = dy;
        g_view_scale = scale > 0.001f ? scale : 1.0f;
        Rectangle src = { 0.0f, 0.0f, (float)VIRTUAL_W, -(float)VIRTUAL_H };
        Rectangle dst = { dx, dy, dw, dh };
        Vector2 origin = { 0.0f, 0.0f };
        DrawTexturePro(g_canvas.texture, src, dst, origin, 0.0f, WHITE);
        EndDrawing();
    } else {
        EndDrawing();
    }
}

void rlb_clear(uint32_t rgba) {
    ClearBackground(unpack_rgba(rgba));
}

int32_t rlb_load_texture(const char *path) {
    if (g_tex_count >= MAX_TEXTURES) return -1;
    if (!FileExists(path)) return -1;
    Texture2D tex = LoadTexture(path);
    if (tex.id == 0) return -1;
    SetTextureFilter(tex, TEXTURE_FILTER_POINT);
    int idx = g_tex_count++;
    g_textures[idx] = tex;
    g_tex_used[idx] = 1;
    g_tex_has_normal[idx] = 0;
    g_tex_has_emissive[idx] = 0;

    // Auto-discover companion SpriteKiln *_normal.png and *_emissive.png maps!
    size_t plen = strlen(path);
    if (plen > 4 && strcmp(path + plen - 4, ".png") == 0 && plen < 230) {
        char side[256];
        memcpy(side, path, plen - 4);
        strcpy(side + plen - 4, "_normal.png");
        if (FileExists(side)) {
            Texture2D nt = LoadTexture(side);
            if (nt.id != 0) {
                SetTextureFilter(nt, TEXTURE_FILTER_POINT);
                g_tex_normal[idx] = nt;
                g_tex_has_normal[idx] = 1;
            }
        }
        memcpy(side, path, plen - 4);
        strcpy(side + plen - 4, "_emissive.png");
        if (FileExists(side)) {
            Texture2D et = LoadTexture(side);
            if (et.id != 0) {
                SetTextureFilter(et, TEXTURE_FILTER_POINT);
                g_tex_emissive[idx] = et;
                g_tex_has_emissive[idx] = 1;
            }
        }
    }
    return idx;
}

void rlb_clear_lights(void) {
    g_light_count = 0;
    g_lights_dirty = 1;
}

void rlb_set_ambient(float r, float g, float b) {
    g_ambient[0] = r;
    g_ambient[1] = g;
    g_ambient[2] = b;
    if (g_lit_shader_ready) {
        SetShaderValue(g_lit_shader, g_loc_ambient, g_ambient, SHADER_UNIFORM_VEC3);
    }
}

void rlb_set_dir_light(float dx, float dy, float dz, float r, float g, float b) {
    g_dir_light_dir[0] = dx;
    g_dir_light_dir[1] = dy;
    g_dir_light_dir[2] = dz;
    g_dir_light_col[0] = r;
    g_dir_light_col[1] = g;
    g_dir_light_col[2] = b;
    if (g_lit_shader_ready) {
        SetShaderValue(g_lit_shader, g_loc_dir_light_dir, g_dir_light_dir, SHADER_UNIFORM_VEC3);
        SetShaderValue(g_lit_shader, g_loc_dir_light_col, g_dir_light_col, SHADER_UNIFORM_VEC3);
    }
}

void rlb_add_light(float sx, float sy, float radius, float r, float g, float b, float intensity) {
    if (g_light_count >= MAX_LIGHTS) return;
    int base = g_light_count * 4;
    g_lights_pos[base + 0] = sx;
    g_lights_pos[base + 1] = sy;
    g_lights_pos[base + 2] = radius;
    g_lights_pos[base + 3] = intensity;
    g_lights_col[base + 0] = r;
    g_lights_col[base + 1] = g;
    g_lights_col[base + 2] = b;
    g_lights_col[base + 3] = 1.0f;
    g_light_count++;
    g_lights_dirty = 1;
}

static void rlb_upload_lights_if_dirty(void) {
    if (!g_lights_dirty || !g_lit_shader_ready) return;
    SetShaderValue(g_lit_shader, g_loc_light_count, &g_light_count, SHADER_UNIFORM_INT);
    if (g_light_count > 0) {
        SetShaderValueV(g_lit_shader, g_loc_lights_pos, g_lights_pos, SHADER_UNIFORM_VEC4, g_light_count);
        SetShaderValueV(g_lit_shader, g_loc_lights_col, g_lights_col, SHADER_UNIFORM_VEC4, g_light_count);
    }
    g_lights_dirty = 0;
}

void rlb_draw_lit_world_rect(
    int32_t id,
    float sx, float sy, float sw, float sh,
    float dx, float dy, float dw, float dh,
    int32_t flip_x,
    uint32_t tint_rgba
) {
    if (id < 0 || id >= MAX_TEXTURES || !g_tex_used[id]) return;
    Rectangle src = { sx, sy, flip_x ? -sw : sw, sh };
    Rectangle dst = { dx, dy, dw, dh };
    Vector2 origin = { 0.0f, 0.0f };
    if (g_lit_shader_ready) {
        int hn = 0;
        int he = 0;
        float fx = flip_x ? -1.0f : 1.0f;
        BeginShaderMode(g_lit_shader);
        SetShaderValue(g_lit_shader, g_loc_has_normal, &hn, SHADER_UNIFORM_INT);
        SetShaderValue(g_lit_shader, g_loc_has_emissive, &he, SHADER_UNIFORM_INT);
        SetShaderValue(g_lit_shader, g_loc_flip_x, &fx, SHADER_UNIFORM_FLOAT);
        rlb_upload_lights_if_dirty();
        DrawTexturePro(g_textures[id], src, dst, origin, 0.0f, unpack_rgba(tint_rgba));
        EndShaderMode();
    } else {
        DrawTexturePro(g_textures[id], src, dst, origin, 0.0f, unpack_rgba(tint_rgba));
    }
}

void rlb_draw_lit_tex_rect(
    int32_t id,
    float sx, float sy, float sw, float sh,
    float dx, float dy, float dw, float dh,
    int32_t flip_x,
    uint32_t tint_rgba
) {
    if (id < 0 || id >= MAX_TEXTURES || !g_tex_used[id]) return;
    Rectangle src = { sx, sy, flip_x ? -sw : sw, sh };
    Rectangle dst = { dx, dy, dw, dh };
    Vector2 origin = { 0.0f, 0.0f };
    if (g_lit_shader_ready && (g_tex_has_normal[id] || g_tex_has_emissive[id])) {
        int hn = g_tex_has_normal[id];
        int he = g_tex_has_emissive[id];
        float fx = flip_x ? -1.0f : 1.0f;
        BeginShaderMode(g_lit_shader);
        SetShaderValue(g_lit_shader, g_loc_has_normal, &hn, SHADER_UNIFORM_INT);
        SetShaderValue(g_lit_shader, g_loc_has_emissive, &he, SHADER_UNIFORM_INT);
        SetShaderValue(g_lit_shader, g_loc_flip_x, &fx, SHADER_UNIFORM_FLOAT);
        rlb_upload_lights_if_dirty();
        if (hn) SetShaderValueTexture(g_lit_shader, g_loc_normal_map, g_tex_normal[id]);
        if (he) SetShaderValueTexture(g_lit_shader, g_loc_emissive_map, g_tex_emissive[id]);
        DrawTexturePro(g_textures[id], src, dst, origin, 0.0f, unpack_rgba(tint_rgba));
        EndShaderMode();
    } else {
        DrawTexturePro(g_textures[id], src, dst, origin, 0.0f, unpack_rgba(tint_rgba));
    }
}

int32_t rlb_tex_width(int32_t id) {
    if (id < 0 || id >= MAX_TEXTURES || !g_tex_used[id]) return 0;
    return g_textures[id].width;
}

int32_t rlb_tex_height(int32_t id) {
    if (id < 0 || id >= MAX_TEXTURES || !g_tex_used[id]) return 0;
    return g_textures[id].height;
}

void rlb_draw_tex_rect(
    int32_t id,
    float sx, float sy, float sw, float sh,
    float dx, float dy, float dw, float dh,
    int32_t flip_x,
    uint32_t tint_rgba
) {
    if (id < 0 || id >= MAX_TEXTURES || !g_tex_used[id]) return;
    Rectangle src = { sx, sy, flip_x ? -sw : sw, sh };
    Rectangle dst = { dx, dy, dw, dh };
    Vector2 origin = { 0.0f, 0.0f };
    DrawTexturePro(g_textures[id], src, dst, origin, 0.0f, unpack_rgba(tint_rgba));
}

void rlb_draw_rect(float x, float y, float w, float h, uint32_t rgba) {
    DrawRectangle((int)x, (int)y, (int)w, (int)h, unpack_rgba(rgba));
}

void rlb_draw_rect_lines(float x, float y, float w, float h, float thick, uint32_t rgba) {
    Rectangle r = { x, y, w, h };
    DrawRectangleLinesEx(r, thick, unpack_rgba(rgba));
}

void rlb_draw_circle(float cx, float cy, float radius, uint32_t rgba) {
    DrawCircle((int)cx, (int)cy, radius, unpack_rgba(rgba));
}

void rlb_draw_circle_lines(float cx, float cy, float radius, uint32_t rgba) {
    DrawCircleLines((int)cx, (int)cy, radius, unpack_rgba(rgba));
}

void rlb_draw_ellipse(float cx, float cy, float rx, float ry, uint32_t rgba) {
    DrawEllipse((int)cx, (int)cy, rx, ry, unpack_rgba(rgba));
}

void rlb_draw_line(float x1, float y1, float x2, float y2, float thick, uint32_t rgba) {
    Vector2 a = { x1, y1 };
    Vector2 b = { x2, y2 };
    DrawLineEx(a, b, thick, unpack_rgba(rgba));
}

void rlb_draw_quad(float x1, float y1, float x2, float y2, float x3, float y3, float x4, float y4, uint32_t rgba) {
    Color c = unpack_rgba(rgba);
    Vector2 p1 = { x1, y1 };
    Vector2 p2 = { x2, y2 };
    Vector2 p3 = { x3, y3 };
    Vector2 p4 = { x4, y4 };
    // Ensure counter-clockwise winding so raylib backface culling never hides ribbon segments
    float cross1 = (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1);
    if (cross1 > 0.0f) {
        DrawTriangle(p1, p3, p2, c);
    } else {
        DrawTriangle(p1, p2, p3, c);
    }
    float cross2 = (x3 - x2) * (y4 - y2) - (y3 - y2) * (x4 - x2);
    if (cross2 > 0.0f) {
        DrawTriangle(p2, p4, p3, c);
    } else {
        DrawTriangle(p2, p3, p4, c);
    }
}

void rlb_set_rumble(float left_motor, float right_motor, float duration) {
    if (IsGamepadAvailable(0)) {
        SetGamepadVibration(0, left_motor, right_motor, duration);
    }
}

void rlb_draw_text(const char *text, int32_t x, int32_t y, int32_t size, uint32_t rgba) {
    if (g_font_ready) {
        Vector2 pos = { (float)x, (float)y };
        DrawTextEx(g_font, text, pos, (float)size + 1.0f, 0.75f, unpack_rgba(rgba));
    } else {
        DrawText(text, x, y, size, unpack_rgba(rgba));
    }
}

int32_t rlb_measure_text(const char *text, int32_t size) {
    if (g_font_ready) {
        Vector2 sz = MeasureTextEx(g_font, text, (float)size + 1.0f, 0.75f);
        return (int32_t)sz.x;
    }
    return MeasureText(text, size);
}

int32_t rlb_is_key_down(int32_t key) {
    return IsKeyDown(key) ? 1 : 0;
}

int32_t rlb_is_key_pressed(int32_t key) {
    return IsKeyPressed(key) ? 1 : 0;
}

int32_t rlb_last_key_pressed(void) {
    return g_last_key_pressed;
}

int32_t rlb_mouse_x(void) {
    float mx = ((float)GetMouseX() - g_view_x) / g_view_scale;
    if (mx < 0.0f) mx = 0.0f;
    if (mx > (float)(VIRTUAL_W - 1)) mx = (float)(VIRTUAL_W - 1);
    return (int32_t)mx;
}

int32_t rlb_mouse_y(void) {
    float my = ((float)GetMouseY() - g_view_y) / g_view_scale;
    if (my < 0.0f) my = 0.0f;
    if (my > (float)(VIRTUAL_H - 1)) my = (float)(VIRTUAL_H - 1);
    return (int32_t)my;
}

int32_t rlb_is_mouse_pressed(int32_t btn) {
    return IsMouseButtonPressed(btn) ? 1 : 0;
}

int32_t rlb_is_mouse_down(int32_t btn) {
    return IsMouseButtonDown(btn) ? 1 : 0;
}

// Gamepad API (Controller 0)
int32_t rlb_gp_available(void) {
    return IsGamepadAvailable(0) ? 1 : 0;
}

int32_t rlb_gp_down(int32_t btn) {
    if (!IsGamepadAvailable(0)) return 0;
    return IsGamepadButtonDown(0, btn) ? 1 : 0;
}

int32_t rlb_gp_pressed(int32_t btn) {
    if (!IsGamepadAvailable(0)) return 0;
    return IsGamepadButtonPressed(0, btn) ? 1 : 0;
}

float rlb_gp_axis(int32_t axis) {
    if (!IsGamepadAvailable(0)) return 0.0f;
    return GetGamepadAxisMovement(0, axis);
}

int32_t rlb_using_gamepad(void) {
    return g_using_gamepad;
}

int32_t rlb_gp_stick_pulse(int32_t dir) {
    if (dir < 0 || dir > 3) return 0;
    return g_stick_pulse[dir];
}

void rlb_take_screenshot(const char *path) {
    TakeScreenshot(path);
}
