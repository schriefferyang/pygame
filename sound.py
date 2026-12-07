"""全部音效：用代码合成波形，不需要音频素材。"""
import math
import random
from array import array

import pygame

import settings as S

RATE = 22050        # 采样率


def wave(*parts):
    """合成一段声音，返回 16 位单声道波形。

    输入：
        parts: 依次播放的各段，每段为 (时长, 起始频率, 结束频率, 噪声比例)；
               噪声比例为 0 是纯音，为 1 是爆炸声
    输出：
        波形数据（array）
    """
    rnd = random.Random(0)      # 固定种子：每次启动声音相同，也不影响游戏的随机数
    out = array("h")
    for seconds, f0, f1, noise in parts:
        n = int(seconds * RATE)
        phase, step, value = 0, -1, 0
        for i in range(n):
            t = i / n
            phase += (f0 + (f1 - f0) * t) / RATE
            if int(phase * 2) != step:      # 频率越低，噪声变化越慢，听起来越沉
                step, value = int(phase * 2), rnd.uniform(-1, 1)
            tone = math.sin(math.tau * phase)
            # 开头 3 毫秒渐强，之后渐弱到 0，避免爆音
            volume = min(1, i / (RATE * 0.003)) * (1 - t) ** 2
            out.append(int(30000 * volume * (tone * (1 - noise) + value * noise)))
    return out


# 音效名称: 组成它的各段声音，含义见 wave
WAVES = {
    "shoot": [(0.07, 1100, 500, 0)],
    "hit": [(0.05, 1800, 900, 0.5)],
    "fighter": [(0.25, 1400, 200, 0.9)],
    "gunship": [(0.6, 800, 60, 0.85)],
    "hurt": [(0.35, 400, 90, 0.5)],
    "level_up": [(0.1, 523, 523, 0), (0.1, 659, 659, 0), (0.1, 784, 784, 0), (0.25, 1047, 1047, 0)],
    "pickup": [(0.08, 880, 880, 0), (0.15, 1320, 1320, 0)],
    "warning": [(0.12, 740, 740, 0), (0.12, 740, 740, 0)],
    "over": [(0.25, 440, 415, 0), (0.25, 349, 330, 0), (0.6, 262, 196, 0)],
}


class NoSound:
    """不发声；没有声卡或测试时使用。"""

    def __init__(self):
        """默认不静音。"""
        self.muted = False

    def play(self, name):
        """播放一个音效；这里什么也不做。"""

    def toggle(self):
        """切换静音。"""
        self.muted = not self.muted


class Sounds(NoSound):
    """合成并播放音效。"""

    def __init__(self):
        """打开声卡并合成全部音效；打不开时静默运行。"""
        super().__init__()
        self.sounds = {}
        self.last = {}      # 各音效上次播放的时间
        try:
            pygame.mixer.quit()
            pygame.mixer.init(RATE, -16, 1, 512, allowedchanges=0)
            pygame.mixer.set_num_channels(24)
        except (pygame.error, NotImplementedError):
            return
        for name, parts in WAVES.items():
            self.sounds[name] = pygame.mixer.Sound(buffer=wave(*parts))
            self.sounds[name].set_volume(S.Sound.VOLUME * S.Sound.LEVELS[name])

    def play(self, name):
        """播放一个音效；静音或同一音效播放过密时跳过。

        输入：
            name: 音效名称，见 WAVES
        输出：无
        """
        now = pygame.time.get_ticks() / 1000
        if self.muted or name not in self.sounds or now - self.last.get(name, -1) < S.Sound.MIN_INTERVAL:
            return
        self.last[name] = now
        self.sounds[name].play()

    def toggle(self):
        """切换静音，静音时立即停止正在播放的音效。"""
        super().toggle()
        if self.muted and self.sounds:
            pygame.mixer.stop()
