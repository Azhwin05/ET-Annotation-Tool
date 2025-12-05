from abc import ABC, abstractmethod

class BaseTool(ABC):
    def __init__(self, scene, history_manager, class_manager):
        self.scene = scene
        self.history_manager = history_manager
        self.class_manager = class_manager

    @abstractmethod
    def on_mouse_press(self, event, pos):
        pass

    @abstractmethod
    def on_mouse_move(self, event, pos):
        pass

    @abstractmethod
    def on_mouse_release(self, event, pos):
        pass