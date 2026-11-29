# sound.py : 배경음·효과음 재생만 맡는다.
import os
import pygame
import config


class SoundManager:
    """배경음(BGM)은 한 곡씩 이어서 틀고, 주사위 목소리는 조금 기다렸다가 한 번 튼다.
    소리 장치가 없거나 파일이 없어도 게임은 그대로 돌아가게 조용히 넘어간다."""

    def __init__(self):
        self.enabled = True
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error:
            self.enabled = False               # 소리 장치가 없는 컴퓨터
        self._current_bgm = None
        self._dice_voices = {}                 # 합(2~12) → Sound
        self._double_voice = None              # "더블!" (파일이 있을 때만)
        self._queue = []                       # [남은 시간(ms), Sound] : 차례로 틀 소리
        if self.enabled:
            pygame.mixer.music.set_volume(config.BGM_VOLUME)
            for total in range(2, 13):
                self._dice_voices[total] = self._load(f"dice_{total}.ogg")
            self._double_voice = self._load("dice_double.ogg")

    def _load(self, name):
        path = os.path.join(config.SOUND_DIR, name)
        if not os.path.exists(path):
            return None
        sound = pygame.mixer.Sound(path)
        sound.set_volume(config.SFX_VOLUME)
        return sound

    def play_bgm(self, path):
        """같은 곡이 이미 나오는 중이면 처음부터 다시 틀지 않는다."""
        if not self.enabled or path == self._current_bgm or not os.path.exists(path):
            return
        pygame.mixer.music.load(path)
        pygame.mixer.music.play(-1)            # -1 = 무한 반복
        self._current_bgm = path

    def play_dice(self, total, is_double=False):
        """주사위가 멈춘 뒤 DICE_VOICE_DELAY만큼 쉬고 숫자를, 더블이면 이어서 "더블!"을 말한다."""
        voice = self._dice_voices.get(total)
        if not voice:
            return
        self._queue.append([config.DICE_VOICE_DELAY, voice])
        if is_double and self._double_voice:
            # 숫자를 다 말한 뒤에 이어서
            wait = voice.get_length() * 1000 + config.DOUBLE_VOICE_GAP
            self._queue.append([wait, self._double_voice])

    def update(self, dt):
        """Game 루프가 매 프레임 부른다. 맨 앞 소리의 기다림이 끝나면 튼다."""
        if not self._queue:
            return
        self._queue[0][0] -= dt
        if self._queue[0][0] <= 0:
            self._queue.pop(0)[1].play()
