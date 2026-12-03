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

ENEMY_SPEED = 120
ENEMY_R = 18
BULLET_SPEED = 160
BULLET_R = 6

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
timer = {"enemy": 1}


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


def spawn(dt):
    timer["enemy"] -= dt
    if timer["enemy"] <= 0:
        timer["enemy"] = random.uniform(0.7, 1.4)
        enemies.append({"x": random.randint(30, WIDTH - 30), "y": -30, "vx": 0, "vy": ENEMY_SPEED,
                        "r": ENEMY_R, "cd": 0.5})


def enemy_fire(dt):
    for e in enemies:
        e["cd"] -= dt
        if e["cd"] <= 0:
            e["cd"] = 2
            # 朝玩家发射
            a = math.atan2(player["y"] - e["y"], player["x"] - e["x"])
            bullets.append({"x": e["x"], "y": e["y"], "vx": math.cos(a) * BULLET_SPEED,
                            "vy": math.sin(a) * BULLET_SPEED, "r": BULLET_R})


def collide():
    for s in shots[:]:
        for e in enemies[:]:
            if hit(s, e):
                shots.remove(s)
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
    enemy_fire(dt)
    collide()


def draw(screen):
    screen.fill(BLACK)
    for t in shots + enemies + bullets + [player]:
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
