# Bonus S1, S2, S5, S6

Các phép đo chạy offline bằng mock trong `.work/bonus/`, không ghi vào ledger hoặc trace core. `results/bonus/core_integrity.json` đối chiếu hash core trước/sau. Bốn mục tương ứng tối đa 10 điểm bonus theo rubric, chưa phải điểm chính thức. Không thực hiện S3/S4 vì đã đủ trần bonus và không cần gọi dịch vụ trả phí.

| Phần | Kết quả đo | Bằng chứng |
|---|---|---|
| S1, 3 điểm | Memory TTL 86400 giây, lọc theo family. Với paginate, trước TTL đạt 2/6 drift, sau TTL đạt 3/6; `drift-paginate-031bd33a6d` chuyển trượt thành đạt. | `results/s1_memory.json`, hai trace và snapshot `results/bonus/s1_configs_paginate/` |
| S2, 3 điểm | Năm ứng viên đạt 24, 25, 27, 30, 27/40. Quy tắc chọn chốt trước đo: điểm val cao nhất, hòa chọn index nhỏ nhất. Ứng viên 4 đạt 13/20 trên val_b, giảm từ 75% val xuống 65%. | `results/s2_search.json`, plan, snapshots, trace, ledger/cache riêng |
| S5, 2 điểm | Docker và subprocess cùng passed=true, timed_out=false, error=false, match=true. Chạy compose frozen, tắt mạng, không mount checkout/key vào sandbox. Đã chạy down. | `results/s5_sandbox.json` |
| S6, 2 điểm | Ba lượt 30/40, workspace và cache riêng; pass@3=pass^3=75%. Chuỗi minh họa cảnh báo tuần 3 và 4. | `results/s6_reliability.json`, trace và ledger/cache riêng |

Mô phỏng S2: 5000 lần, seed 2311, năm ứng viên có tỷ lệ thật 60%, điểm thắng trung bình 69,013%. Chênh lệch val/val_b trong một lượt không tự chứng minh độ lớn thiên lệch của quần thể. Ba lượt mock giống nhau không chứng minh độ ổn định của model live. Chuỗi drift theo tuần chỉ là minh họa từ công cụ cấp sẵn.

S1 có một pilot theo family chunk: trước/sau cùng 3/6, không có flip. Bằng chứng pilot được giữ trong `results/bonus/s1_chunk_pilot*` và ledger/cache `s1_*`. Sau đó đo một thí nghiệm paginate riêng để minh họa memory quá chung gây hại. Đây là thí nghiệm khám phá, không là ước lượng xác nhận độc lập. Memory làm đổi cả cấu hình hash của mock, nên không thể quy hoàn toàn flip cho ngữ nghĩa bài học. Thời gian trước/sau TTL là đồng hồ thí nghiệm cố định, không phải timestamp wall-clock chạy test.

Để tái lập S1/S2/S6, dùng checkout mới, Python 3.11–3.13 và requirements.lock, rồi chạy `python submission/bonus/run_bonus.py`. Script từ chối ghi đè workspace đã tồn tại. Mặc định tái lập S1 paginate; pilot chunk có thể chạy riêng bằng `python -c "from submission.bonus.run_bonus import ttl_job; ttl_job('chunk')"` trong một bản sao khác. Không chạy lệnh bonus trực tiếp vào ledger core.

Để tái lập S5, trong bản sao riêng chạy `python run.py sandbox-docker --input tests/fixtures/sandbox_input.json`, sau đó `python run.py down`. Giữ nguyên compose frozen. Script S1/S2/S6 không tự yêu cầu quyền Docker.

AI: Codex viết runner, tổng hợp ý tưởng từ issue dev và phân tích trace. Theo hướng dẫn S1 trong STRETCH, có đọc cơ chế mock sau khi core đã freeze; không dùng việc đó để sửa ứng viên core hoặc ngưỡng. Các lesson S2 dựa trên chunk, moving_average và dedupe trong dev; memory quá chung của S1 được cố ý dùng làm đối chứng gây hại, không nộp làm ứng viên core. Mọi kết quả trong JSON do runner hoặc CLI tạo, không điền điểm đo bằng tay.
