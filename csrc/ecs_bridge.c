#include "flecs.h"
#include <stdint.h>

typedef struct {
    float x;
    float y;
} CPosition;

typedef struct {
    float vx;
    float vy;
} CVelocity;

typedef struct {
    int32_t hp;
    int32_t max_hp;
    int32_t alive;
} CHealth;

typedef struct {
    int32_t kind;     // 0=hero, 1=enemy, 2=boss, 3=npc, 4=familiar
    int32_t faction;  // 0=ally, 1=hostile, 2=neutral
    int32_t atk;
    int32_t def;
} CCombat;

static ecs_world_t *g_world = NULL;
static ecs_query_t *g_health_query = NULL;
static ECS_COMPONENT_DECLARE(CPosition);
static ECS_COMPONENT_DECLARE(CVelocity);
static ECS_COMPONENT_DECLARE(CHealth);
static ECS_COMPONENT_DECLARE(CCombat);

static void MoveSystem(ecs_iter_t *it) {
    CPosition *p = ecs_field(it, CPosition, 0);
    const CVelocity *v = ecs_field(it, CVelocity, 1);
    for (int i = 0; i < it->count; i++) {
        p[i].x += v[i].vx * it->delta_time;
        p[i].y += v[i].vy * it->delta_time;
    }
}

void ecs_bridge_init(void) {
    if (g_world != NULL) {
        if (g_health_query != NULL) {
            ecs_query_fini(g_health_query);
            g_health_query = NULL;
        }
        ecs_fini(g_world);
        g_world = NULL;
    }
    g_world = ecs_init();
    ECS_COMPONENT_DEFINE(g_world, CPosition);
    ECS_COMPONENT_DEFINE(g_world, CVelocity);
    ECS_COMPONENT_DEFINE(g_world, CHealth);
    ECS_COMPONENT_DEFINE(g_world, CCombat);

    ecs_system(g_world, {
        .entity = ecs_entity(g_world, { .name = "MoveSystem", .add = ecs_ids(ecs_dependson(EcsOnUpdate)) }),
        .query.terms = {
            { .id = ecs_id(CPosition), .inout = EcsInOut },
            { .id = ecs_id(CVelocity), .inout = EcsIn }
        },
        .callback = MoveSystem
    });

    g_health_query = ecs_query(g_world, {
        .terms = {
            { .id = ecs_id(CHealth) }
        }
    });
}

void ecs_bridge_fini(void) {
    if (g_health_query != NULL) {
        ecs_query_fini(g_health_query);
        g_health_query = NULL;
    }
    if (g_world != NULL) {
        ecs_fini(g_world);
        g_world = NULL;
    }
}

uint64_t ecs_bridge_spawn(float x, float y, int32_t hp, int32_t max_hp, int32_t kind, int32_t faction, int32_t atk, int32_t def) {
    if (g_world == NULL) return 0;
    ecs_entity_t e = ecs_new(g_world);
    ecs_set(g_world, e, CPosition, { x, y });
    ecs_set(g_world, e, CVelocity, { 0.0f, 0.0f });
    ecs_set(g_world, e, CHealth, { hp, max_hp, hp > 0 ? 1 : 0 });
    ecs_set(g_world, e, CCombat, { kind, faction, atk, def });
    return (uint64_t)e;
}

void ecs_bridge_despawn(uint64_t id) {
    if (g_world == NULL || id == 0) return;
    if (ecs_is_alive(g_world, (ecs_entity_t)id)) {
        ecs_delete(g_world, (ecs_entity_t)id);
    }
}

void ecs_bridge_sync_pos(uint64_t id, float x, float y) {
    if (g_world == NULL || id == 0) return;
    if (!ecs_is_alive(g_world, (ecs_entity_t)id)) return;
    ecs_set(g_world, (ecs_entity_t)id, CPosition, { x, y });
}

void ecs_bridge_set_vel(uint64_t id, float vx, float vy) {
    if (g_world == NULL || id == 0) return;
    if (!ecs_is_alive(g_world, (ecs_entity_t)id)) return;
    ecs_set(g_world, (ecs_entity_t)id, CVelocity, { vx, vy });
}

float ecs_bridge_get_x(uint64_t id) {
    if (g_world == NULL || id == 0) return 0.0f;
    const CPosition *p = ecs_get(g_world, (ecs_entity_t)id, CPosition);
    return p ? p->x : 0.0f;
}

float ecs_bridge_get_y(uint64_t id) {
    if (g_world == NULL || id == 0) return 0.0f;
    const CPosition *p = ecs_get(g_world, (ecs_entity_t)id, CPosition);
    return p ? p->y : 0.0f;
}

void ecs_bridge_sync_health(uint64_t id, int32_t hp, int32_t max_hp, int32_t alive) {
    if (g_world == NULL || id == 0) return;
    if (!ecs_is_alive(g_world, (ecs_entity_t)id)) return;
    ecs_set(g_world, (ecs_entity_t)id, CHealth, { hp, max_hp, alive });
}

int32_t ecs_bridge_get_hp(uint64_t id) {
    if (g_world == NULL || id == 0) return 0;
    const CHealth *h = ecs_get(g_world, (ecs_entity_t)id, CHealth);
    return h ? h->hp : 0;
}

int32_t ecs_bridge_damage(uint64_t id, int32_t amount) {
    if (g_world == NULL || id == 0) return 0;
    CHealth *h = ecs_get_mut(g_world, (ecs_entity_t)id, CHealth);
    if (!h || !h->alive) return 0;
    h->hp -= amount;
    if (h->hp <= 0) {
        h->hp = 0;
        h->alive = 0;
    }
    ecs_modified(g_world, (ecs_entity_t)id, CHealth);
    return h->hp;
}

void ecs_bridge_progress(float dt) {
    if (g_world == NULL) return;
    ecs_progress(g_world, dt);
}

int32_t ecs_bridge_count_active(void) {
    if (g_world == NULL || g_health_query == NULL) return 0;
    int32_t count = 0;
    ecs_iter_t it = ecs_query_iter(g_world, g_health_query);
    while (ecs_query_next(&it)) {
        const CHealth *h = ecs_field(&it, CHealth, 0);
        for (int i = 0; i < it.count; i++) {
            if (h[i].alive) count++;
        }
    }
    return count;
}
