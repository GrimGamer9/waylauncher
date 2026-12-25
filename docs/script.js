const releases = "https://api.github.com/repos/GrimGamer9/waylauncher/releases";

async function findLatest() {
  const response = await fetch(releases);
  if (!response.ok) {
    return;
  }

  const list = await response.json();
  if (list.length === 0) {
    return;
  }

  const latest = list[0];
  setLink(latest, "download", "WayLauncher-Setup.exe");
  setLink(latest, "download-linux", "WayLauncher-linux-x86_64.tar.gz");
  document.getElementById("version").textContent = "Latest version: " + latest.tag_name;
}

function setLink(release, id, fileName) {
  const file = release.assets.find(function (asset) {
    return asset.name === fileName;
  });

  if (file) {
    document.getElementById(id).href = file.browser_download_url;
  }
}

document.querySelectorAll("figure img").forEach(function (image) {
  function showName() {
    const box = document.createElement("div");
    box.className = "missing";
    box.textContent = "Screenshot goes here: " + image.getAttribute("src");
    image.replaceWith(box);
  }

  if (image.complete && image.naturalWidth === 0) {
    showName();
  } else {
    image.addEventListener("error", showName);
  }
});

findLatest();
