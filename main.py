from launcher import game, runner
from launcher.downloader import DownloadError
from launcher.java import UnsupportedPlatform
from launcher.keyboard import wait_for_space


def main():
    print("Welcome to WayLauncher Pre-Alpha")
    try:
        version, java_path, classpath = game.prepare()
        print(f"\nPress Space to boot Minecraft {version['id']}")
        wait_for_space()
        runner.launch(version, java_path, classpath)
    except (DownloadError, UnsupportedPlatform) as error:
        raise SystemExit(f"\nError: {error}")
    except KeyboardInterrupt:
        raise SystemExit("\nCancelled.")


if __name__ == "__main__":
    main()
