from . import java, minecraft
from .downloader import print_progress
from .loaders import fabric


def prepare(version_id=None, progress=print_progress, loader="vanilla"):
    version = minecraft.fetch_version(version_id)
    if loader == "fabric":
        profile = fabric.fabric_profile(version["id"])
        version = fabric.merge_version(version, profile)

    # vers before 1.17 don't say which java they want
    # so fuck em, they get Java 8 and they're gonna like it
    component = version.get("javaVersion", {}).get("component", "jre-legacy")
    java_path = java.install(component, progress)
    classpath = minecraft.install(version, progress)
    return version, java_path, classpath
