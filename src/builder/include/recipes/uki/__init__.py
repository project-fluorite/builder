from pathlib import Path
import subprocess
import os
import shutil


def create_dirs(params: dict):
    if os.path.exists(params["workdir"]):
        shutil.rmtree(params["workdir"])
    
    os.mkdir(params["workdir"])
    os.mkdir(f"{params["workdir"]}/fs")

    for i in ["usr", "lib", "bin", "mnt", "proc", "dev", "sys", "etc"]:
        os.mkdir(f"{params["workdir"]}/fs/{i}")

def copy_files(params: dict):
    init = Path(__file__).parent / "init"
    shutil.copy2(init, f"{params["workdir"]}/fs/")

    init2 = Path(__file__).parent / "init_stage2"
    shutil.copy2(init2, f"{params["workdir"]}/fs/bin")

    Path(f"{params["workdir"]}/fs/etc/initrd-release").touch()

def download_binaries(params: dict):

    r = subprocess.run(
        ["wget", params["busybox_bin"],
         "-O", f"{params["workdir"]}/fs/bin/busybox"],
        capture_output=True,
        text=True
    )

    if r.returncode != 0:
        raise Exception("Failed to download busybox")

    r = subprocess.run(
        ["wget", params["linux_deb"],
         "-O", f"{params["workdir"]}/linux.deb"],
        capture_output=True,
        text=True
    )

    if r.returncode != 0:
        raise Exception("Failed to download linux")

    r = subprocess.run(
        ["wget", params["python_binary"],
         "-O", f"{params["workdir"]}/python.tar.zst"],
        capture_output=True,
        text=True
    )

    if r.returncode != 0:
        raise Exception("Failed to download python")
    
def setup_busybox(params: dict):
    r = subprocess.run(
        ["chmod", "+x",
         f"{params["workdir"]}/fs/bin/busybox"],
         capture_output=True,
         text=True
    )

    if r.returncode != 0:
        raise Exception("Failed to make busybox executable")

    r = subprocess.run(
        [f"{params["workdir"]}/fs/bin/busybox",
         "--install",
         f"{params["workdir"]}/fs/bin/"],
        capture_output=True,
        text=True
    )

    if r.returncode != 0:
        raise Exception("Failed to install busybox")

def extract_linux(params: dict):
    r = subprocess.run(
        "".join([
            f"ar p \"{params["workdir"]}/linux.deb\" data.tar.xz | ",
            "tar -xJf - -O --wildcards './boot/vmlinuz-*' ",
            f"> \"{params["workdir"]}/vmlinuz\""
        ]),
        shell=True,
        capture_output=True,
        text=True
    )

    r = subprocess.run(
        "".join([
            f"ar p \"{params["workdir"]}/linux.deb\" data.tar.xz | ",
            f"tar -xJf - -C \"{params["workdir"]}/fs\" --wildcards './usr/lib/modules/*'"
        ]),
        shell=True,
        capture_output=True,
        text=False
    )

def extract_python(params: dict):
    r = subprocess.run(
        ["tar", "--zstd", "-xvf",
         f"{params["workdir"]}/python.tar.zst",
         "-C", f"{params["workdir"]}"],
         capture_output=True,
         text=True
    )

    shutil.copytree(
        f"{params["workdir"]}/python/install",
        f"{params["workdir"]}/fs",
         dirs_exist_ok=True
    )

def setup_modules(params: dict):
    
    r = subprocess.run(
        ["mv", f"{params["workdir"]}/fs/usr/lib/modules",
         f"{params["workdir"]}/fs/lib/modules"],
        capture_output=True,
        text=True
    )

    kv = subprocess.run(
        f"ls \"{params["workdir"]}/fs/lib/modules\" | head -1",
        shell=True,
        capture_output=True,
        text=True
    ).stdout.strip()

    r = subprocess.run(
        ["depmod", "-b", f"{params["workdir"]}/fs", kv],
        capture_output=True,
        text=True
    )

    if r.returncode != 0:
        print(f"Depmod stdout: \n{r.stdout}")
        raise Exception("Depmod failed")

def make_cpio(params: dict):
    subprocess.run(
        "".join([
            f"find \"{params['workdir']}/fs\" -mindepth 1 -printf \"%P\\0\" | ",
            f"cpio --null -o -H newc -D \"{params['workdir']}/fs\" -R root:root | ",
            f"zstd --ultra -20 -T0 > \"{params['workdir']}/initramfs.img\""
        ]),
        shell=True,
        capture_output=True,
        text=False,
        check=True
    )

def ukify(params: dict):
    splash = Path(__file__).parent / "logo_uki.bmp"

    r = subprocess.run(
        [
            "ukify", "build",
            "--linux", f"{params["workdir"]}/vmlinuz",
            "--initrd", f"{params["workdir"]}/initramfs.img",
            "--cmdline", "quiet loglevel=0",
            "--splash", f"{splash}",
            "--output", f"{params["workdir"]}/BOOTX64.EFI"
        ],
        capture_output=True,
        text=True
    )

    if r.returncode != 0:
        print(f"Ukify stdout: \n{r.stdout}")
        print(f"Ukify stderr:\n{r.stderr}")
        raise Exception("Ukify failed")


steps = [
    create_dirs,
    copy_files,
    download_binaries,
    setup_busybox,
    extract_linux,
    extract_python,
    setup_modules,
    make_cpio,
    ukify
]

params = {
    "workdir": "/tmp/uki",
    "kernel": "deb-latest",
    "busybox_bin": "http://www.busybox.net/downloads/binaries/1.35.0-x86_64-linux-musl/busybox",
    "linux_deb": "http://ftp.ru.debian.org/debian/pool/main/l/linux-signed-amd64/linux-image-6.18.9%2Bdeb13-amd64_6.18.9-1~bpo13%2B1_amd64.deb",
    "python_binary": "https://github.com/astral-sh/python-build-standalone/releases/download/20260623/cpython-3.14.6+20260623-x86_64-unknown-linux-musl-noopt+static-full.tar.zst",
    "deploy": False,
    "deploy_target": ""
}
