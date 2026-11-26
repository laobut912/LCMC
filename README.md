# MCAT Launcher — Minecraft Launcher Riêng (Windows .exe)

Launcher Minecraft giao diện tối giản hiện đại (lấy cảm hứng từ phong cách thẻ tối sắc nét của Nostalgia), viết bằng **Python + PySide6 + minecraft-launcher-lib**, tự động đóng gói thành file **`MCATLauncher.exe`** qua **GitHub Actions** mà không cần cài Python trên máy.

## Tính năng chính
- **Giao diện tối giản gọn gàng:** 4 tab rõ ràng (`Trang chủ`, `Phiên bản`, `Mods`, `Cài đặt`), không cuộn dài.
- **Đa phiên bản & Loader:** Cài sẵn bản chơi **Cổ Chân Nhân · Fabric 1.20.1** và **Vanilla 1.21.1**, hỗ trợ tạo thêm bản chơi **Fabric / Forge / Vanilla** tách riêng thư mục.
- **Trình quản lý Mod tích hợp:** Tìm kiếm mod, **Bật/Tắt nhanh file `.jar`** (nhấp đúp hoặc bấm nút), thêm file `.jar`, mở thư mục `mods`.
- **Tài khoản Offline & Microsoft:** Nhập tên chơi Offline ngay lập tức, hoặc liên kết tài khoản Microsoft bản quyền.
- **Chỉnh RAM & Java:** Thanh trượt chỉnh RAM (2–16 GB), tự động nhận diện Java hoặc chọn file `javaw.exe` thủ công.

## Cách lấy file `MCATLauncher.exe` qua GitHub Actions (1 phút)
1. Tạo một repository mới trên [GitHub](https://github.com/new) (ví dụ đặt tên `MCAT-Launcher`).
2. Giải nén file `.zip` này (chỉ có **9 file**, hoàn toàn không bị giới hạn 100 file của GitHub), kéo-thả toàn bộ lên repo rồi bấm **Commit changes**.
   - *Lưu ý:* Nếu web ẩn thư mục `.github`, tạo tay file `.github/workflows/build-exe.yml` bằng cách copy nội dung file cùng tên trong gói tải về.
3. Mở tab **Actions** → chọn **Build MCAT Launcher (.exe)** → chờ khoảng 2–3 phút chuyển sang **dấu tích xanh**.
4. Cuộn xuống mục **Artifacts** → tải **`MCATLauncher-Windows-x64`**, giải nén lấy **`MCATLauncher.exe`** và bấm chạy ngay!
