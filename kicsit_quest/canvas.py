"""canvas.py - tiny helper that draws smooth-edged shapes.

Everything is drawn K times bigger and then shrunk with smoothscale, which
removes the jagged edges of pygame.draw.  Use normal pixel coordinates.
"""
import pygame


class Canvas:
    def __init__(self, w, h, k=3):
        self.k, self.w, self.h = k, w, h
        self.s = pygame.Surface((max(1, round(w * k)), max(1, round(h * k))), pygame.SRCALPHA)

    def _rect(self, r):
        k = self.k
        return pygame.Rect(round(r[0] * k), round(r[1] * k), max(1, round(r[2] * k)), max(1, round(r[3] * k)))

    def _w(self, width):
        return 0 if not width else max(1, round(width * self.k))

    def rect(self, r, col, radius=0, width=0):
        pygame.draw.rect(self.s, col, self._rect(r), self._w(width), border_radius=round(radius * self.k))

    def ellipse(self, r, col, width=0):
        pygame.draw.ellipse(self.s, col, self._rect(r), self._w(width))

    def circle(self, c, radius, col, width=0):
        pygame.draw.circle(self.s, col, (round(c[0] * self.k), round(c[1] * self.k)),
                           max(1, round(radius * self.k)), self._w(width))

    def poly(self, pts, col, width=0):
        pygame.draw.polygon(self.s, col, [(x * self.k, y * self.k) for x, y in pts], self._w(width))

    def line(self, a, b, col, width=1):
        pygame.draw.line(self.s, col, (a[0] * self.k, a[1] * self.k), (b[0] * self.k, b[1] * self.k), self._w(width) or 1)

    def arc(self, r, a0, a1, col, width=1):
        pygame.draw.arc(self.s, col, self._rect(r), a0, a1, self._w(width) or 1)

    def done(self, size=None):
        """Shrink to the final size (default = the w x h you asked for)."""
        return pygame.transform.smoothscale(self.s, size or (round(self.w), round(self.h)))