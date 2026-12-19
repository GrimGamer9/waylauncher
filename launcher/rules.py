from . import config


def allowed(rules):
    if not rules:
        return True

    result = False
    for rule in rules:
        # "features" are optional extras (custom resolution etc.) we don't use yet
        if "features" in rule:
            continue
        system = rule.get("os", {})
        if system.get("name", config.OS_NAME) != config.OS_NAME:
            continue
        if system.get("arch") == "x86" and config.ARCH not in ("x86", "i386", "i686"):
            continue
        result = rule["action"] == "allow"
    return result
