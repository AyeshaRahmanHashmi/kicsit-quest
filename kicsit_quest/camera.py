"""camera.py - a smooth follow camera that never shows outside the scene."""
from settings import *


class Camera:
    def __init__(self):
        self.x = self.y = 0.0

    @staticmethod
    def _axis(pos, view, size):
        if size <= view:                       # small room: keep it centred
            return (size - view) / 2
        return max(0, min(pos - view / 2, size - view))

    def target(self, pos, size):
        return self._axis(pos[0], VIEW_W, size[0]), self._axis(pos[1], VIEW_H, size[1])

    def snap(self, pos, size):
        self.x, self.y = self.target(pos, size)

    def follow(self, pos, size, dt):
        tx, ty = self.target(pos, size)
        k = min(1.0, dt * 9)
        self.x += (tx - self.x) * k
        self.y += (ty - self.y) * k

    @property
    def offset(self):
        return int(round(self.x)), int(round(self.y))