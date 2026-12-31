# stub: the Tiny Tapeout board object lives in the simulator process
from wire import call


class DemoBoard:
    @staticmethod
    def get():
        return call("board", "demoboard")
