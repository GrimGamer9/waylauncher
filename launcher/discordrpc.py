from pypresence import Presence

from .globals import Global

APP_ID = "1587741599381852252"

rpc = None


def set_status(details=None, loader="vanilla"):
    global rpc
    try:
        if not Global.load().discord_rpc:
            if rpc:
                rpc.clear()
            return
        if rpc is None:
            rpc = Presence(APP_ID)
            rpc.connect()
        if details:
            small = None
            if loader != "vanilla":
                small = loader
            rpc.update(details=details, large_image="minecraft", small_image=small, small_text=small)
        else:
            rpc.update(details="Idling on WayLauncher", large_image="waylauncher")
    except Exception as error:
        print("Discord:", error)
        rpc = None  # discords dead, try again later i GUESS