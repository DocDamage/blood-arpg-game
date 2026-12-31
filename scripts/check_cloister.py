"""Check progression on the shipped LDtk grid, including the two independent locks."""
import json
from pathlib import Path

level = json.loads((Path(__file__).resolve().parents[1] / "assets/levels/ashen_veil.ldtk").read_bytes())["levels"][1]
terrain, entities = level["layerInstances"]
w, h = terrain["__cWid"], terrain["__cHei"]
cells = terrain["intGridCsv"]
assert len(cells) == w*h
assert (level["pxWid"], level["pxHei"]) == (48*w, 48*h)
points = {}
for entity in entities["entityInstances"]:
    x, y = entity["__grid"]
    assert entity["px"] == [48*x+24, 48*y+24]
    assert (x,y) not in points
    points[x,y] = entity["__identifier"]

def locate(kind):
    pos, = [p for p,k in points.items() if k == kind]
    return pos

def tile(pos):
    x,y = pos
    return cells[y*w+x]

def explore(*opened):
    pending = [locate("HeroSpawn")]
    seen = set()
    while pending:
        x,y = p = pending.pop()
        if p in seen or not (0 <= x < w and 0 <= y < h):
            continue
        if tile(p) not in (3,4,10,11,12,13,24,25,29,31,32,34,37,38,*opened):
            continue
        seen.add(p)
        pending.extend([(x-1,y),(x+1,y),(x,y-1),(x,y+1)])
    return seen

start = explore()
assert {11,34,38} <= set(map(tile,start))
assert {10,37}.isdisjoint(map(tile,start))
assert locate("BossWarden") not in explore(35)
assert locate("BossWarden") in explore(33)
assert 37 in map(tile,explore(33))
assert 10 not in map(tile,explore(33))
assert 10 in map(tile,explore(35))
assert not points.keys()-explore(33,35), points.keys()-explore(33,35)
print(f"Verified {len(points)} placements and independent gate and vault routes without crossing hazards.")
