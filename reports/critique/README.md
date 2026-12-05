# Giai đoạn 2 — Phê phán lý thuyết và kiểm chứng thực nghiệm

Thư mục này chứa kết quả của giai đoạn 2 cho bài báo *Lifelong Online Learning
from Accumulated Knowledge* (Shui et al., TKDD 2023).

## Tệp chính

| Tệp | Nội dung |
| --- | --- |
| [`phan-tich-va-phe-binh.md`](phan-tich-va-phe-binh.md) | Bài phân tích tiếng Việt đầy đủ: ba điểm mạnh, ba điểm yếu, ba hướng phát triển, thiết lập thực nghiệm và kết luận. Đây là nguồn cho poster. |
| [`poster-noi-dung-a2.md`](poster-noi-dung-a2.md) | Nội dung copy-paste và bố cục gợi ý cho poster A2 dọc, gồm caption, số liệu và QR W&B cho bốn hình. |
| [`results.md`](results.md) | Phụ lục số liệu: bảng tổng hợp theo bộ dữ liệu, chế độ meta loss, $\tau$, $R$; kèm tỉ lệ bao phủ của bound và AUC. |
| [`figures/`](figures/) | Hình sẵn sàng cho poster: `e9_scale_syn1.png`, `e9_confidence.png`, `e9_anatomy.png`, `e10_attribution.png`, `e10_tradeoff.png`, `e10_rsweep.png`; các bản tách rời `e10_shapley.png` và `e10_ablation.png` giữ làm phụ lục, cùng các hình E9/E10/E11 cũ. Nhãn hình đang ở tiếng Việt (các hình mới) hoặc tiếng Anh (các hình cũ); có thể đổi nhãn khi dựng poster. |
| `wandb_runs.json` | Mã run W&B của từng họ thực nghiệm, thư mục offline và số run tương ứng. Manifest chỉ chứa metadata; bản ghi chi tiết nằm trong `results/critique/`. |

## Ba điểm yếu và trạng thái chứng minh

| Mã | Điểm yếu | Thực nghiệm | Trạng thái |
| --- | --- | --- | --- |
| **Y1** | Định lý chặn $CE_t$, không chặn ACE; với meta loss bình phương bound bị vi phạm, với hinge bound đúng nhưng rỗng. Cấu trúc oracle là tổng, không phải min, nên không chứng minh được chuyển giao dương. | E9 | Đã chứng minh lý thuyết + thực nghiệm. **Chọn cho poster.** |
| **Y2** | Các giả thiết của định lý (chiếu $R$, $\eta_i=1/(i\lambda)$, meta loss bị chặn) không được thỏa mãn; khi thỏa mãn, ACE tăng 1,6–2,2 lần. Shapley cho thấy $\lambda$ và loss bị chặn là đắt nhất, còn lịch $\eta$ lại giúp. | E10 | Đã chứng minh lý thuyết + thực nghiệm. **Chọn cho poster.** |
| **Y3** | AKLOMS không nén được tri thức: tập phủ 95–98% ở vùng hiệu năng tốt; bound Hệ quả 1.2 lỏng hơn Định lý 1; tiêu chí phủ dựa trên dự báo không phủ được mất mát; chi phí kiểm tra làm chạy chậm hơn. | E11 | Đã chứng minh; mô tả trong README/bài chính, không lên poster. |

Theo quy định của đồ án, khi có nhiều hơn hai điểm yếu được chứng minh, poster
chọn hai điểm nổi bật nhất; điểm còn lại được mô tả trong README này và trong
bài chính. Nhóm chọn **Y1 + Y2** cho poster; Y3 vẫn là một điểm yếu đã được
chứng minh đầy đủ và có thể dùng làm hình phụ nếu còn chỗ.

## Ba điểm mạnh

1. **Khung hai bộ dự báo có hiệu quả thực tế.** Trên syn1, AKLO đạt ACE 12,29%
   so với ITOL 37,05%, TOL 23,86%, Unif_Sum 49,65% (Bảng 1 giai đoạn 1).
2. **Chịu được thứ tự nhiệm vụ đối kháng.** Trên syn2, TOL và Unif_Sum sụp
   đổ (37,82%/50,36%), AKLO giữ 10,72%; trên syn4, AKLO đạt 1,00%.
3. **Đơn giản, một lượt, có núm $\tau$.** $\tau=0$ trùng AKLO; quan hệ
   $\tau$–tập phủ–ACE được tái hiện nhất quán (E6/E7), dù vùng nén mạnh không
   tái hiện được (xem Y3).

## Ba hướng phát triển

1. **Từ Y1:** chứng minh bound cho đúng dự báo hỗn hợp (hoặc tối ưu trực tiếp
   dự báo hỗn hợp), thay vì chặn $CE_t$ rồi hy vọng nó nói về ACE.
2. **Từ Y2:** lịch anytime không cần $m_t$, $R$ thích nghi, và hàm mất mát bị
   chặn nhưng vẫn phân biệt được chuyên gia (truncated hinge/logistic).
3. **Từ Y3:** tập phủ trong không gian mất mát, cấu trúc dữ liệu lười cho kiểm
   tra phủ, và phân tích có tính đến restart.

## Cách chạy lại

```powershell
# Toàn bộ ma trận, chạy cục bộ (không upload trong lúc chạy)
powershell -ExecutionPolicy Bypass -File scripts/run_critique_all.ps1 -NoWandb

# Các hình poster (E9 confidence/anatomy, E10 factorial/R sweep)
powershell -ExecutionPolicy Bypass -File scripts/run_poster_experiments.ps1

# Từng họ
python scripts/run_critique.py e9 --datasets syn1,syn2,syn3,syn4 --seeds 0-9 --tasks 50 --meta-losses squared,hinge --bounds --no-wandb
python scripts/run_critique.py e9-confidence --datasets syn1,syn2 --seeds 0-9 --tasks 50 --meta-losses squared,hinge --no-wandb
python scripts/run_critique.py e10-factorial --datasets syn1 --seeds 0-9 --tasks 50 --no-wandb
python scripts/run_critique.py e10-rsweep --datasets syn1 --seeds 0-9 --tasks 50 --no-wandb
python scripts/run_critique.py e10-horizon --datasets syn1,syn3 --seeds 0-4 --tasks 50 --scales 0.25,0.5,1,2,4 --meta-losses squared,hinge --no-wandb
python scripts/run_critique.py e10-theorem --datasets syn1,syn3 --seeds 0-9 --tasks 50 --radii 1,2,5,10,25,45 --bounds --no-wandb
python scripts/run_critique.py e11 --datasets syn1,syn2 --seeds 0-4 --tasks 50 --taus 0,0.1,0.3,1,3,10,20,30,50,70,100 --restart-ablation --meta-losses squared,hinge --bounds --no-wandb
python scripts/run_critique.py e11 --datasets syn1,syn2 --seeds 0-4 --tasks 100 --taus 0,0.1,0.3,1,3,10,20,30,50,70,100 --timing --meta-losses hinge --no-wandb

# Bảng, hình và tracking offline
python scripts/make_critique_report.py
python scripts/log_critique_to_wandb.py
```

## Ghi chú về W&B

- Các run thực nghiệm chạy cục bộ (`--no-wandb`); sau đó
  `scripts/log_critique_to_wandb.py` mở **một run W&B offline cho mỗi họ thực
  nghiệm**, ghi bảng run-level và các scalar trung bình.
- Tám run tổng hợp đã được sync lên W&B; mã run, thư mục offline và URL nằm
  trong `wandb_runs.json`.
- E11 hiện dùng grid 11 mốc: `buac3l5g` (cover, 440 run) và `ixaxyrh8`
  (timing, 110 run); hai run cũ `chu349l1`, `69r36416` đã được tag
  `superseded`, `replaced`. Bản local 5 mốc cũ được archive tại
  `results/critique/_archive/20261203_e11_5tau/`.
- 16 run lịch sử (8 run E9 lẻ 200-task + 8 aggregate cũ) đã được sync và gắn
  tag `legacy`, `superseded`; danh sách nằm trong `wandb_legacy_runs.json`.
  Run `ycia1fd0` bị lỗi transaction log đã được thay bằng `5v3a7zdi` và
  thư mục local lỗi đã được xóa.
- Thư mục `wandb/offline-run-*` vẫn giữ bản gốc sau khi sync.
- Các thay đổi giai đoạn 2 nằm trên branch `empirical-demonstration`; commit
  và merge vào default branch trước khi nộp.
