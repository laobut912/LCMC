import subprocess
import sys
import webbrowser
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSlider,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

import launcher_core as core
from ui_styles import DARK_QSS


def resource_path(rel: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    return base / rel


class LaunchWorker(QThread):
    status_changed = Signal(str)
    progress_changed = Signal(int, int)
    log_line = Signal(str)
    finished_ok = Signal()
    failed = Signal(str)

    def __init__(self, cfg: dict, inst: dict):
        super().__init__()
        self.cfg = cfg
        self.inst = inst

    def run(self):
        try:
            cmd = core.prepare_and_build_command(
                self.cfg,
                self.inst,
                lambda s: self.status_changed.emit(s),
                lambda cur, mx: self.progress_changed.emit(cur, mx),
            )
            self.log_line.emit("Lệnh khởi chạy: " + " ".join(cmd[:6]) + " ...")
            creation_flags = subprocess.CREATE_NO_WINDOW if sys.platform.startswith("win") else 0
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=creation_flags,
            )
            self.status_changed.emit("Minecraft đang chạy...")
            if proc.stdout:
                for line in proc.stdout:
                    self.log_line.emit(line.rstrip())
            proc.wait()
            self.finished_ok.emit()
        except Exception as exc:
            self.failed.emit(str(exc))


class NewInstanceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Tạo bản chơi mới")
        self.setFixedSize(380, 250)
        self.setStyleSheet(DARK_QSS)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Ví dụ: Cổ Chân Nhân 1.20.1")

        self.ver_combo = QComboBox()
        self.ver_combo.setEditable(True)
        self.ver_combo.addItems(["1.20.1", "1.21.1", "1.21.4", "1.19.4", "1.16.5", "1.12.2"])

        self.loader_combo = QComboBox()
        self.loader_combo.addItems(["fabric", "vanilla", "forge"])

        self.ram_slider = QSlider(Qt.Horizontal)
        self.ram_slider.setRange(2, 16)
        self.ram_slider.setValue(4)
        self.ram_label = QLabel("4 GB")
        self.ram_slider.valueChanged.connect(lambda v: self.ram_label.setText(f"{v} GB"))

        ram_row = QHBoxLayout()
        ram_row.addWidget(self.ram_slider)
        ram_row.addWidget(self.ram_label)

        form.addRow("Tên bản chơi:", self.name_edit)
        form.addRow("Phiên bản MC:", self.ver_combo)
        form.addRow("Loader:", self.loader_combo)
        form.addRow("Bộ nhớ RAM:", ram_row)
        layout.addLayout(form)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton("Hủy")
        cancel_btn.setProperty("secondary", True)
        cancel_btn.clicked.connect(self.reject)

        ok_btn = QPushButton("Tạo bản chơi")
        ok_btn.setObjectName("PlayButton")
        ok_btn.setFixedHeight(36)
        ok_btn.clicked.connect(self.accept)

        btns.addWidget(cancel_btn)
        btns.addWidget(ok_btn)
        layout.addLayout(btns)

    def get_instance(self) -> dict:
        name = self.name_edit.text().strip() or f"Minecraft {self.ver_combo.currentText()}"
        slug = "".join(c.lower() if c.isalnum() else "-" for c in name).strip("-") or "instance"
        return {
            "id": f"{slug}-{self.ver_combo.currentText().replace('.', '')}",
            "name": name,
            "mc_version": self.ver_combo.currentText().strip(),
            "loader": self.loader_combo.currentText().strip(),
            "ram_gb": self.ram_slider.value(),
            "java_path": "",
        }


class LogDialog(QDialog):
    def __init__(self, logs: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nhật ký khởi chạy Minecraft")
        self.resize(720, 420)
        self.setStyleSheet(DARK_QSS)
        layout = QVBoxLayout(self)
        self.viewer = QTextEdit()
        self.viewer.setReadOnly(True)
        self.viewer.setPlainText("\n".join(logs[-300:]))
        layout.addWidget(self.viewer)


class LauncherWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = core.load_config()
        self.logs: list[str] = []
        self.worker: LaunchWorker | None = None

        self.setWindowTitle("MCAT Launcher")
        self.setFixedSize(1020, 620)
        icon_file = resource_path("assets/icon.png")
        if icon_file.exists():
            self.setWindowIcon(QIcon(str(icon_file)))
        self.setStyleSheet(DARK_QSS)

        root = QWidget()
        self.setCentralWidget(root)
        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        main_layout.addWidget(self._build_topbar())

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_home_page())
        self.stack.addWidget(self._build_instances_page())
        self.stack.addWidget(self._build_mods_page())
        self.stack.addWidget(self._build_settings_page())
        main_layout.addWidget(self.stack, 1)

        self._switch_tab(0)
        self._refresh_all()

    def _build_topbar(self) -> QWidget:
        bar = QFrame()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(58)
        hl = QHBoxLayout(bar)
        hl.setContentsMargins(20, 0, 20, 0)
        hl.setSpacing(10)

        brand = QLabel("MCAT LAUNCHER")
        brand.setObjectName("BrandTitle")
        hl.addWidget(brand)
        hl.addSpacing(20)

        self.nav_buttons: list[QPushButton] = []
        for idx, label in enumerate(["Trang chủ", "Phiên bản", "Mods", "Cài đặt"]):
            btn = QPushButton(label)
            btn.setProperty("nav", True)
            btn.clicked.connect(lambda checked=False, i=idx: self._switch_tab(i))
            self.nav_buttons.append(btn)
            hl.addWidget(btn)

        hl.addStretch()

        self.account_btn = QPushButton("Tài khoản")
        self.account_btn.setProperty("secondary", True)
        self.account_btn.clicked.connect(lambda: self._switch_tab(3))
        hl.addWidget(self.account_btn)
        return bar

    def _build_home_page(self) -> QWidget:
        page = QWidget()
        hl = QHBoxLayout(page)
        hl.setContentsMargins(24, 24, 24, 24)
        hl.setSpacing(18)

        # Left Hero Card
        hero = QFrame()
        hero.setProperty("card", True)
        h_lay = QVBoxLayout(hero)
        h_lay.setContentsMargins(26, 26, 26, 26)
        h_lay.setSpacing(12)

        self.hero_badge = QLabel("FABRIC · 1.20.1")
        self.hero_badge.setObjectName("Badge")
        self.hero_badge.setFixedWidth(150)
        h_lay.addWidget(self.hero_badge)

        self.hero_title = QLabel("Cổ Chân Nhân")
        self.hero_title.setObjectName("HeroTitle")
        h_lay.addWidget(self.hero_title)

        self.hero_meta = QLabel("RAM: 4 GB · 0 mod đang bật · Java: Tự động")
        self.hero_meta.setObjectName("MutedText")
        h_lay.addWidget(self.hero_meta)

        h_lay.addStretch()

        self.status_label = QLabel("Sẵn sàng khởi chạy.")
        self.status_label.setObjectName("MutedText")
        h_lay.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        h_lay.addWidget(self.progress_bar)

        btn_row = QHBoxLayout()
        self.play_btn = QPushButton("CHƠI NGAY")
        self.play_btn.setObjectName("PlayButton")
        self.play_btn.setMinimumHeight(46)
        self.play_btn.clicked.connect(self._on_play)

        open_dir_btn = QPushButton("Thư mục game")
        open_dir_btn.setProperty("secondary", True)
        open_dir_btn.setMinimumHeight(46)
        open_dir_btn.clicked.connect(self._open_selected_instance_dir)

        log_btn = QPushButton("Xem Log")
        log_btn.setProperty("secondary", True)
        log_btn.setMinimumHeight(46)
        log_btn.clicked.connect(lambda: LogDialog(self.logs, self).exec())

        btn_row.addWidget(self.play_btn, 2)
        btn_row.addWidget(open_dir_btn, 1)
        btn_row.addWidget(log_btn, 1)
        h_lay.addLayout(btn_row)

        # Right Quick Instance Panel
        side = QFrame()
        side.setProperty("card", True)
        side.setFixedWidth(300)
        s_lay = QVBoxLayout(side)
        s_lay.setContentsMargins(18, 18, 18, 18)
        s_lay.setSpacing(10)

        s_title = QLabel("Bản chơi của bạn")
        s_title.setObjectName("SectionTitle")
        s_lay.addWidget(s_title)

        self.home_instance_list = QListWidget()
        self.home_instance_list.currentRowChanged.connect(self._on_select_instance_row)
        s_lay.addWidget(self.home_instance_list, 1)

        add_quick_btn = QPushButton("+ Tạo bản chơi mới")
        add_quick_btn.setProperty("secondary", True)
        add_quick_btn.clicked.connect(self._create_instance)
        s_lay.addWidget(add_quick_btn)

        hl.addWidget(hero, 1)
        hl.addWidget(side)
        return page

    def _build_instances_page(self) -> QWidget:
        page = QWidget()
        vl = QVBoxLayout(page)
        vl.setContentsMargins(24, 24, 24, 24)
        vl.setSpacing(14)

        top = QHBoxLayout()
        title = QLabel("Quản lý Phiên bản & Bản chơi")
        title.setObjectName("SectionTitle")
        top.addWidget(title)
        top.addStretch()

        new_btn = QPushButton("+ Tạo bản chơi mới")
        new_btn.setObjectName("PlayButton")
        new_btn.setFixedHeight(36)
        new_btn.clicked.connect(self._create_instance)

        del_btn = QPushButton("Xóa bản đang chọn")
        del_btn.setProperty("danger", True)
        del_btn.setFixedHeight(36)
        del_btn.clicked.connect(self._delete_selected_instance)

        top.addWidget(del_btn)
        top.addWidget(new_btn)
        vl.addLayout(top)

        card = QFrame()
        card.setProperty("card", True)
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 16, 16, 16)
        self.instances_list = QListWidget()
        self.instances_list.currentRowChanged.connect(self._on_select_instance_row)
        c_lay.addWidget(self.instances_list)
        vl.addWidget(card, 1)
        return page

    def _build_mods_page(self) -> QWidget:
        page = QWidget()
        vl = QVBoxLayout(page)
        vl.setContentsMargins(24, 24, 24, 24)
        vl.setSpacing(12)

        top = QHBoxLayout()
        self.mods_title = QLabel("Quản lý Mod")
        self.mods_title.setObjectName("SectionTitle")
        top.addWidget(self.mods_title)
        top.addStretch()

        self.mod_search = QLineEdit()
        self.mod_search.setPlaceholderText("Tìm mod...")
        self.mod_search.setFixedWidth(200)
        self.mod_search.textChanged.connect(self._refresh_mods_list)

        add_btn = QPushButton("+ Thêm Mod (.jar)")
        add_btn.setObjectName("PlayButton")
        add_btn.setFixedHeight(34)
        add_btn.clicked.connect(self._add_mod_files)

        toggle_btn = QPushButton("Bật / Tắt Mod")
        toggle_btn.setProperty("secondary", True)
        toggle_btn.clicked.connect(self._toggle_selected_mod)

        open_btn = QPushButton("Mở thư mục mods")
        open_btn.setProperty("secondary", True)
        open_btn.clicked.connect(self._open_mods_folder)

        del_btn = QPushButton("Xóa")
        del_btn.setProperty("danger", True)
        del_btn.clicked.connect(self._delete_selected_mod)

        top.addWidget(self.mod_search)
        top.addWidget(toggle_btn)
        top.addWidget(open_btn)
        top.addWidget(del_btn)
        top.addWidget(add_btn)
        vl.addLayout(top)

        card = QFrame()
        card.setProperty("card", True)
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 16, 16, 16)
        self.mods_list = QListWidget()
        self.mods_list.itemDoubleClicked.connect(lambda _: self._toggle_selected_mod())
        c_lay.addWidget(self.mods_list)
        vl.addWidget(card, 1)
        return page

    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        hl = QHBoxLayout(page)
        hl.setContentsMargins(24, 24, 24, 24)
        hl.setSpacing(18)

        # Account Card
        acc_card = QFrame()
        acc_card.setProperty("card", True)
        a_lay = QVBoxLayout(acc_card)
        a_lay.setContentsMargins(20, 20, 20, 20)
        a_lay.setSpacing(12)

        t1 = QLabel("Tài khoản (Offline & Microsoft)")
        t1.setObjectName("SectionTitle")
        a_lay.addWidget(t1)

        self.auth_combo = QComboBox()
        self.auth_combo.addItems(["Offline (Chơi ngay)", "Microsoft (Bản quyền)"])
        self.auth_combo.currentIndexChanged.connect(self._save_settings)
        a_lay.addWidget(QLabel("Chế độ đăng nhập:"))
        a_lay.addWidget(self.auth_combo)

        self.offline_name_edit = QLineEdit()
        self.offline_name_edit.setPlaceholderText("Tên nhân vật Offline...")
        self.offline_name_edit.editingFinished.connect(self._save_settings)
        a_lay.addWidget(QLabel("Tên nhân vật Offline:"))
        a_lay.addWidget(self.offline_name_edit)

        self.ms_client_edit = QLineEdit()
        self.ms_client_edit.setPlaceholderText("Azure App Client ID (cho đăng nhập Microsoft)")
        self.ms_client_edit.editingFinished.connect(self._save_settings)
        a_lay.addWidget(QLabel("Microsoft Client ID (tùy chọn):"))
        a_lay.addWidget(self.ms_client_edit)

        ms_btn = QPushButton("Đăng nhập Microsoft qua trình duyệt")
        ms_btn.setProperty("secondary", True)
        ms_btn.clicked.connect(self._start_ms_login)
        a_lay.addWidget(ms_btn)

        self.ms_status_label = QLabel("Chưa đăng nhập Microsoft.")
        self.ms_status_label.setObjectName("MutedText")
        a_lay.addWidget(self.ms_status_label)
        a_lay.addStretch()

        # Performance & Java Card
        perf_card = QFrame()
        perf_card.setProperty("card", True)
        p_lay = QVBoxLayout(perf_card)
        p_lay.setContentsMargins(20, 20, 20, 20)
        p_lay.setSpacing(12)

        t2 = QLabel("Hiệu năng, RAM & Java (cho bản đang chọn)")
        t2.setObjectName("SectionTitle")
        p_lay.addWidget(t2)

        self.set_ram_label = QLabel("RAM cấp phát: 4 GB")
        p_lay.addWidget(self.set_ram_label)

        self.set_ram_slider = QSlider(Qt.Horizontal)
        self.set_ram_slider.setRange(2, 16)
        self.set_ram_slider.valueChanged.connect(self._on_ram_changed)
        p_lay.addWidget(self.set_ram_slider)

        p_lay.addWidget(QLabel("Đường dẫn Java (để trống = Tự động):"))
        java_row = QHBoxLayout()
        self.java_edit = QLineEdit()
        self.java_edit.setPlaceholderText("Tự động dùng Java phù hợp...")
        self.java_edit.editingFinished.connect(self._save_instance_perf)

        browse_java = QPushButton("Chọn...")
        browse_java.setProperty("secondary", True)
        browse_java.clicked.connect(self._browse_java)

        auto_java = QPushButton("Tự động")
        auto_java.setProperty("secondary", True)
        auto_java.clicked.connect(self._reset_java_auto)

        java_row.addWidget(self.java_edit, 1)
        java_row.addWidget(browse_java)
        java_row.addWidget(auto_java)
        p_lay.addLayout(java_row)

        detected = core.detect_java_paths()
        det_lbl = QLabel(f"Java tìm thấy trên máy: {len(detected)}")
        det_lbl.setObjectName("MutedText")
        p_lay.addWidget(det_lbl)

        open_root_btn = QPushButton("Mở thư mục dữ liệu Launcher")
        open_root_btn.setProperty("secondary", True)
        open_root_btn.clicked.connect(lambda: core.open_folder(core.APP_DIR))
        p_lay.addWidget(open_root_btn)
        p_lay.addStretch()

        hl.addWidget(acc_card, 1)
        hl.addWidget(perf_card, 1)
        return page

    def _switch_tab(self, index: int):
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setProperty("active", i == index)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if index == 2:
            self._refresh_mods_list()

    def _selected_instance(self) -> dict:
        instances = self.cfg.get("instances", [])
        sel_id = self.cfg.get("selected_instance")
        for inst in instances:
            if inst["id"] == sel_id:
                return inst
        if instances:
            self.cfg["selected_instance"] = instances[0]["id"]
            return instances[0]
        fallback = core.default_config()["instances"][0]
        self.cfg["instances"] = [fallback]
        self.cfg["selected_instance"] = fallback["id"]
        return fallback

    def _refresh_all(self):
        instances = self.cfg.get("instances", [])
        sel = self._selected_instance()
        sel_idx = 0

        for lw in [self.home_instance_list, self.instances_list]:
            lw.blockSignals(True)
            lw.clear()
            for i, inst in enumerate(instances):
                label = f"{inst['name']}   [{inst['loader'].upper()} {inst['mc_version']}]"
                lw.addItem(QListWidgetItem(label))
                if inst["id"] == sel["id"]:
                    sel_idx = i
            lw.setCurrentRow(sel_idx)
            lw.blockSignals(False)

        mods = core.list_mods(sel["id"])
        enabled_mods = sum(1 for m in mods if m["enabled"])
        self.hero_badge.setText(f"{sel['loader'].upper()} · {sel['mc_version']}")
        self.hero_title.setText(sel["name"])
        java_txt = "Tùy chỉnh" if sel.get("java_path") else "Tự động"
        self.hero_meta.setText(f"RAM: {sel.get('ram_gb', 4)} GB  ·  {enabled_mods}/{len(mods)} mod đang bật  ·  Java: {java_txt}")
        self.mods_title.setText(f"Quản lý Mod · {sel['name']}")

        # Account & Settings sync
        self.auth_combo.blockSignals(True)
        self.auth_combo.setCurrentIndex(1 if self.cfg.get("auth_mode") == "microsoft" else 0)
        self.auth_combo.blockSignals(False)

        self.offline_name_edit.setText(self.cfg.get("offline_username", "CoSu_Player"))
        self.ms_client_edit.setText(self.cfg.get("ms_client_id", ""))
        if self.cfg.get("ms_username"):
            self.ms_status_label.setText(f"Đã liên kết Microsoft: {self.cfg['ms_username']}")
        else:
            self.ms_status_label.setText("Chưa đăng nhập Microsoft (đang dùng Offline).")

        active_user = self.cfg["ms_username"] if (self.cfg.get("auth_mode") == "microsoft" and self.cfg.get("ms_username")) else self.cfg.get("offline_username", "CoSu_Player")
        mode_tag = "MS" if self.cfg.get("auth_mode") == "microsoft" else "Offline"
        self.account_btn.setText(f"{active_user} ({mode_tag})")

        self.set_ram_slider.blockSignals(True)
        self.set_ram_slider.setValue(int(sel.get("ram_gb", 4)))
        self.set_ram_slider.blockSignals(False)
        self.set_ram_label.setText(f"RAM cấp phát: {sel.get('ram_gb', 4)} GB")
        self.java_edit.setText(sel.get("java_path", ""))

        self._refresh_mods_list()

    def _on_select_instance_row(self, row: int):
        instances = self.cfg.get("instances", [])
        if 0 <= row < len(instances):
            self.cfg["selected_instance"] = instances[row]["id"]
            core.save_config(self.cfg)
            self._refresh_all()

    def _create_instance(self):
        dlg = NewInstanceDialog(self)
        if dlg.exec() == QDialog.Accepted:
            inst = dlg.get_instance()
            self.cfg["instances"].append(inst)
            self.cfg["selected_instance"] = inst["id"]
            core.save_config(self.cfg)
            self._refresh_all()

    def _delete_selected_instance(self):
        if len(self.cfg["instances"]) <= 1:
            QMessageBox.information(self, "Thông báo", "Cần giữ lại ít nhất 1 bản chơi.")
            return
        sel = self._selected_instance()
        self.cfg["instances"] = [x for x in self.cfg["instances"] if x["id"] != sel["id"]]
        self.cfg["selected_instance"] = self.cfg["instances"][0]["id"]
        core.save_config(self.cfg)
        self._refresh_all()

    def _refresh_mods_list(self):
        sel = self._selected_instance()
        query = self.mod_search.text().strip().lower()
        self.mods_list.clear()
        for mod in core.list_mods(sel["id"]):
            if query and query not in mod["name"].lower():
                continue
            state_txt = "BẬT" if mod["enabled"] else "TẮT"
            item = QListWidgetItem(f"[{state_txt}]  {mod['name']}   ({mod['size_kb']} KB)")
            item.setData(Qt.UserRole, str(mod["path"]))
            self.mods_list.addItem(item)

    def _add_mod_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Chọn file Mod (.jar)", "", "Minecraft Mods (*.jar)")
        if not files:
            return
        sel = self._selected_instance()
        for f in files:
            core.add_mod_file(sel["id"], Path(f))
        self._refresh_all()

    def _toggle_selected_mod(self):
        item = self.mods_list.currentItem()
        if not item:
            return
        p = Path(item.data(Qt.UserRole))
        if p.exists():
            core.toggle_mod(p)
            self._refresh_all()

    def _delete_selected_mod(self):
        item = self.mods_list.currentItem()
        if not item:
            return
        p = Path(item.data(Qt.UserRole))
        if p.exists():
            p.unlink()
            self._refresh_all()

    def _open_selected_instance_dir(self):
        core.open_folder(core.get_instance_dir(self._selected_instance()["id"]))

    def _open_mods_folder(self):
        core.open_folder(core.get_instance_dir(self._selected_instance()["id"]) / "mods")

    def _save_settings(self):
        self.cfg["auth_mode"] = "microsoft" if self.auth_combo.currentIndex() == 1 else "offline"
        self.cfg["offline_username"] = self.offline_name_edit.text().strip() or "CoSu_Player"
        self.cfg["ms_client_id"] = self.ms_client_edit.text().strip()
        core.save_config(self.cfg)
        self._refresh_all()

    def _on_ram_changed(self, value: int):
        self.set_ram_label.setText(f"RAM cấp phát: {value} GB")
        self._selected_instance()["ram_gb"] = value
        core.save_config(self.cfg)
        self._refresh_all()

    def _save_instance_perf(self):
        self._selected_instance()["java_path"] = self.java_edit.text().strip()
        core.save_config(self.cfg)
        self._refresh_all()

    def _browse_java(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn file Java", "", "Java Executable (javaw.exe java.exe);;All Files (*)")
        if file_path:
            self.java_edit.setText(file_path)
            self._save_instance_perf()

    def _reset_java_auto(self):
        self.java_edit.setText("")
        self._save_instance_perf()

    def _start_ms_login(self):
        client_id = self.ms_client_edit.text().strip()
        if not client_id:
            QMessageBox.information(
                self,
                "Cần Microsoft Client ID",
                "Để đăng nhập tài khoản Microsoft bản quyền, bạn cần nhập Azure App Client ID (miễn phí tại portal.azure.com).\nHoặc chuyển sang chế độ Offline để vào chơi ngay không cần tài khoản Microsoft.",
            )
            return
        redirect_uri = "https://login.live.com/oauth20_desktop.srf"
        try:
            url = core.mclib.microsoft_account.get_login_url(client_id, redirect_uri)
            webbrowser.open(url)
            QMessageBox.information(
                self,
                "Đăng nhập Microsoft",
                "Trình duyệt đã mở trang đăng nhập Microsoft. Sau khi đăng nhập thành công, hãy copy mã `code=...` trên thanh địa chỉ nếu cần hoàn tất xác thực.",
            )
        except Exception as exc:
            QMessageBox.warning(self, "Lỗi đăng nhập", str(exc))

    def _on_play(self):
        if self.worker and self.worker.isRunning():
            return
        sel = self._selected_instance()
        self.play_btn.setEnabled(False)
        self.play_btn.setText("ĐANG CHUẨN BỊ...")
        self.progress_bar.setValue(0)
        self.logs.clear()

        self.worker = LaunchWorker(self.cfg, sel)
        self.worker.status_changed.connect(self.status_label.setText)
        self.worker.progress_changed.connect(self._on_progress)
        self.worker.log_line.connect(self.logs.append)
        self.worker.finished_ok.connect(self._on_launch_done)
        self.worker.failed.connect(self._on_launch_fail)
        self.worker.start()

    def _on_progress(self, cur: int, mx: int):
        self.progress_bar.setMaximum(max(1, mx))
        self.progress_bar.setValue(min(cur, mx))

    def _on_launch_done(self):
        self.play_btn.setEnabled(True)
        self.play_btn.setText("CHƠI NGAY")
        self.status_label.setText("Đã đóng game. Sẵn sàng khởi chạy lại.")

    def _on_launch_fail(self, err: str):
        self.play_btn.setEnabled(True)
        self.play_btn.setText("CHƠI NGAY")
        self.status_label.setText("Lỗi khởi chạy — bấm 'Xem Log' để kiểm tra.")
        self.logs.append(f"[ERROR] {err}")
        QMessageBox.critical(self, "Không thể khởi chạy Minecraft", err)
