import sys

# i think this files like totally unneeded lmfao
# gonna keep it incase

def wait_for_space():
    if sys.platform == "win32":
        import msvcrt

        while msvcrt.kbhit():  # ignore anything typed during the downloads
            msvcrt.getwch()
        while (key := msvcrt.getwch()) != " ":
            if key == "\x03":  # Ctrl+C
                raise KeyboardInterrupt
    else:
        import termios
        import tty

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)  # also throws away earlier key presses
            while sys.stdin.read(1) != " ":
                pass
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
