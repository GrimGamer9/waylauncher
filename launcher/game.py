from . import java, minecraft
from .downloader import print_progress


def prepare(version_id=None, progress=print_progress):
    """Downloads everything a version needs. No version_id means the latest release."""
    version = minecraft.fetch_version(version_id)
    # Versions before 1.17 don't say which Java they want, they all run on Java 8
    component = version.get("javaVersion", {}).get("component", "jre-legacy")
    java_path = java.install(component, progress)
    classpath = minecraft.install(version, progress)
    return version, java_path, classpath
