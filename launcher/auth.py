import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from . import config
from .downloader import TIMEOUT

SCOPE = "XboxLive.signin offline_access"
DEVICE_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode"
TOKEN_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/token"
XBOX_URL = "https://user.auth.xboxlive.com/user/authenticate"
XSTS_URL = "https://xsts.auth.xboxlive.com/xsts/authorize"
MINECRAFT_URL = "https://api.minecraftservices.com/authentication/login_with_xbox"
PROFILE_URL = "https://api.minecraftservices.com/minecraft/profile"

# What Xbox says when the XSTS step fails
XSTS_ERRORS = {
    2148916233: "This Microsoft account has no Xbox profile yet. Sign in once at minecraft.net to create it.",
    2148916235: "Xbox Live isn't available in this account's country.",
    2148916238: "This is a child account. An adult has to add it to a Microsoft Family first.",
}


class AuthError(Exception):
    pass


def send(url, body=None, form=False, token=None):
    """Sends one request and gives back the JSON answer, even for error codes,
    because the login servers explain what went wrong in the body."""
    headers = {"Accept": "application/json"}
    data = None
    if form:
        data = urllib.parse.urlencode(body).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        try:
            return json.load(error)
        except ValueError:
            raise AuthError(f"{url} answered {error.code}.")
    except (OSError, ValueError) as error:
        raise AuthError(f"Couldn't reach {url}: {error}")


def start_device_login():
    device = send(DEVICE_URL, {"client_id": config.CLIENT_ID, "scope": SCOPE}, form=True)
    if "device_code" not in device:
        raise AuthError(device.get("error_description", "Microsoft refused to start the sign-in."))
    return device


def finish_device_login(device):
    """Waits until the person has typed the code in, then returns Microsoft's tokens."""
    deadline = time.time() + device["expires_in"]
    interval = device.get("interval", 5)

    while time.time() < deadline:
        time.sleep(interval)
        data = send(TOKEN_URL, {
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            "client_id": config.CLIENT_ID,
            "device_code": device["device_code"],
        }, form=True)

        if "access_token" in data:
            return data
        error = data.get("error")
        if error == "authorization_pending":
            continue
        if error == "slow_down":
            interval += 5
            continue
        raise AuthError(data.get("error_description", f"Sign-in failed ({error})."))

    raise AuthError("The sign-in code ran out. Try again.")


def refresh(refresh_token):
    data = send(TOKEN_URL, {
        "grant_type": "refresh_token",
        "client_id": config.CLIENT_ID,
        "refresh_token": refresh_token,
        "scope": SCOPE,
    }, form=True)

    if "access_token" in data:
        return data
    if data.get("error") == "invalid_grant":
        config.ACCOUNT_FILE.unlink(missing_ok=True)
        raise AuthError("Your sign-in expired. Please sign in again.")
    raise AuthError(data.get("error_description", "Couldn't refresh the sign-in."))


def minecraft_login(microsoft_token):
    """Microsoft token -> Xbox Live -> XSTS -> Minecraft. Returns name, uuid and access_token."""
    xbox = send(XBOX_URL, {
        "Properties": {
            "AuthMethod": "RPS",
            "SiteName": "user.auth.xboxlive.com",
            "RpsTicket": f"d={microsoft_token}",
        },
        "RelyingParty": "http://auth.xboxlive.com",
        "TokenType": "JWT",
    })
    if "Token" not in xbox:
        raise AuthError("Xbox Live refused the sign-in.")

    xsts = send(XSTS_URL, {
        "Properties": {"SandboxId": "RETAIL", "UserTokens": [xbox["Token"]]},
        "RelyingParty": "rp://api.minecraftservices.com/",
        "TokenType": "JWT",
    })
    if "Token" not in xsts:
        raise AuthError(XSTS_ERRORS.get(xsts.get("XErr"), "Xbox refused the sign-in."))
    user_hash = xsts["DisplayClaims"]["xui"][0]["uhs"]

    login = send(MINECRAFT_URL, {"identityToken": f"XBL3.0 x={user_hash};{xsts['Token']}"})
    if "access_token" not in login:
        # New Azure apps get a 403 here until Mojang has approved them
        raise AuthError("Minecraft refused the login. If this is a new app, it needs "
                        "Mojang's approval first: https://aka.ms/mce-reviewappid")

    profile = send(PROFILE_URL, token=login["access_token"])
    if "id" not in profile:
        raise AuthError("This account doesn't own Minecraft: Java Edition.")

    return {"name": profile["name"], "uuid": profile["id"], "access_token": login["access_token"]}


def save_account(refresh_token, name, uuid):
    config.ACCOUNT_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.ACCOUNT_FILE.write_text(json.dumps({
        "refresh_token": refresh_token,
        "name": name,
        "uuid": uuid,
    }), encoding="utf-8")
    if os.name != "nt":
        config.ACCOUNT_FILE.chmod(0o600)  # the refresh token is as good as a password


def load_account():
    try:
        return json.loads(config.ACCOUNT_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def sign_out():
    config.ACCOUNT_FILE.unlink(missing_ok=True)


def sign_in(device):
    """The whole first-time login, after the person has been shown the code."""
    tokens = finish_device_login(device)
    session = minecraft_login(tokens["access_token"])
    save_account(tokens["refresh_token"], session["name"], session["uuid"])
    return session


def get_session():
    """A fresh session for the saved account, or None when nobody is signed in."""
    account = load_account()
    if not account:
        return None
    tokens = refresh(account["refresh_token"])
    session = minecraft_login(tokens["access_token"])
    # Microsoft hands out a new refresh token every time, keep the latest
    save_account(tokens.get("refresh_token", account["refresh_token"]),
                 session["name"], session["uuid"])
    return session
