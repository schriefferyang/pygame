# 无限雷霆
import math
import random

import pygame

WIDTH = 480
HEIGHT = 720
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

PLAYER_SPEED = 300
PLAYER_R = 24
SHOT_SPEED = 600
SHOT_R = 5
SHOT_TIME = 0.2         # 每隔多少秒发射一次

FIGHTER_SPEED = 200     # 小飞机
FIGHTER_R = 18
GUNSHIP_SPEED = 60      # 大飞机
GUNSHIP_R = 30
GUNSHIP_HP = 4
BULLET_SPEED = 160
BULLET_R = 6
METEOR_SPEED = 220      # 陨石

# 图形的顶点，相对于中心的坐标
PLAYER_SHAPE = [(0, -28), (7, -8), (25, 14), (25, 20), (7, 18), (0, 26), (-7, 18), (-25, 20), (-25, 14), (-7, -8)]
FIGHTER_SHAPE = [(0, 18), (-6, 6), (-18, -10), (-18, -16), (-4, -8), (-4, -18),
                 (4, -18), (4, -8), (18, -16), (18, -10), (6, 6)]
GUNSHIP_SHAPE = [(0, 26), (-34, 4), (-36, -16), (-12, -24), (12, -24), (36, -16), (34, 4)]

# (按下左键, 按下右键) -> 移动方向
DIRECTION = {
    (False, False): 0,
    (True, False): -1,
    (False, True): 1,
}

player = {"x": WIDTH / 2, "y": HEIGHT - 110, "r": PLAYER_R, "cd": 0}
shots = []          # 玩家子弹
enemies = []        # 敌机
bullets = []        # 敌机子弹
meteors = []        # 陨石
timers = [
    {"kind": "fighter", "time": 1},
    {"kind": "gunship", "time": 3},
    {"kind": "meteor", "time": 6},
]


def hit(a, b):
    """两个圆是否碰到"""
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"]) < a["r"] + b["r"]


def move(things, dt):
    """移动列表里的所有东西，飞出屏幕的删掉"""
    for t in things[:]:
        t["x"] += t["vx"] * dt
        t["y"] += t["vy"] * dt
        if t["x"] < -60 or t["x"] > WIDTH + 60 or t["y"] < -60 or t["y"] > HEIGHT + 60:
            things.remove(t)


def move_player(dt, keys):
    dx = DIRECTION[(keys[pygame.K_LEFT], keys[pygame.K_RIGHT])]
    player["x"] += dx * PLAYER_SPEED * dt
    player["x"] = max(PLAYER_R, min(WIDTH - PLAYER_R, player["x"]))


def player_fire(dt):
    player["cd"] -= dt
    if player["cd"] <= 0:
        player["cd"] = SHOT_TIME
        shots.append({"x": player["x"], "y": player["y"] - 28, "vx": 0, "vy": -SHOT_SPEED, "r": SHOT_R})


def spawn_fighter():
    enemies.append({"kind": "fighter", "x": random.randint(30, WIDTH - 30), "y": -30, "vx": 0, "vy": FIGHTER_SPEED,
                    "r": FIGHTER_R, "hp": 1, "cd": 0.5})


def spawn_gunship():
    enemies.append({"kind": "gunship", "x": random.randint(50, WIDTH - 50), "y": -40, "vx": 0, "vy": GUNSHIP_SPEED,
                    "r": GUNSHIP_R, "hp": GUNSHIP_HP, "cd": 1})


def spawn_meteor():
    r = random.randint(20, 34)
    # 随机的不规则形状
    shape = []
    for i in range(11):
        a = math.pi * 2 * i / 11
        k = r * random.uniform(0.8, 1)
        shape.append((math.cos(a) * k, math.sin(a) * k))
    meteors.append({"x": random.randint(r, WIDTH - r), "y": -50, "vx": 0, "vy": METEOR_SPEED, "r": r, "shape": shape})


def spawn(dt):
    for t in timers:
        t["time"] -= dt
        if t["time"] <= 0:
            if t["kind"] == "fighter":
                t["time"] = random.uniform(0.7, 1.4)
                spawn_fighter()
            elif t["kind"] == "gunship":
                t["time"] = random.uniform(4, 6)
                spawn_gunship()
            else:
                t["time"] = random.uniform(2, 3)
                spawn_meteor()


def enemy_fire(dt):
    for e in enemies:
        e["cd"] -= dt
        if e["cd"] <= 0:
            e["cd"] = 2
            # 朝玩家发射，大飞机一次三发
            a = math.atan2(player["y"] - e["y"], player["x"] - e["x"])
            if e["kind"] == "gunship":
                angles = [a - 0.3, a, a + 0.3]
            else:
                angles = [a]
            for a in angles:
                bullets.append({"x": e["x"], "y": e["y"], "vx": math.cos(a) * BULLET_SPEED,
                                "vy": math.sin(a) * BULLET_SPEED, "r": BULLET_R})


def collide():
    for s in shots[:]:
        # 陨石打不坏，会挡住子弹
        if any(hit(s, m) for m in meteors):
            shots.remove(s)
            continue
        for e in enemies[:]:
            if hit(s, e):
                shots.remove(s)
                e["hp"] -= 1
                if e["hp"] <= 0:
                    enemies.remove(e)
                break
    for b in bullets[:]:
        if hit(b, player):
            bullets.remove(b)


def update(dt, keys):
    move_player(dt, keys)
    player_fire(dt)
    spawn(dt)
    move(shots, dt)
    move(enemies, dt)
    move(bullets, dt)
    move(meteors, dt)
    enemy_fire(dt)
    collide()


def draw_shape(screen, shape, x, y):
    pygame.draw.polygon(screen, WHITE, [(x + px, y + py) for px, py in shape], 2)


def draw(screen):
    screen.fill(BLACK)
    for m in meteors:
        draw_shape(screen, m["shape"], m["x"], m["y"])
    for e in enemies:
        draw_shape(screen, GUNSHIP_SHAPE if e["kind"] == "gunship" else FIGHTER_SHAPE, e["x"], e["y"])
    draw_shape(screen, PLAYER_SHAPE, player["x"], player["y"])
    for t in shots + bullets:
        pygame.draw.circle(screen, WHITE, (t["x"], t["y"]), t["r"], 2)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("无限雷霆")
    clock = pygame.time.Clock()
    while True:
        dt = clock.tick(60) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return
        update(dt, pygame.key.get_pressed())
        draw(screen)
        pygame.display.flip()


if __name__ == "__main__":
    main()
