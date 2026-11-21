# Griductive Resources

Thư mục tài nguyên của dự án:

- `assets/`: Tài nguyên đồ họa / biểu tượng dùng chung (`icon.svg`, `lightning.svg`) được Frontend phục vụ trực tiếp qua `/assets/*`.
- `levels/`: Nơi lưu các màn chơi sinh từ UI theo định dạng `<type>_<seed>.json` (ví dụ `3x3_202611227.json`) qua nút **Save Level**, phục vụ chạy thực nghiệm trực tiếp không cần mở game:
  ```powershell
  uv run python backend/app/main.py --experiment
  ```
