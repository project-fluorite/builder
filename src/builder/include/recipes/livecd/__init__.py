import subprocess
import os


def run(cmd, check=True, capture=False):

    result = subprocess.run(
        cmd, check=check, text=True, capture_output=capture
    )
    if capture and result.stdout:
        print(result.stdout.strip())
    return result


def create_empty_image(params):

    total_mb = (params["align_mb"]
                + params["fat32_mb"]
                + params["empty_mb"]
                + params["ext4_mb"]
                + params["align_mb"])
    run(["dd", "if=/dev/zero", f"of={params['img_path']}",
         "bs=1M", f"count={total_mb}", "status=progress"])


def attach_loop(params):

    result = run(
        ["losetup", "--find", "--partscan", "--show", params["img_path"]],
        capture=True,
    )
    loop_dev = result.stdout.strip()
    params["loop_dev"] = loop_dev
    print(f"Loop-устройство: {loop_dev}")


def create_partition_table(params):

    run(["parted", params["loop_dev"], "--script", "mklabel", "msdos"])


def create_partitions(params):

    loop_dev = params["loop_dev"]
    start = params["align_mb"]
    end1 = start + params["fat32_mb"]
    end2 = end1 + params["empty_mb"]
    end3 = end2 + params["ext4_mb"]

    run(["parted", loop_dev, "--script", "mkpart", "primary", "fat32",
         f"{start}MiB", f"{end1}MiB"])
    run(["parted", loop_dev, "--script", "mkpart", "primary",
         f"{end1}MiB", f"{end2}MiB"])
    run(["parted", loop_dev, "--script", "mkpart", "primary", "ext4",
         f"{end2}MiB", f"{end3}MiB"])


def format_partitions(params):

    loop_dev = params["loop_dev"]
    run(["mkfs.vfat", "-F", "32", f"{loop_dev}p1"])
    run(["mkfs.ext4", f"{loop_dev}p3"])


def write_uki(params):

    if not os.path.exists(params["uki_img"]):
        raise RuntimeError("UKI image does not exists")

    partition = f"{params["loop_dev"]}p1"

    mountpoint = "/mnt/ukimntpt"
    boot_dir = os.path.join(mountpoint, "EFI/BOOT")
    os.makedirs(mountpoint, exist_ok=True)

    run(["mount", partition, mountpoint])

    os.makedirs(boot_dir)

    run(["cp", params["uki_img"], boot_dir])

    run(["umount", partition])

    os.rmdir(mountpoint)


def dd_rootfs(params):

    loop_dev = params["loop_dev"]
    image_to_dd = params["rootfs_img"]
    if not os.path.exists(image_to_dd):
        print(f"[!] Файл {image_to_dd} не найден — пропускаю dd.")
        return
    run(["dd", f"if={image_to_dd}", f"of={loop_dev}p2",
         "bs=4M", "status=progress", "conv=noerror,sync"])


def detach_loop(params):

    loop_dev = params.get("loop_dev")
    if loop_dev:
        run(["losetup", "--detach", loop_dev], check=False)

params = {
    "img_path": "/tmp/fluorite.bin",
    "rootfs_img": "/tmp/rootfs/rootfs.squashfs",
    "uki_img": "/tmp/uki/BOOTX64.EFI",
    "fat32_mb": 300,
    "empty_mb": 1000,
    "ext4_mb": 300,
    "align_mb": 1,
    "loop_dev": None,
}

steps = [
    create_empty_image,
    attach_loop,
    create_partition_table,
    create_partitions,
    format_partitions,
    write_uki,
    dd_rootfs,
    detach_loop
]
