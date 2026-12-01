"""اجزای رابط کاربری."""
import pygame

class Button:
    def __init__(self, rect, label, fn, primary=False, pressed=None, enabled=True, card=None):
        self.rect = pygame.Rect(rect)
        self.label, self.fn = label, fn
        self.primary, self.pressed, self.enabled, self.card = primary, pressed, enabled, card
