# sound.py : 배경음·효과음 재생만 맡는다.
import os
import pygame
import config


class SoundManager:
    """배경음(BGM)은 한 곡씩 이어서 틀고, 목소리·효과음은 순서대로 하나씩 튼다.
    앞 소리가 끝나기 전에 다음 소리를 부르면, 앞 소리가 끝난 뒤에 이어서 나온다 (겹치지 않음).
    소리 장치가 없거나 파일이 없어도 게임은 그대로 돌아가게 조용히 넘어간다."""

    def __init__(self):
        self.enabled = True
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error:
            self.enabled = False               # 소리 장치가 없는 컴퓨터
        self._current_bgm = None
        self._sounds = {}                      # 이름("dice_7", "card" …) → Sound
        self._queue = []                       # [틀 시각(ms), Sound] : 때가 되면 틀 소리
        self._now = 0                          # SoundManager가 세는 시각 (ms)
        self._free_at = 0                      # 마지막으로 예약한 소리가 끝나는 시각
        if self.enabled:
            pygame.mixer.music.set_volume(config.BGM_VOLUME)
            names = [f"dice_{n}" for n in range(2, 13)] + ["dice_double"] + config.SOUND_NAMES
            for name in names:                 # 이름 = 파일 이름에서 .ogg를 뺀 것
                sound = self._load(name)
                if sound:
                    self._sounds[name] = sound
                else:                          # 이름을 잘못 적었거나 파일을 안 넣었을 때 알려 줌
                    print(f"[소리] {config.SOUND_DIR}/{name}.ogg 파일이 없습니다")
        self._warned = set()                   # 같은 경고를 여러 번 띄우지 않으려고

    def _load(self, name):
        path = os.path.join(config.SOUND_DIR, f"{name}.ogg")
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

    def play_voice(self, name, delay=0, gap=0):
        """name 소리를 delay(ms) 뒤에 튼다. 앞 소리가 아직 남아 있으면 그게 끝나고 gap(ms) 뒤에."""
        sound = self._sounds.get(name)
        if not sound:
            if self.enabled and name not in self._warned:   # 게임은 멈추지 않고 경고만 한 번
                self._warned.add(name)
                print(f"[소리] '{name}' 소리가 없습니다 (config.SOUND_NAMES와 파일 이름을 확인하세요)")
            return
        at = max(self._now + delay, self._free_at + gap)
        self._free_at = at + sound.get_length() * 1000
        self._queue.append([at, sound])

    def stop_voices(self, fade=0):
        """아직 안 나온 소리는 버리고, 나오고 있는 소리는 fade(ms) 동안 줄이며 끈다. 배경음은 그대로."""
        self._queue.clear()
        self._free_at = self._now
        if not self.enabled:
            return
        if fade:
            pygame.mixer.fadeout(fade)         # 효과음 채널만 (배경음 music은 따로라 영향 없음)
        else:
            pygame.mixer.stop()

    def play_dice(self, total, is_double=False):
        """주사위가 멈춘 뒤 DICE_VOICE_DELAY만큼 쉬고 숫자를, 더블이면 이어서 "더블!"을 말한다.
        새 주사위 결과가 지난 카드 소리 뒤로 밀리지 않도록, 남아 있던 소리는 먼저 정리한다."""
        self.stop_voices(fade=config.VOICE_FADE)
        self.play_voice(f"dice_{total}", delay=config.DICE_VOICE_DELAY)
        if is_double:
            self.play_voice("dice_double", gap=config.DOUBLE_VOICE_GAP)

    def update(self, dt):
        """Game 루프가 매 프레임 부른다. 틀 시각이 된 소리를 튼다."""
        self._now += dt
        while self._queue and self._queue[0][0] <= self._now:
            self._queue.pop(0)[1].play()
