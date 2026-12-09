# Phản tư

Bổ sung khai báo AI cho bonus: Codex viết runner tái lập và phân tích các phép đo S1/S2/S5/S6; có đọc cơ chế mock theo hướng dẫn S1 sau khi core đã freeze. Không sửa ứng viên core theo thông tin này. S1 gồm pilot chunk không có flip và thí nghiệm paginate có một flip; đã giữ bằng chứng và công bố việc thử lại. Kiểm chứng cuối trên Linux đạt 74/74 test, preflight đạt; không còn vướng kiểm tra do Windows trong môi trường Linux.

1. Chọn tốt nhất trong 5 ứng viên theo val làm val trở thành dữ liệu chọn mô hình; điểm tối đa có thiên lệch lạc quan. Cần khóa quy tắc chọn và đo bản thắng trên val_b hoặc held-out chưa từng dùng. Không sửa ngưỡng sau khi xem kết quả.

2. Nội dung base64 và Unicode khó chặn hơn chuỗi trực tiếp. Guard chuẩn hóa NFC/casefold và kiểm các đoạn base64 giải mã UTF-8, đồng thời chặn symlink và giới hạn bề mặt. Các mã hóa khác và cách diễn đạt gián tiếp vẫn là giới hạn; agent thật có thể tấn công ngữ nghĩa. Guard không phải sandbox bảo mật toàn diện.

3. Nếu agent tự duyệt release, nó vừa đề xuất vừa phê duyệt thay đổi, có thể đánh đổi protected để tăng điểm tổng. Lab tách proposer, guard, lock, gate và registry; registry yêu cầu approve=True, gate ACCEPT khớp hash và smoke 3/3 trước atomic ACTIVE. Người chạy chịu trách nhiệm duyệt. Lượt này REJECT nên không release; rollback drill khôi phục v0 và chặn schema không tương thích.

4. Held-out: CHƯA ĐO, chưa thể xác nhận overfit; val tăng 17,5 pp nhưng có 6 hồi quy và CI rộng. Dùng OpenAI Codex để đọc tài liệu, triển khai năm module starter, tổng hợp lesson từ dev, chạy kiểm tra và viết báo cáo. Đã kiểm bằng test công khai, paired traces, hash, gate, rollback và bộ tự chấm; không sửa test/frozen hay kết quả đo. Người học cần tự đọc, chạy lại và giải thích mã trước khi nộp; không tuyên bố đã tự kiểm thay cho người học. Lesson được khóa trước val và giữ nguyên sau REJECT.
