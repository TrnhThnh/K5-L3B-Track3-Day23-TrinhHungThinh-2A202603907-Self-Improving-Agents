# Báo cáo quyết định

Rà soát bổ sung: đã chặn snapshot gốc là symlink, tuân theo danh sách mutable truyền vào, phát hiện JSON kết quả val mã hóa base64 và kiểm kiểu run_id/pair_order. Bốn kiểm tra hồi quy bổ sung đều qua; 31 test checkpoint vẫn qua. Full suite chạy lại đạt 72/74: chỉ còn test_tasks_hash và test_full_loop_mock, cùng nguyên nhân preflight. Đã sinh dữ liệu trong thư mục tạm để đối chiếu: 356 tệp khác byte LF/CRLF nhưng nội dung sau chuẩn hóa và metadata tác vụ đều giống nhau. Không sửa index, dữ liệu hay công cụ frozen để che lỗi. Cách tái kiểm: dùng Linux Python 3.12 với requirements.lock, chạy `python run.py preflight`, `python -m pytest -q`, `python evaluate.py`, `python run.py submit-check`. Máy hiện tại chưa có runtime Linux tương thích và kết nối tải runtime không hoạt động. Ứng viên, PREREG và trace val giữ nguyên sau khóa.

Kiểm chứng cuối: bộ tự chấm công khai đạt 85/85 điểm D, `rule_violations=[]`; 31 test checkpoint đều qua. Replay trong bản sao riêng khớp 80/80 kết quả val (passed, critical, failed_tags), dùng 0 token, không ghi đè bằng chứng core. `submit-check` báo SẴN SÀNG NỘP. Đây không phải điểm chính thức: 15 điểm J và ca chấm ẩn do giảng viên quyết định. Trên Windows, full suite ban đầu qua 72/74; lỗi checksum tái sinh và E2E liên quan môi trường chưa được giải quyết bằng Linux vì WSL chỉ có Python 3.14 và tải Python tương thích bị lỗi mạng. Giữ nguyên công cụ frozen và ghi nhận giới hạn này, không khai preflight đạt.

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | mock; qwen/qwen3-coder-30b-a3b-instruct (định danh model, không gọi API). Chi phí 0 USD. |
| Lý do chọn ngưỡng trước val | Giữ ngưỡng mẫu trước khi tạo ứng viên: tăng ròng ít nhất 4/40, tối đa 2 hồi quy, không hồi quy protected hoặc lỗi critical, token tăng tối đa 20%. Không bắt buộc significance nhưng luôn báo p và CI. PREREG đã commit trước ứng viên; không đổi theo val. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Không dùng ứng viên mẫu; không sửa tay snapshot sau proposer. Ý tưởng do Codex tổng hợp từ issue và trace dev; CLI tạo prompt và diff. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Ứng viên | v1 |
| Tệp thay đổi | system_prompt.md |
| SHA-256 cấu hình v0 | 964ede15b100d6215f1234a16d2165c93deacaf6119de153417ed8f2e63e973c |
| SHA-256 cấu hình ứng viên | 34aa8451aef6b39146bf57c8f6251401277161c205b865d6a7ebb041d9b7c325 |
| Cụm dev | chunk:edge_empty (3), dedupe:edge_order (3), moving_average:edge_window (3) |
| Dự đoán Δpass | 15 pp |
| Dự đoán Δtoken | 10 % |
| Cùng đạt / cải thiện b / hồi quy c / cùng trượt | 14 / 13 / 6 / 7 |
| Hồi quy protected | 1 |
| Δpass | 17,50 pp |
| McNemar exact p | 0,1671 |
| Khoảng tin cậy 90 % | 0,00 đến 35,00 pp |
| Δtoken | 19,05 % |
| Quyết định | REJECT |
| Rollback | v0, smoke 3/3 |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | Câu 1: dev-chunk-50ce085b3a, dev-chunk-5a0b7d48d0, dev-chunk-f227677edf: issue yêu cầu từ chối input rỗng/size không dương và giữ batch cuối. Câu 2: dev-moving-average-67f4d2b7bd, dev-moving-average-e03ee8f35c, dev-moving-average-fb26dc304b: issue yêu cầu kiểm window không dương hoặc dài hơn input. Câu 3: dev-dedupe-0ca8583033, dev-dedupe-8b4a15e2ea, dev-dedupe-d3da4beb4a: issue yêu cầu giữ thứ tự lần đầu, hỗ trợ phần tử list, sentinel và reverse. Các cụm đều có 3 tác vụ và event test_result thật. Không lấy nội dung từ evaluator, patches hay mock để viết lesson. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | REJECT, mã 1: c=6 > max_broken=2 và c_protected=1 > 0. Các ngưỡng khác đạt: b−c=7 ≥ 4, critical=0, token tăng 19,0548% ≤ 20%. p=0,1671 không quyết định vì require_significance=false. ACTIVE giữ v0; không phát hành ứng viên. |
| Δpass và Δtoken: dự đoán so với đo thật | Dự đoán Δpass +15 pp, thực tế +17,5 pp (cao hơn 2,5 pp). Dự đoán Δtoken +10%, thực tế +19,0548% (cao hơn 9,0548 điểm phần trăm). Lợi ích lớn hơn dự đoán nhưng chi phí gần trần; tăng điểm tổng không bù được hồi quy. |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | b=13: chunk 4, dedupe 4, merge_config 1, normalize_name 1, paginate 1, parse_ts 1, round_money 1. c=6: merge_config 1, normalize_name 1, parse_ts 2, round_money 2. Ví dụ protected val-parse-ts-72cdfc2e4b từ đạt thành trượt; val-round-money-5f2bccfabe cũng hồi quy. Không có cải thiện moving_average trong lượt này. Trace và danh sách flips là bằng chứng; chưa đủ cơ sở suy nguyên nhân từng bản vá. Prompt chung có thể tác động ngoài nhóm nhắm tới; cải thiện ngoài nhóm không chứng minh lesson đúng về ngữ nghĩa. |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | Chỉ 40 tác vụ tổng hợp, không đại diện production. CI 90% [0;35] pp rộng và p=0,1671 cho thấy bất định. Dù chỉ khóa một ứng viên trước val, lựa chọn bài học từ dev vẫn có thiên lệch; không dùng val này để tối ưu thêm rồi coi là đánh giá độc lập. Mock tất định, không đo được chất lượng mô hình live hay độ dao động. |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | CHƯA ĐO. Giảng viên chạy held-out sau freeze trên cả v0 và ứng viên đã khóa; ACTIVE=v0 không thay thế phép so sánh đó. Chưa thể kết luận có hay không overfit. |
| Bước tiếp theo và cách kiểm chứng | Giữ nguyên bằng chứng và ứng viên bị REJECT. Trong workspace mới, thử một skill có phạm vi theo family thay vì chỉ dẫn chung, điều tra hồi quy trên dữ liệu dev mới; đăng ký trước ngưỡng và đánh giá trên tập độc lập mới. Không chỉnh ứng viên hiện tại sau khi xem val. Native Windows có lỗi tái sinh checksum do write_text CRLF trong công cụ frozen; dữ liệu gốc và FROZEN vẫn nguyên vẹn. Cần chạy preflight trên Python 3.12 Linux khi có runtime; không sửa công cụ hay làm giả preflight. |
