import json
import os
import shutil
import subprocess
import sys
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Optional

import minecraft_launcher_lib as mclib


APP_DIR = Path.home() / ".mcat_launcher"
CONFIG_PATH = APP_DIR / "config.json"
INSTANCES_DIR = APP_DIR / "instances"
SHARED_MC_DIR = APP_DIR / "minecraft_core"


@dataclass
class InstanceConfig:
    id: str
    name: str
    mc_version: str
    loader: str = "fabric"   # vanilla | fabric | forge
    ram_gb: int = 4
    java_path: str = ""      # rỗng = tự động


def ensure_dirs():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    INSTANCES_DIR.mkdir(parents=True, exist_ok=True)
    SHARED_MC_DIR.mkdir(parents=True, exist_ok=True)


def default_config() -> dict:
    return {
        "auth_mode": "offline",
        "offline_username": "CoSu_Player",
        "ms_client_id": "",
        "ms_username": "",
        "ms_uuid": "",
        "ms_access_token": "",
        "ms_refresh_token": "",
        "selected_instance": "co-chan-nhan-1201",
        "instances": [
            asdict(InstanceConfig(
                id="co-chan-nhan-1201",
                name="Cổ Chân Nhân · Fabric",
                mc_version="1.20.1",
                loader="fabric",
                ram_gb=4,
            )),
            asdict(InstanceConfig(
                id="vanilla-1211",
                name="Minecraft Vanilla",
                mc_version="1.21.1",
                loader="vanilla",
                ram_gb=4,
            )),
        ],
    }


def load_config() -> dict:
    ensure_dirs()
    if not CONFIG_PATH.exists():
        cfg = default_config()
        save_config(cfg)
        return cfg
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        base = default_config()
        base.update(data)
        return base
    except Exception:
        return default_config()


def save_config(cfg: dict):
    ensure_dirs()
    CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def get_instance_dir(instance_id: str) -> Path:
    d = INSTANCES_DIR / instance_id
    d.mkdir(parents=True, exist_ok=True)
    (d / "mods").mkdir(parents=True, exist_ok=True)
    return d


def open_folder(path: Path):
    path.mkdir(parents=True, exist_ok=True)
    if sys.platform.startswith("win"):
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def detect_java_paths() -> list[str]:
    found: list[str] = []
    candidates: list[Path] = []

    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        candidates.append(Path(java_home) / "bin" / ("javaw.exe" if sys.platform.startswith("win") else "java"))

    if sys.platform.startswith("win"):
        for root in [Path("C:/Program Files/Java"), Path("C:/Program Files/Eclipse Adoptium"), Path("C:/Program Files/Microsoft")]:
            if root.exists():
                for exe in root.glob("*/bin/javaw.exe"):
                    candidates.append(exe)

    which_java = shutil.which("javaw" if sys.platform.startswith("win") else "java")
    if which_java:
        candidates.append(Path(which_java))

    for c in candidates:
        s = str(c)
        if c.exists() and s not in found:
            found.append(s)
    return found


def list_mods(instance_id: str) -> list[dict]:
    mods_dir = get_instance_dir(instance_id) / "mods"
    result = []
    for p in sorted(mods_dir.iterdir(), key=lambda x: x.name.lower()):
        if not p.is_file():
            continue
        if p.name.endswith(".jar"):
            result.append({"name": p.name, "path": p, "enabled": True, "size_kb": max(1, p.stat().st_size // 1024)})
        elif p.name.endswith(".jar.disabled"):
            result.append({"name": p.name[:-9], "path": p, "enabled": False, "size_kb": max(1, p.stat().st_size // 1024)})
    return result


def toggle_mod(mod_path: Path) -> Path:
    if mod_path.name.endswith(".jar"):
        target = mod_path.with_name(mod_path.name + ".disabled")
    elif mod_path.name.endswith(".jar.disabled"):
        target = mod_path.with_name(mod_path.name[:-9])
    else:
        return mod_path
    mod_path.rename(target)
    return target


def add_mod_file(instance_id: str, src_file: Path) -> Path:
    mods_dir = get_instance_dir(instance_id) / "mods"
    dst = mods_dir / src_file.name
    shutil.copy2(src_file, dst)
    return dst


def offline_uuid(username: str) -> str:
    return str(uuid.uuid3(uuid.NAMESPACE_DNS, f"OfflinePlayer:{username}"))


def find_launch_version_id(mc_version: str, loader: str, mc_dir: str) -> str:
    installed = mclib.utils.get_installed_versions(mc_dir)
    if loader == "fabric":
        for v in installed:
            vid = v.get("id", "")
            if "fabric-loader" in vid and vid.endswith(mc_version):
                return vid
    elif loader == "forge":
        for v in installed:
            vid = v.get("id", "")
            if "forge" in vid.lower() and mc_version in vid:
                return vid
    return mc_version


def prepare_and_build_command(
    cfg: dict,
    inst: dict,
    on_status: Callable[[str], None],
    on_progress: Callable[[int, int], None],
) -> list[str]:
    mc_dir = str(SHARED_MC_DIR)
    inst_dir = str(get_instance_dir(inst["id"]))
    mc_ver = inst["mc_version"]
    loader = inst.get("loader", "vanilla")

    max_val = [100]

    def set_status(text: str):
        on_status(text)

    def set_progress(val: int):
        on_progress(val, max_val[0])

    def set_max(val: int):
        max_val[0] = max(1, val)

    callback = {"setStatus": set_status, "setProgress": set_progress, "setMax": set_max}

    on_status(f"Kiểm tra & tải Minecraft {mc_ver}...")
    mclib.install.install_minecraft_version(mc_ver, mc_dir, callback=callback)

    if loader == "fabric":
        on_status(f"Kiểm tra & cài đặt Fabric Loader cho {mc_ver}...")
        mclib.fabric.install_fabric(mc_ver, mc_dir, callback=callback)
    elif loader == "forge":
        on_status(f"Tìm phiên bản Forge cho {mc_ver}...")
        forge_ver = mclib.forge.find_forge_version(mc_ver)
        if not forge_ver:
            raise RuntimeError(f"Không tìm thấy bản Forge phù hợp cho Minecraft {mc_ver}.")
        on_status(f"Đang cài đặt Forge {forge_ver}...")
        mclib.forge.install_forge_version(forge_ver, mc_dir, callback=callback)

    launch_id = find_launch_version_id(mc_ver, loader, mc_dir)

    if cfg.get("auth_mode") == "microsoft" and cfg.get("ms_access_token"):
        username = cfg.get("ms_username") or "Player"
        user_uuid = cfg.get("ms_uuid") or offline_uuid(username)
        token = cfg.get("ms_access_token")
    else:
        username = (cfg.get("offline_username") or "CoSu_Player").strip() or "CoSu_Player"
        user_uuid = offline_uuid(username)
        token = "0"

    ram_gb = max(2, int(inst.get("ram_gb", 4)))
    options: dict = {
        "username": username,
        "uuid": user_uuid,
        "token": token,
        "gameDirectory": inst_dir,
        "jvmArguments": [f"-Xmx{ram_gb}G", "-Xms1G"],
    }

    custom_java = (inst.get("java_path") or "").strip()
    if custom_java and Path(custom_java).exists():
        options["executablePath"] = custom_java

    on_status(f"Đang khởi chạy {launch_id} ({ram_gb} GB RAM)...")
    return mclib.command.get_minecraft_command(launch_id, mc_dir, options)
