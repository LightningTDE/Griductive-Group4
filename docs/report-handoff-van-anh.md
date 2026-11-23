# Bàn giao phần Hoàng Vân Anh — hạn report 26/11/2026

## Trạng thái

Phần được phân công `4.4 Deductive Logic Agent (1) + 4.5 Experiments` đã đủ điều kiện đánh dấu **100% về triển khai và bằng chứng**:

- Logic Agent: phân loại `CRIMINAL`, `INNOCENT`, `UNKNOWN`, `INCONSISTENT` bằng SAT refutation.
- Move validation: phân biệt `ACCEPTED`, `NOT_PROVABLE`, `CONTRADICTED`, `INCONSISTENT`.
- Hint: chọn target theo row-major và tìm tập clue hỗ trợ tối giản theo phép xóa.
- Experiments: 10 fixed puzzle từ 3×3 đến 5×5, 3 edge case, warm-up + 3 measured runs, raw CSV, summary, traces, charts và environment metadata.
- Kết quả cuối được tái tạo sau khi PR #6–#8 đã merge, từ working tree sạch.

## File gửi cho người tổng hợp report

1. `docs/report-agent-experiments.md`: nội dung chính cần đưa vào PDF.
2. `docs/experiments/benchmark-results.md`: bảng kết quả sinh tự động.
3. `docs/experiments/chart-scaling-clauses-sat.svg`: biểu đồ clauses và SAT calls.
4. `docs/experiments/chart-runtime-breakdown.svg`: biểu đồ runtime Audit/Deduction.
5. `docs/experiments/deduction-trace-{3x3,4x4,5x5}.json`: phụ lục trace.
6. `docs/experiments/environment.json`: provenance của lần đo cuối.

## Việc Vân Anh cần tự xem trước 26/11

- Đọc lại toàn bộ `report-agent-experiments.md`; xác nhận bạn có thể giải thích từng công thức và bảng.
- Kiểm tra hai SVG hiển thị đúng sau khi chèn vào trình soạn report/PDF.
- Gửi nguyên bảng và nhận xét cho Đào Minh Hương; không chép số runtime từ bản cũ.
- Cập nhật tab `Hoạt động` với PR và tab `AI Log` ở mức trung thực, ngắn gọn theo yêu cầu của đề.
- Thống nhất với nhóm trưởng tỷ lệ hoàn thành cá nhân; không tự ý điền phần trăm của thành viên khác.

## Sáu câu cần trả lời được khi vấn đáp

1. Tại sao một model SAT không đủ để kết luận verdict, và vì sao cần hai truy vấn bác bỏ?
2. `UNKNOWN`, `NOT_PROVABLE` và `CONTRADICTED` khác nhau thế nào?
3. Vì sao Hint không đọc hidden solution và deletion-based MUS hoạt động ra sao?
4. Vì sao thực nghiệm cần fixed puzzle set, warm-up, repeated runs và median?
5. Vì sao puzzle có nhiều clauses hơn vẫn có thể giải nhanh hơn?
6. Ba hạn chế chính của dataset và cardinality encoding hiện tại là gì?

## Phần còn lại của nhóm, không phải blocker của 4.4(1)/4.5

- Ghép các phần 4.1–4.5 thành report chung và xuất PDF trước 26/11.
- Bổ sung phân công, completion percentage, references và AI appendix cho toàn nhóm.
- Hoàn thiện/kiểm tra video, quyền Google Drive và link trong report.
- Chạy fresh-machine check, tạo archive đúng tên MSSV và freeze bản nộp cuối.
