# Poster A2 — AKLO

**Định lý không bảo đảm cho hiệu năng thực tế**

Poster phê bình lý thuyết AKLO, dựng từ theme Gemini gốc nhưng đổi sang
**A2 dọc (42 × 59,4 cm)** và **hai cột** theo yêu cầu của môn học.

## Tệp

| Tệp | Vai trò |
| --- | --- |
| `poster.tex` | Nguồn LaTeX có thể sửa (bản chính) |
| `poster.pdf` | Bản in A2, một trang |
| `A2_poster.pptx` | Một slide A2 dọc, xuất từ `poster.pdf` để nộp Moodle |
| `make_assets.py` | Cắt hình, tạo mã QR W&B vào `figures/` |
| `make_pptx.py` | Kết xuất PDF 300 dpi và đóng gói thành PPTX |
| `build.ps1` | Dựng lại toàn bộ trên Windows |

## Dựng lại

```powershell
cd poster
.\build.ps1
```

Yêu cầu: LuaLaTeX (MiKTeX/TeX Live), Python 3 với `qrcode[pil]`, `python-pptx`,
`PyMuPDF`, và font **Lato** (đã cài trên máy này). Nếu dựng ở máy khác, cài
Lato trước hoặc đổi `\setsansfont` trong `poster.tex`.

## Mã QR

Các hình và mục “Hai hướng đi” không gắn QR riêng; caption/ý chỉ ghi run ID.
Mỗi run chỉ có **một QR duy nhất**; trên poster bảng QR chỉ hiện ID, không hiện
chú thích. Tám QR nằm trên một hàng ngang ở cuối cột trái, cùng kích thước 2 cm
và cách đều nhau:

| Run / link | Dùng cho |
| --- | --- |
| `cok296ig` | Hình 1 · Điểm mạnh 1–2 · Hướng đi 1 — E9 surrogate |
| `u92p6g1a` | Hình 2 — E9 confidence |
| `8ck1efqk` | Hình 3–4 · Hướng đi 2 — E10 factorial |
| `iusep3fa` | Hướng đi 2 — E10 horizon |
| `buac3l5g` | Điểm mạnh 3 — E11 cover |
| `project` | W&B project `AI-Athena-Lab/AKLO-lifelong-online-learning` |
| `github` | GitHub repository `wyuquane/lifelong-online-learning` |
| `paper` | Paper DOI `10.1145/3563947` |

Base URL:
`https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/<run>`

## Ghi chú trình bày

- Header: tên bài báo ở dòng dưới tác giả; nhóm/lớp nằm cùng dòng tác giả.
- Không còn dải “Luận điểm” dưới header.
- Nội dung chính lấy nguyên văn từ `reports/critique/poster-noi-dung-a2.md`;
  để vừa A2, body dùng scale 0.62, hình được căn theo bề rộng cột.
- QR gộp thành bảng ở cuối cột trái; caption, “Ba điểm mạnh” và “Hai hướng đi”
  chỉ ghi run ID.
- Footer chỉ còn liên kết W&B công khai.
- Bảng τ ở mục 04 được căn giữa; giữ đủ các giá trị τ = 0, 10, 30, 70, 100.
- `A2_poster.pptx` là bản xuất một slide từ PDF (giữ đúng typography và hình).
  Muốn sửa chữ, sửa `poster.tex` rồi chạy lại `build.ps1`.
