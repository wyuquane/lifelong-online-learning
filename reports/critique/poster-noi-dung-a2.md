## 1. Nội dung

### Header

**Định lý không bảo đảm cho hiệu năng thực tế**

11 · Lê Huy Hoàng - Đỗ Lê Phong Phú · 24TNT 

### ĐỊNH LÝ 1

**Định lý 1 (Accumulating Error Bound For the Task t).** Giả sử ||w|| ≤ R, α₁ = 1, 0 ≤ α_(i+1) ≤ α_i ≤ 1; ℓ(t,·) lồi, K-Lipschitz; e(t,·) lồi và bị chặn trong [0,1]. Đặt

$$
\lambda=\frac{K}{R}\sqrt{\frac{\log m_t+1}{m_t}},\qquad
\eta_i=\frac{1}{i\lambda},\qquad
\epsilon_i=\sqrt{\frac{\log(t-1)}{2\sum_{i=1}^{m_t}\alpha_i}}.
$$

Với

$$
CE_t=\sum_{i=1}^{m_t}\big[\alpha_i e_{t,i}(k_t)+(1-\alpha_i)\ell_{t,i}(f_t)\big],
$$

ta có

$$
\begin{aligned}
CE_t \le {}& \sum_{i=1}^{m_t}\alpha_i e_{t,i}(f^\star)
+\sum_{i=1}^{m_t}(1-\alpha_i)\ell_{t,i}(w^\star) \\
&+\sqrt{2\log(t-1)\sum_{i=1}^{m_t}\alpha_i}
+\sum_{i=1}^{m_t}(1-\alpha_i)KR\sqrt{\frac{\log(m_t)+1}{m_t}},
\end{aligned}
$$

trong đó w* = argmin_(||w|| ≤ R) Σ_i ℓ(t,i)(w), f* = argmin_(f ∈ {f₁,...,f_(t−1)}) Σ_i e(t,i)(f).

### HẠN CHẾ 1 — Định lý chặn sai đại lượng

**Định lý không chặn được ACE:** Chuỗi bất đẳng thức "CE_t → C_t (committee loss) → D_t (deployed loss) → ACE" không hoàn chỉnh vì không có bất đẳng thức giữa CE_t với C_t; chỉ D_t ≤ C_t (Jensen) và ACE ≤ D_t là có cơ sở. Không có chứng minh nào cho rằng ACE ≤ CE_t. Bound còn là tổng hai oracle nên định lý không chứng minh tri thức từ tác vụ cũ có ích. Về mặt lý thuyết, định lý không sai nhưng định lý không áp dụng được vào thuật toán hoặc không có ý nghĩa.

**Chỗ đứt gãy.** Bước e² ≤ e chỉ đúng khi 0 ≤ e ≤ 1. Mục 6 dùng squared loss cho meta-predictor nên e > 1 ở 94,8% mẫu, khi đó, bound nhỏ hơn CE_t ở 94,9% nhiệm vụ syn1. Với hinge loss, bound lớn hơn CE_t ở 100% nhiệm vụ syn1 nhưng bound không có ý nghĩa vì bound lớn gấp 106,6 lần ACE và bằng 18,1 lần bound tầm thường.

**Hình 1** Trên syn1, với squared loss cho meta-predictor: ACE 23,4% (0,234); CE_t 2.565; bound 2.382; bound/ACE = 10.172×; bound chỉ chặn CE_t ở 5,1% nhiệm vụ. Với Hinge loss cho meta-predictor: ACE 17,1% (0,171); CE_t 8,58; bound 18,06; bound/ACE = 106,6×; bound chặn CE_t ở 100% nhiệm vụ nhưng không có ý nghĩa. (`cok296ig`)

**Nghịch lý tự tin.** Trên syn1, ta chia các mẫu thành 10 decile theo |k_t| (độ tự tin của meta-predictor). Từ bin 1 (độ tự tin thấp nhất) đến bin 10 (độ tự tin cao nhất): với square loss cho meta-predictor ACE 38,5% → 22,8% (thấp nhất 9,7%) nhưng CE_t 6,69 → 21.537 (gấp 3.219 lần); với hinge loss chỉ 4,42 → 42,73. Ở decile tự tin nhất, CE_t khi sử dụng square loss lớn hơn khi sử dụng hinge loss 504× dù ACE xấp xỉ (22,8% so với 22,3%). Khi sử dụng square loss cho meta-predictor, CE_t lớn khi |k_t| lớn làm e tăng, không phân biệt dấu, điều này ngược lại với tính chất của ACE.

**Hình 2** Càng tự tin, ACE giảm nhưng CE_t với meta loss là squared bùng nổ, còn với hinge chỉ tăng nhẹ. (`u92p6g1a`)

### HẠN CHẾ 2 — Cái giá của chế độ đúng lý thuyết

**Cái giá của từng giả thiết** Bốn giả thuyết tác giả đặt ra để chứng minh định lý 1 có cái giá khá đắt. Định lý gán cho λ lớn hơn thực nghiệm một khoảng, regularization mạnh kéo trọng số về 0, gây underfit. Việc sử dụng meta loss là clipping square khiến mọi sai số lớn hơn 1 bị biến thành 1 nên beta mất thông tin về độ lớn sai số. Giới hạn ||w|| <= R làm hẹp không gian tham số, nếu nghiệm tối ưu nằm ngoài quả cầu bán kính R thì việc chiếu tạo ra approximation bias. η_i = 1/(iλ) giảm dần, làm chậm việc thích nghi nhưng có hiệu quả thực nghiệm.


**Hình 3** Cấu hình D là phiên bản thỏa toàn bộ giả thuyết, cấu hình F là phiên bản tái lập từ mục 6 của bài báo với meta loss là hinge. Shapley: λ +10,6; loss bị chặn +10,5; chiếu R +5,8; tốc độ học η −13,3. (`8ck1efqk`)

Thực nghiệm ở mục 6 của bài báo không thỏa các giả thuyết vận hành của định lý nhưng vẫn có kết quả tốt, chứng tỏ thuật toán hữu ích nhưng định lý không lý giải cho sự thành công này. Các giả thuyết là điều kiện đủ để bound đúng, không phải điều kiện cần để ACE thấp.

**Hình 4** Chín cấu hình coverage 100%: khi thiết lập thỏa tất cả giả thuyết, bound đạt 0,88 - chặt nhất nhưng ACE đạt mức cao, 37%. ACE thấp nhất đạt 20,1%, khi đó, bound đạt 1,24 với thiết lập lambda và meta loss vi phạm giả thuyết định lý. Không có cấu hình nào vừa thỏa đủ bốn giả thiết vừa đạt ACE thấp hơn baseline. (`8ck1efqk`)

### BA ĐIỂM MẠNH

1. **Hiệu quả thực tế:** Trên syn1, với meta loss là hinge và squared, AKLO lần lượt đạt 17,1% và 23,4% so với ITOL 37,5%. ITOL không dùng tri thức ở tác vụ cũ, do đó, khoảng cách này là bằng chứng thực nghiệm cho lợi ích của việc dùng tri thức cũ ở tác vụ mới.  (`cok296ig`).
2. **Ổn định:** Trên syn2 đối kháng, thiết lập với hinge loss cho meta-predictor đạt 16,9% so với ITOL 38,4% nhờ vào cơ chế trọng số mũ theo hiệu năng quá khứ, cộng với α giảm dần, cho phép thuật toán giảm trọng số những mô hình cũ không còn phù hợp mà không cần biết trước thứ tự nhiệm vụ (`cok296ig`).
3. **Tham số tau trục quan:** AKLOMS thêm tham số tau cho phép đánh đổi giữa số lượng mô hình được sử dụng và độ chính xác. Người dùng có thể chọn mức tau sao cho phù hợp với tài nguyên tính toán mà không cần tinh chỉnh thuật toán. (`buac3l5g`).

| $\tau$ | 0 | 10 | 30 | 70 | 100 |
|---|---:|---:|---:|---:|---:|
| Tập phủ | 98,0% | 94,9% | 83,6% | 63,7% | 50,9% |
| ACE (hinge) | 17,1% | 17,6% | 19,0% | 23,6% | 27,1% |

### HAI HƯỚNG ĐI

1. **Từ Y1 - bound cho đúng đại lượng.** Định lý chặn $CE_t$, không chặn ACE; chuỗi $CE_t\to C_t\to D_t\to ACE$ đứt ở $CE_t\to C_t$. Ta cần bất đẳng thức nối $CE_t$ với $C_t$/ACE (có margin) hoặc tối ưu trực tiếp final predictor để chặn ACE; nếu giữ $CE_t$, ta nên báo cáo kèm $D_t$/ACE và bound khoảng cách CE_t - D_t. E9 đã có đủ CE_t, C_t, D_t và ACE để kiểm chứng.
2. **Từ Y2 - giả thiết lỏng hơn.** Thiết lập thỏa bốn giả thiết làm ACE tăng $23{,}4\to37{,}0\%$, thậm chí tới 48,5% khi sử dụng clipped square cho meta loss. Ta cần learning rate không phụ thuộc vào m_t, $R$ và lambda thích nghi, hàm loss phù hợp hoặc cách chặn hàm loss mới. Kiểm chứng bằng E10, E10 horizon cho thấy $m_t$ 0,25×–4× chỉ đổi ACE dưới 1,5% (`8ck1efqk`; `iusep3fa`).



**Kết luận.** Giá trị thực nghiệm của AKLO không bị phủ nhận. Điều bị phủ nhận là việc định lý giải thích cho sự thành công của thuật toán: định lý chặn đại lượng khác, và giả thiết định lý đặt ra làm thuật toán kém hơn. Cần một định lý khác cho đúng đại lượng được triển khai.

**Nguồn:** Shui et al., *Lifelong Online Learning from Accumulated Knowledge*, TKDD 17(4), 2023. W&B: `AI-Athena-Lab/AKLO-lifelong-online-learning`. Y3 (AKLOMS cover) đã chứng minh; xem README.

## 2. Bảng QR và run

Mỗi run chỉ có một QR; trên poster bảng QR chỉ hiện ID, không hiện chú thích.
Bảng dưới đây giữ mapping để tra cứu.

| Run / link | Dùng cho | URL |
| --- | --- | --- |
| `cok296ig` | Hình 1 · Điểm mạnh 1–2 · Hướng đi 1 — E9 surrogate | `https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/cok296ig` |
| `u92p6g1a` | Hình 2 — E9 confidence | `https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/u92p6g1a` |
| `8ck1efqk` | Hình 3–4 · Hướng đi 2 — E10 factorial | `https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/8ck1efqk` |
| `iusep3fa` | Hướng đi 2 — E10 horizon | `https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/iusep3fa` |
| `buac3l5g` | Điểm mạnh 3 — E11 cover | `https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/buac3l5g` |
| `project` | W&B project | `https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning` |
| `github` | GitHub repository | `https://github.com/wyuquane/lifelong-online-learning` |
| `paper` | Paper DOI | `https://doi.org/10.1145/3563947` |