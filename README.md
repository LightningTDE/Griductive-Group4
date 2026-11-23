<h1 style="text-align:center;">Griductive Solver</h1>

<p style="text-align:center;">
  <strong>Trò chơi suy luận logic trên lưới với Python 3 (DPLL SAT) &amp; TypeScript (Next.js)</strong>
</p>

<p style="text-align:center;">
  <img alt="python" src="https://img.shields.io/badge/Python-3.14%2B-ff3f3f?logo=python&labelColor=1e1e1e" />
  <img alt="typescript" src="https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white" />
  <img alt="nextjs" src="https://img.shields.io/badge/Next.js-000000?logo=nextdotjs&logoColor=white" />
  <img alt="fastapi" src="https://img.shields.io/badge/FastAPI-009485.svg?logo=fastapi&logoColor=white" />
  <img alt="uv" src="https://img.shields.io/badge/uv-261230.svg?logo=uv&logoColor=%23de5fe9" />
  <img alt="powershell" src="https://custom-icon-badges.demolab.com/badge/PowerShell-5391FE?logo=powershell-white&logoColor=fff" />
</p>

---

## 📖 Giới thiệu

* **Dự án:** Griductive Unbound (Mã dự án: `Griductive-Group4`)
* **Môn học:** Cơ sở Trí tuệ Nhân tạo (CSAI)
* **Nhóm thực hiện:** Nhóm 4 - 25TNT1

Dự án xây dựng trò chơi suy luận logic trên lưới **Griductive** theo kiến trúc Web hiện đại kết hợp **Frontend TypeScript (Next.js)** và **Backend Python (FastAPI)**, 
tích hợp hệ thống mã hóa ràng buộc **CNF**, bộ giải **DPLL SAT**, kiểm chứng nước đi không đoán mò, sinh gợi ý tập manh mối tối thiểu, 
kiểm toán nghiệm duy nhất và chạy thực nghiệm hàng loạt theo quy tắc cô lập thông tin.

* Kiến trúc tổng thể & đặc tả module: [`architecture_overview.md`](architecture_overview.md)
* Chi tiết hợp đồng API & khung Backend: [`backend/README.md`](backend/README.md)

---

## Hướng dẫn cài đặt

### 1. Yêu cầu hệ thống
- **Hệ điều hành**: Windows 10/11, macOS hoặc Linux.
- **Python**: Phiên bản $\ge 3.14$ (Khuyên dùng công cụ quản lý môi trường `uv`).
- **Node.js**: Phiên bản $\ge 22$ (Khuyên dùng Node.js $\ge 24.x$, kèm `npm`).

### 2. Cài đặt tự động

#### Trên hệ điều hành Windows:
Thực hiện **một trong hai cách**:
- **Cách A**: Nhấp đúp chuột trực tiếp vào file [`start.bat`](start.bat).
- **Cách B**: Mở PowerShell tại thư mục dự án và gõ lệnh:
  ```powershell
  .\start.ps1
  # Tùy chọn chạy bản production hoặc đổi cổng:
  # .\start.ps1 -Prod -BackendPort 8000 -FrontendPort 3000
  ```

#### Trên hệ điều hành Linux / Ubuntu / macOS:
Mở Terminal tại thư mục dự án và chạy:
```bash
chmod +x start.sh && ./start.sh
# Tùy chọn chạy bản production hoặc đổi cổng:
# ./start.sh --prod --backend-port=8000 --frontend-port=3000
```

> [!TIP]
> **Kịch bản tự động (`start.ps1` trên Windows hoặc `start.sh` trên Linux/macOS) sẽ thực hiện trọn gói:**
> 1. Kiểm tra môi trường `uv` (Python $\ge 3.14$) và `npm` (Node.js).
> 2. Tự động đồng bộ thư viện Python (`uv sync`) vào `.venv` và cài đặt thư viện Frontend (`npm --prefix frontend install`) vào `frontend/node_modules`.
> 3. Khởi động Backend Python FastAPI tại cổng `8000`.
> 4. Chạy Health Check tới `/api/health` để xác nhận Backend sẵn sàng.
> 5. Khởi động Frontend Next.js tại cổng `3000` và kết nối tự động tới Backend qua `NEXT_PUBLIC_API_BASE_URL`.
> 6. Khi muốn dừng, chỉ cần nhấn tổ hợp phím **`Ctrl + C`**, kịch bản sẽ tự động tắt an toàn cả 2 dịch vụ.

### 3. Cài đặt thủ công

#### Bước 3.1: Cài đặt thư viện Python & Frontend
```bash
# Đồng bộ môi trường Python bằng uv (bao gồm FastAPI, Uvicorn, Pydantic, Pytest)
uv sync

# Cài đặt gói phụ thuộc cho Frontend TypeScript (Next.js)
npm --prefix frontend install
```

#### Bước 3.2: Khởi động Backend Python (Cổng 8000)
Mở một cửa sổ Terminal mới tại thư mục gốc dự án:
```bash
uv run python backend/app/main.py --host 127.0.0.1 --port 8000
```

*(Ngoài ra, có thể chạy chế độ đánh giá thực nghiệm hàng loạt qua CLI:)*
```bash
uv run python backend/app/main.py --experiment --levels-dir resources/levels
```

#### Bước 3.3: Khởi động Frontend TypeScript (Cổng 3000)
Mở một cửa sổ Terminal thứ hai tại thư mục gốc dự án:
```bash
# Chế độ phát triển (dev):
npm --prefix frontend run dev

# Hoặc build và chạy bản production:
# npm --prefix frontend run build
# npm --prefix frontend run start
```

### 4. Địa Chỉ Truy Cập Hệ Thống

| Dịch vụ                         | Địa chỉ URL                                                          | Chức năng                                                                                              |
|:--------------------------------|:---------------------------------------------------------------------|:-------------------------------------------------------------------------------------------------------|
| **Trò chơi Web (Frontend)**     | [http://localhost:3000](http://localhost:3000)                       | Giao diện chơi Griductive tương tác, tự sinh màn theo seed và bảng thống kê Python DPLL Solver         |
| **Tài liệu API Swagger**        | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)             | Tài liệu trực quan thử nghiệm 9 REST API (`/register`, `/verdict`, `/hint`, `/auto-step`, `/audit`, …) |
| **Kiểm tra trạng thái Backend** | [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health) | Health check dịch vụ backend (`{"status": "ok", ...}`)                                                 |
