"""
Download Bootstrap and jQuery to the local vendor folder.
Run once before starting the app:  python download_vendor.py
"""

import os
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

FILES = [
    {
        "name": "Bootstrap 5.3.2 CSS",
        "url":  "https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css",
        "dest": os.path.join(BASE_DIR, "app", "static", "vendor", "bootstrap", "css", "bootstrap.min.css"),
    },
    {
        "name": "Bootstrap 5.3.2 JS",
        "url":  "https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js",
        "dest": os.path.join(BASE_DIR, "app", "static", "vendor", "bootstrap", "js", "bootstrap.bundle.min.js"),
    },
    {
        "name": "jQuery 3.7.1",
        "url":  "https://code.jquery.com/jquery-3.7.1.min.js",
        "dest": os.path.join(BASE_DIR, "app", "static", "vendor", "jquery", "jquery.min.js"),
    },
]


def download(name, url, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest):
        print(f"  [SKIP] {name} — already downloaded.")
        return
    print(f"  Downloading {name}...")
    urllib.request.urlretrieve(url, dest)
    print(f"  [OK]   {dest}")


if __name__ == "__main__":
    print("Downloading vendor assets...")
    for f in FILES:
        download(f["name"], f["url"], f["dest"])
    print("\nDone. Run the app with:  python run.py")
