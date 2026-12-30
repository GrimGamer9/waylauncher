import hashlib
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse

from . import config

TIMEOUT = 30
ATTEMPTS = 3


class DownloadError(Exception):
    pass


def get_json(url):
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with open_url(url) as response:
                return json.load(response)
        except (OSError, ValueError) as error:
            if attempt == ATTEMPTS:
                raise DownloadError(f"Couldn't read {url}: {error}")
            time.sleep(attempt)


def sha1_of(path):
    digest = hashlib.sha1()
    with path.open("rb") as file:
        while chunk := file.read(65536):
            digest.update(chunk)
    return digest.hexdigest()

def move_into_place(partial, path):
    for attempt in range(5):
        try:
            partial.replace(path)
            return
        except PermissionError:
            time.sleep(0.5)
    raise OSError(f"{path.name} stayed locked by another program")


def download(url, path, sha1, size):
    if size and path.is_file() and path.stat().st_size == size:
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    # tempfile during dl
    partial = path.with_name(path.name + ".part")

    for attempt in range(1, ATTEMPTS + 1):
        try:
            with open_url(url) as response:
                with partial.open("wb") as file:
                    while chunk := response.read(65536):
                        file.write(chunk)
            if sha1 and sha1_of(partial) != sha1:
                raise OSError("hash mismatch")
            move_into_place(partial, path)
            return
        except OSError as error:
            partial.unlink(missing_ok=True)
            if attempt == ATTEMPTS:
                raise DownloadError(f"Failed to download {url}: {error}")
            time.sleep(attempt)


def print_progress(message, done, total):
    if done == 0:
        print(f"\n{message}")
        return
    filled = 30 * done // total
    bar = "#" * filled + "-" * (30 - filled)
    print(f"\r[{bar}] {100 * done // total:3}% ({done}/{total})",
          end="", flush=True)
    if done == total:
        print()


def download_all(message, files, progress=print_progress):
    total = sum(size or 0 for url, path, sha1, size in files)
    done = 0
    progress(message, 0, total)

    with ThreadPoolExecutor(max_workers=config.DOWNLOAD_THREADS) as pool:
        jobs = {pool.submit(download, *file): file[3] or 0 for file in files}
        try:
            for job in as_completed(jobs):
                job.result()
                done += jobs[job]
                progress(message, done, total)
        except BaseException:
            # first failure (or Ctrl+C) - don't start the rest of the queue
            pool.shutdown(wait=False, cancel_futures=True)
            raise

def open_url(url):
    headers = {"User-Agent": config.USER_AGENT}
    host = urlparse(url).hostname or ""
    if host == "api.curseforge.com" or host.endswith(".forgecdn.net"):
        headers["x-api-key"] = config.CURSEFORGE_KEY
    request = urllib.request.Request(url, headers=headers)
    return urllib.request.urlopen(request, timeout=TIMEOUT)