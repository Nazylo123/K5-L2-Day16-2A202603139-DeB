# Day 16 · Đề B · Tìm tình huống hiếm từ mô tả

Biến mô tả tình huống thành tiêu chí để kiểm từng kết quả tìm kiếm. So sánh hai cách tìm trên cùng kho. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề B. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Viết tình huống trong `protocol.scenario` và cách xác nhận một kết quả đúng trong `protocol.verification_rule`. Chọn `image` hoặc `clip` cho `evaluation_unit`. Dùng clip nếu tiêu chí đòi bằng chứng theo thời gian.
- Điền `evidence/selected.csv` với `method=baseline` cho cách tìm đơn giản và `method=proposed` cho cách của nhóm. Dùng cùng kho và cùng `K` (số kết quả cần kiểm mỗi cách). Đánh `rank` từ 1 đến `K` cho mỗi cách.
- Kiểm thủ công từng kết quả. Điền `verified=true` nếu đúng tình huống và `false` nếu đã kiểm và kết quả sai. Một mẫu xuất hiện ở cả hai danh sách dùng cùng kết quả xác minh.
- Tính **precision@K = số kết quả đúng trong K kết quả đầu ÷ K**. Ghi tử số, mẫu số, số nhóm cảnh và một ví dụ sai. Nếu chưa xác minh đủ K, nộp các dòng đã kiểm và ghi rõ phần còn thiếu.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "B",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "clip",
    "baseline": {
      "name": "Lọc theo metadata",
      "seed": null
    },
    "proposed": {
      "name": "Tìm theo mô tả",
      "seed": null
    },
    "split_rule": "Chốt kho clip trước khi tìm.",
    "verification_rule": "Xem từng clip và xác minh người đi bộ di chuyển từ bên này sang bên kia đường.",
    "k": 2,
    "scenario": "Một người đi bộ băng qua đường."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
clip-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference
baseline,1,clip-02,false,README.md
baseline,2,clip-03,true,README.md
proposed,1,clip-01,true,README.md
proposed,2,clip-03,true,README.md
```

Kết quả ví dụ: precision@2 của đối chứng là **1/2 (50%)** và của cách nhóm đề xuất là **2/2 (100%)**.

## Khung báo cáo nộp bài

Điền nội dung thật dưới từng mục sau.

### Vấn đề và nghiên cứu

Tìm ảnh có ít nhất ba người, tính cả tài xế, trên cùng một xe máy hai bánh. Giả thuyết: xếp hạng theo số người được ghép với cùng một xe sẽ đưa nhiều ảnh đúng tình huống vào top 20 hơn so với chỉ xếp theo độ tin cậy phát hiện xe máy. [Tài liệu YOLO26 của Ultralytics](https://docs.ultralytics.com/models/yolo26/) mô tả mô hình phát hiện đối tượng dùng để lấy khung người và xe máy; việc ghép người với xe là quy tắc riêng của thử nghiệm.

### Dữ liệu và quyền sử dụng

Kho ứng viên gồm 78 ảnh gốc từ `Raw_Dataset/test` của [Dhaka Traffic v1](https://data.mendeley.com/datasets/ycv2mbph4b/1), DOI `10.17632/ycv2mbph4b.1`, giấy phép CC BY-NC 4.0 theo trang công bố. Hai cách dùng cùng kho; không dùng nhãn COCO nguồn để xếp hạng. `data_manifest.csv` lưu nguồn và SHA-256 từng ảnh. Chưa xác định được mã nhóm cảnh từ dữ liệu hiện có. Đây là kho chuyên về tình huống giao thông, không đại diện cho tần suất ngoài đường.

### Cài đặt và chạy lại

Chạy cục bộ bằng Python 3.12.16, Ultralytics 8.4.215, PyTorch 2.5.1+cu124, YOLO26n trên RTX 3050 Ti. Cả hai cách dùng cùng lần dự đoán (`conf=0.25`, `imgsz=640`). Baseline xếp theo độ tin cậy cao nhất của khung xe máy. Cách đề xuất ghép người vào xe theo vị trí tương đối của các khung, mỗi người được ghép tối đa một xe, rồi xếp theo số người lớn nhất trên một xe. Nếu bằng điểm, xếp theo tên ảnh gốc.

```bash
wsl.exe -d Ubuntu -- /mnt/d/YOLO-local/.venv/bin/python -B /mnt/d/Lab_AI/K5-L2-Day16-2A202603139-DeB/B/retrieve.py --source /mnt/d/Lab_AI/Day16-B-Dhaka-Traffic-v1.zip --weights /mnt/d/YOLO-local/YOLO26/yolo26n.pt --output /mnt/d/Lab_AI/Day16-B-Dhaka-Run/rerun --device 0
```

Dùng thư mục đầu ra mới cho mỗi lần chạy. Kết quả đã lưu: [hai danh sách xếp hạng](evidence/ranked.csv), [cấu hình](evidence/protocol.json) và [thông tin lần chạy](evidence/run.json).

### Đối chứng và kết quả

| Cách tìm | Ảnh đúng / đã kiểm | Precision@20 |
| --- | ---: | ---: |
| Đối chứng: độ tin cậy phát hiện xe máy | 15/20 | 75% |
| Đề xuất: số người được ghép với cùng một xe | 10/20 | 50% |

Hai danh sách trùng 8 ảnh. Trong 32 ảnh riêng đã kiểm, 19 ảnh đúng và 13 ảnh không đúng tình huống. Trên kho này, cách đề xuất thấp hơn đối chứng 25 điểm phần trăm. Chưa xác định được số nhóm cảnh; cả 32 ảnh đã kiểm có mã cảnh `unknown`. Xem [kết quả theo từng hạng](evidence/selected.csv), [phiếu kiểm](evidence/day16_review.csv) và [bảng đối chiếu mã ảnh](evidence/review_mapping.csv).

### Phân tích lỗi và bước tiếp theo

Mẫu `R11` đứng hạng 5 trong [danh sách đề xuất](evidence/ranked.csv). Cách đề xuất ước lượng 4 người trên cùng một xe máy, nhưng ảnh chỉ cho thấy hai người trên chiếc xe máy bên trái; người điều khiển xích lô ở tiền cảnh không ngồi trên xe máy. Vì vậy, mẫu này được đánh dấu không đúng tình huống trong [phiếu kiểm](evidence/day16_review.csv). Một khả năng là do xích lô nằm gần xe máy trong khung hình, quy tắc ghép theo vị trí đã tính nhầm người trên xích lô. Cần đối chiếu từng khung dự đoán với ảnh gốc để xác nhận thuật toán đã ghép nhầm ai.

### Demo và đóng góp

- Nguyễn Văn Hòa (2A202603139, trưởng nhóm): Điều phối bài lab, chốt tiêu chí, kiểm 32 ảnh, xuất phiếu kiểm và góp ý phân tích ca R11.
- Cù Việt Đức (2A202603042): Tìm bộ dữ liệu Dhaka Traffic.
- Nguyễn Hán Trường Giang (2A202603112): Được phân công đối chiếu phiếu kiểm với bảng kết quả của hai cách tìm.
- Bùi Lê Đình Văn (2A202603124): Được phân công rà soát ca R11 và xem thêm các ảnh tìm sai của cách đề xuất.

Demo:
