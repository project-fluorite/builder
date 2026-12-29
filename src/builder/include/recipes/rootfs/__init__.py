from pathlib import Path
from datetime import datetime
import subprocess
import shutil
import os
import signal


def run_in_chroot(chroot_path, command):
    targets = [f"{chroot_path}/{d}" for d in ("proc", "sys", "dev")]
    script = f"export HOME=/root LC_ALL=C\n{command}"
    proc = None
    try:
        for t, fs in zip(targets, ("proc", "sysfs", "devtmpfs")):
            subprocess.run(["mount", "-t", fs, "none", t], check=True)
        proc = subprocess.Popen(["chroot", chroot_path, "/bin/bash", "--login", "-c", script])
        return proc.wait()
    finally:
        if proc and proc.poll() is None:
            proc.kill()
            proc.wait()
        old = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT})
        try:
            for t in reversed(targets):
                subprocess.run(["umount", "-l", t], capture_output=True)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, old)


def create_dirs(params: dict):

    if os.path.exists(params["workdir"]):
        shutil.rmtree(params["workdir"])

    os.mkdir(params["workdir"])
    os.mkdir(params["workdir"] + "/chroot")
    os.mkdir(params["workdir"] + "/image")

    os.makedirs(params["workdir"] + "/chroot/usr/lib/python3/dist-packages")

def debootstrap(params: dict):
    cmd = [
        "debootstrap", "--variant=minbase", "--include=sysvinit-core",
        "--exclude=systemd,systemd-sysv,systemd-timesyncd,systemd-resolved,libpam-systemd",
        "--components=main",
        params["deb_release"], params["workdir"] + "/chroot",
        params["deb_mirror"]
    ]

    result = subprocess.run(cmd, capture_output=False, text=True)


def install_packages(params: dict):
    run_in_chroot(
        params["workdir"] + "/chroot",
        f'echo "deb {params["deb_mirror"]} trixie main contrib non-free non-free-firmware" > /etc/apt/sources.list'
    )
    run_in_chroot(
        params["workdir"] + "/chroot", "apt update"
    )

    pkgs_path = Path(__file__).parent / "packages"
    with open(pkgs_path) as f:
        l = f.readlines()

    pkgs = " ".join([line.strip() for line in l])

    print("installing", pkgs)
    run_in_chroot(params["workdir"] + "/chroot", f"DEBIAN_FRONTEND=noninteractive apt-get install -y {pkgs}")

def install_extras(params: dict):

    subprocess.run([
        "git", "clone",
        "https://github.com/AdnanHodzic/auto-cpufreq.git",
        params["workdir"] + "/chroot/tmp/acf"
    ])
    run_in_chroot(
        params["workdir"] + "/chroot",
        """
cd /tmp/acf
./auto-cpufreq-installer --install
cd /
"""
    )

def install_desktop(params: dict):

    subprocess.run([
        "git", "clone", "-b", params["fldesktop_branch"],
        "https://github.com/fluorite-systems/fldesktop",
        params["workdir"] + "/chroot/tmp/fd"
    ])
    run_in_chroot(
        params["workdir"] + "/chroot",
        "mv /tmp/fd/src/fldesktop /usr/lib/python3/dist-packages/fldesktop"
    )

    subprocess.run([
        "git", "clone",
        "https://github.com/fluorite-systems/wallpapers",
        params["workdir"] + "/chroot/tmp/wp"
    ])
    run_in_chroot(
        params["workdir"] + "/chroot",
        "mv /tmp/wp/wallpapers /usr/share/wallpapers"
    )

def postinstall_cleanup(params: dict):
    run_in_chroot(
        params["workdir"] + "/chroot",
        "apt-get purge -y --auto-remove "
        "build-essential gcc g++ make dpkg-dev cpp binutils fakeroot "
        "qt6-base-dev qt6-base-dev-tools qt6-declarative-dev qt6-declarative-dev-tools "
        "libgtk-3-dev libcairo2-dev libgirepository-2.0-dev "
        "git manpages manpages-dev"
    )

    run_in_chroot(
        params["workdir"] + "/chroot",
        """
apt-get autoremove -y || true
apt-get clean
rm -rf /tmp/* /var/lib/apt/lists/*
rm -rf /var/log/* /var/cache/debconf/*
""")

def copy_overlay(params: dict):
    shutil.copytree(
        Path(__file__).parent / "rootfs-overlay",
        params["workdir"] + "/chroot/",
        dirs_exist_ok=True
    )

def configure(params: dict):
    run_in_chroot(
        params["workdir"] + "/chroot",
        """
useradd -m -s /bin/bash -d /home fluorite
echo "fluorite:parol" | chpasswd
groupadd -r seat
usermod -aG sudo,audio,video,seat,render,input,dialout,cdrom,lp,lpadmin,plugdev,bluetooth,kvm,scanner fluorite
chown -R fluorite:fluorite /home
dbus-uuidgen > /var/lib/dbus/machine-id
ln -sfn /usr/share/icons/Oxygen_Black/cursors /usr/share/icons/default/cursors
mkdir -p /lib/modules
"""
    )
    with open(params["workdir"] + "/chroot/etc/os-release", "w") as f:
        f.write(
f"""NAME="Fluorite"
PRETTY_NAME="Project Fluorite codename \"{params["os_codename"]}\""
ID=fluorite
VERSION="{params["os_codename"]} ({params["buildno"]})"
VERSION_CODENAME="{params["os_codename"].lower()}"
BUILD_ID="{params["buildno"]}"
HOME_URL="https://project-fluorite.github.io"
LOGO=logo_text
"""
        )

def make_squashfs(params: dict):
    if os.path.exists(params["workdir"] + "/rootfs.squashfs"):
        os.remove(params["workdir"] + "/rootfs.squashfs")

    subprocess.run([
        "mksquashfs", params["workdir"] + "/chroot",
        params["workdir"] + "/rootfs.squashfs", "-e", "boot"
    ])


steps = [
    create_dirs,
    debootstrap,
    install_packages,
    #install_extras,
    install_desktop,
    postinstall_cleanup,
    copy_overlay,
    configure,
    make_squashfs
]

params = {
    "workdir": "/tmp/rootfs",
    "deploy": False,
    "deploy_target": "",
    "deb_mirror": "http://deb.debian.org/debian",
    "deb_release": "trixie",
    "fldesktop_branch": "raw",
    "os_codename": "Dawn",
    "buildno": datetime.now().strftime('%y%m%d%H%M')
}
