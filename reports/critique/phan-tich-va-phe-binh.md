# Phê phán lý thuyết bài báo “Lifelong Online Learning from Accumulated Knowledge”

**Đồ án môn Nhập môn Học máy — Giai đoạn 2: Phân tích lý thuyết và kiểm chứng thực nghiệm**

Bài báo được phê phán: Changjian Shui, William Wang, Ihsen Hedhli, Chi Man Wong, Feng Wan, Boyu Wang, Christian Gagné, *Lifelong Online Learning from Accumulated Knowledge*, ACM Transactions on Knowledge Discovery from Data, 17(4), Article 52, 2023.

Tài liệu này là bản phân tích chi tiết dùng làm nguồn cho poster. Toàn bộ số liệu thực nghiệm được sinh bởi mã trong kho lưu trữ này, lưu tại `results/critique/`. Các thí nghiệm ban đầu chạy ở chế độ **offline**; sau đó tám run tổng hợp đã được sync lên W&B (link ở Phụ lục A), còn bản gốc vẫn nằm trong `wandb/offline-run-*`. Mỗi cấu hình có một tệp JSON riêng, để bất kỳ con số nào trong tài liệu cũng truy được về một lần chạy cụ thể.

> **Ba con số chốt.** (1) Định lý chặn một đại lượng lớn hơn ACE 106 lần (hinge) hoặc 10.172 lần (bình phương); với bình phương, bound không bao phủ 94,9% nhiệm vụ syn1. (2) Khi ép thuật toán vào đúng giả thiết của định lý, ACE tăng từ 17,1–23,4% lên 37,0%. (3) Trong factorial tách giả thiết, $\lambda$ và loss bị chặn là hai giả thiết đắt nhất (+10,6 và +10,5 điểm), còn lịch $\eta$ giãn lại giúp giảm 13,3 điểm. Ba con số này là xương sống của poster.

---

## 1. Bài báo làm gì, và tuyên bố điều gì?

### 1.1. Bài toán

Bài báo đặt bài toán **học trực tuyến suốt đời** (*lifelong online learning*). Có một chuỗi nhiệm vụ $t = 1, \dots, T$. Trong nhiệm vụ $t$, dữ liệu $(x_{t,i}, y_{t,i})$ đến lần lượt theo thời gian $i = 1, \dots, m_t$. Độ dài $m_t$ được tuyên bố là **không biết trước**. Các nhiệm vụ không được giả định là sinh độc lập cùng phân phối; thứ tự nhiệm vụ có thể tùy ý, thậm chí đối kháng.

Mục tiêu không phải là tối ưu một mô hình duy nhất trên toàn bộ chuỗi, mà là **chuyển giao kiến thức tích lũy** để nhiệm vụ mới học nhanh hơn, đồng thời vẫn thích nghi được với nhiệm vụ mới. Đây là điểm khác biệt so với học trực tuyến cổ điển (một nhiệm vụ) và học suốt đời theo lô (phải có cả tập dữ liệu của nhiệm vụ mới rồi mới huấn luyện).

### 1.2. Thuật toán AKLO

AKLO có hai thành phần dự báo:

1. **Bộ dự báo hiện tại** $f_t$: một mô hình tuyến tính $f_t(x) = w_t^\top x$, được cập nhật bằng hạ gradient trực tuyến trên hàm mất mát có điều chuẩn
   $$
   L_{t,i}(w) = \ell_{t,i}(w) + \frac{\lambda}{2}\|w\|^2,
   \qquad
   w_{t,i+1} = (1-\lambda\eta_i)w_{t,i} - \eta_i \nabla \ell_{t,i}(w_{t,i}).
   $$
   Với bài toán phân loại, $\ell$ là hinge loss; với hồi quy, $\ell$ là absolute loss.

2. **Siêu dự báo** $k_t$: một tổ hợp có trọng số của các mô hình đã học ở các nhiệm vụ trước:
   $$
   k_t(x) = \sum_{q=1}^{t-1} \beta_{t}(q) f_q(x),
   \qquad
   \beta_{t}(q) \propto \exp\lbrace -\epsilon_i E_{t,i}(q)\rbrace ,
   $$
   trong đó $E_{t,i}(q)$ là tổng hàm mất mát của mô hình $q$ trên nhiệm vụ hiện tại. Đây là quy tắc trọng số mũ (exponential weights), tức một dạng học từ chuyên gia.

Dự báo cuối cùng là
$$
\hat y_{t,i} = \alpha_i k_t(x_{t,i}) + (1-\alpha_i) f_t(x_{t,i}),
\qquad
\alpha_{i+1} = \max\lbrace 0, \alpha_i - \Delta\alpha\rbrace .
$$
Ban đầu $\alpha_1 = 1$: hoàn toàn tin vào kiến thức cũ. Khi càng thấy nhiều dữ liệu của nhiệm vụ mới, $\alpha_i$ giảm dần để trao trọng số cho bộ dự báo hiện tại. Đây là cơ chế “học giống con người”: lúc đầu dựa vào kinh nghiệm cũ, sau đó tự tin dần vào trải nghiệm mới.

### 1.3. AKLOMS

Khi số nhiệm vụ rất lớn, giữ toàn bộ $t-1$ mô hình là tốn kém. AKLOMS xây một **tập phủ** $\Lambda_t$ (cover set) bằng cách thêm một mô hình cũ vào $\Lambda_t$ nếu dự báo của nó cách xa mọi mô hình đã có trong $\Lambda_t$ ít nhất $2\tau$ tại quan sát hiện tại. Siêu dự báo chỉ dùng các mô hình trong $\Lambda_t$; mỗi lần $\Lambda_t$ thay đổi, thuật toán **khởi động lại** trọng số $\beta$ và tổng lỗi $E$. Khi $\tau = 0$, AKLOMS được tuyên bố là trùng với AKLO.

### 1.4. Ba kết quả lý thuyết

Bài báo chứng minh ba kết quả cho nhiệm vụ $t$:

- **Định lý 1** (chặn sai số tích lũy). Với $\alpha_1=1$, $\alpha_i$ không tăng, $\ell_{t,\cdot}$ lồi và $K$-Lipschitz, $e_{t,\cdot}$ lồi và bị chặn trong $[0,1]$, đặt
  $$
  \lambda = \frac{K}{R}\sqrt{\frac{\log m_t + 1}{m_t}},\qquad
  \eta_i = \frac{1}{i\lambda},\qquad
  \epsilon_i = \sqrt{\frac{\log(t-1)}{2\sum_{i=1}^{m_t}\alpha_i}},
  $$
  thì
  $$
  CE_t = \sum_{i=1}^{m_t}\big[\alpha_i e_{t,i}(k_t) + (1-\alpha_i)\ell_{t,i}(f_t)\big]
  $$
  được chặn bởi tổng của bốn số hạng: lỗi của chuyên gia tốt nhất $f^\star$ trong số các mô hình cũ, lỗi của bộ dự báo hiện tại tốt nhất $w^\star$, một số hạng regret của việc chọn chuyên gia, và một số hạng regret của bộ dự báo hiện tại.

- **Hệ quả 1.1** (tương tác nhỏ). Nếu $m_t \le i_0$, với $i_0 = \max\lbrace i : \alpha_i \ge N/(1+N)\rbrace $ và $N$ đủ lớn so với $\zeta_\ell/\zeta_e$ và $KR/\sqrt{2\log(t-1)}$, thì số hạng hiện tại bị “nuốt” vào số hạng chuyên gia, và
  $$
  CE_t \le (1+\gamma)\Big[\sum_i \alpha_i e_{t,i}(f^\star) + \sqrt{2\log(t-1)\sum_i \alpha_i}\Big].
  $$
  Đây là kết quả được bài báo dùng để nói rằng **kiến thức cũ giúp ích khi nhiệm vụ mới có ít quan sát**.

- **Hệ quả 1.2** (tập phủ). Với AKLOMS, số hạng regret chuyên gia được thay bằng
  $$
  2\sqrt{N(\tau,S_t)\log N(\tau,S_t)\sum_i \alpha_i} + 2\tau\sum_i \alpha_i,
  $$
  trong đó $N(\tau,S_t)$ là số phủ của chuỗi hàm mất mát. Bài báo nói bound này **độc lập với kích thước của tri thức tích lũy** và vì thế AKLOMS vừa hiệu quả vừa có bảo đảm.

### 1.5. Thực nghiệm của bài báo

Bài báo thử trên bốn bộ dữ liệu tổng hợp (syn1–syn4) và ba bộ thực (Landmine, Spam, London). Bài báo báo cáo ACE (Average Cumulative Error) — với phân loại là tỉ lệ lỗi 0/1, với hồi quy là sai số tuyệt đối trung bình — và so sánh với ITOL, TOL, Unif_Sum, TranOL, OTB. Kết quả nổi bật: AKLO thắng trên hầu hết bộ dữ liệu, đặc biệt trên syn1/syn3 và trong các thí nghiệm chống “quên thảm khốc” (Bảng 2); AKLOMS đánh đổi độ chính xác lấy số mô hình giữ lại (Bảng 3, Hình 7); thời gian chạy tăng theo số nhiệm vụ và số mẫu (Hình 8).

---

## 2. Phân tích lý thuyết: những lỗ hổng

Phần này không phủ nhận giá trị thực dụng của AKLO. Vấn đề là **những gì bài báo tuyên bố chứng minh được** không khớp với **những gì thuật toán làm** và **những gì thực nghiệm đo**. Chúng tôi tách thành ba lỗ hổng lớn, mỗi lỗ hổng có một phép kiểm chứng thực nghiệm riêng.

### 2.1. Lỗ hổng 1: Định lý chặn một đại lượng khác với sai số được báo cáo

#### 2.1.1. Hai đại lượng khác nhau

Định lý 1 chặn đại lượng
$$
CE_t = \sum_{i=1}^{m_t}\big[\alpha_i e_{t,i}(k_t) + (1-\alpha_i)\ell_{t,i}(f_t)\big].
$$
Đây là **trung bình có trọng số của hai hàm mất mát thay thế**: $e$ là mất mát của siêu dự báo (bình phương trong Mục 6), $\ell$ là mất mát của bộ dự báo hiện tại (hinge hoặc tuyệt đối).

Nhưng thực nghiệm lại báo cáo
$$
\mathrm{ACE} = \frac{1}{T}\sum_{t=1}^{T}\frac{1}{m_t}\sum_{i=1}^{m_t}
\mathbf{1}\big[\operatorname{sign}(\alpha_i k_t(x_{t,i}) + (1-\alpha_i)f_t(x_{t,i})) \ne y_{t,i}\big]
$$
cho phân loại, hoặc sai số tuyệt đối của **dự báo hỗn hợp** cho hồi quy. Đây là mất mát của **một dự báo duy nhất** $\hat y = \alpha k + (1-\alpha)f$, không phải trung bình có trọng số của hai mất mát thành phần.

Có bốn bước từ đại lượng định lý đến đại lượng bài báo báo cáo:

1. **Từ $CE_t$ đến mất mát “ủy ban”** (committee loss):
   $$
   C_t = \sum_i \big[\alpha_i \ell_{t,i}(k_t) + (1-\alpha_i)\ell_{t,i}(f_t)\big].
   $$
   Bước này thay $e$ (bình phương) bằng $\ell$ (hinge/tuyệt đối) cho siêu dự báo. Không có bất đẳng thức nào bảo đảm $e \le \ell$ hoặc $\ell \le e$; hai hàm mất mát có thang đo và hình dạng khác nhau. Với dữ liệu syn1, $e$ có thể lớn hơn $\ell$ hàng trăm lần.

2. **Từ $C_t$ đến mất mát của dự báo hỗn hợp**:
   $$
   D_t = \sum_i \ell_{t,i}\big(\alpha_i k_t + (1-\alpha_i)f_t\big).
   $$
   Với $\ell$ lồi (hinge, tuyệt đối), bất đẳng thức Jensen cho $D_t \le C_t$. Bước này là bước duy nhất có cơ sở toán học, nhưng nó chỉ đi theo chiều **$D_t$ nhỏ hơn $C_t$**, tức định lý đang chặn một đại lượng *lớn hơn* mất mát thực của dự báo hỗn hợp. Khoảng cách $C_t - D_t$ là phần “lợi ích của việc lấy trung bình”, và nó có thể rất lớn.

3. **Từ $D_t$ đến ACE phân loại**: $\mathrm{ACE} \le D_t$ vì hinge là một chặn trên của lỗi 0/1. Bước này đúng, nhưng nới lỏng thêm: một mẫu bị phân loại đúng với biên nhỏ vẫn có hinge dương, và một mẫu bị phân loại sai với dự báo lớn vẫn có hinge lớn. Không có bất đẳng thức nào theo chiều ngược lại.

4. **Từ $D_t$ đến ACE hồi quy**: $D_t$ chính là ACE hồi quy (cùng sai số tuyệt đối), nhưng $CE_t$ dùng bình phương cho siêu dự báo. Bước 1 vẫn là mắt xích yếu nhất.

Tóm lại, chuỗi logic là

$$
\underbrace{CE_t}\_{\text{định lý chặn}} \quad \longrightarrow \quad \underbrace{C_t}\_{\text{đổi } e \text{ thành } \ell} \quad \longrightarrow \quad \underbrace{D_t}\_{\text{Jensen}} \quad \longrightarrow \quad \underbrace{\mathrm{ACE}}\_{\text{0/1 hoặc tuyệt đối}}.
$$

Chỉ mũi tên thứ hai có bất đẳng thức rõ ràng, và nó đi theo hướng **làm cho đại lượng nhỏ hơn**. Định lý không hề chặn ACE. Nó chặn một đại lượng có thể lớn hơn ACE rất nhiều, và có thể **xếp hạng sai** các cấu hình so với ACE.

Một ví dụ tối thiểu cho thấy $CE$ có thể **ngược dấu** với ACE. Lấy $y=1$, $\alpha=0{,}5$, $f=0$ (bộ dự báo hiện tại dự báo 0, hinge $=1$):

| Trường hợp | $k$ | $\hat y = 0{,}5k$ | ACE | $e(k)=(1-k)^2$ | $CE = 0{,}5e + 0{,}5\cdot1$ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dự báo đúng, rất tự tin | 10 | 5 | 0 | 81 | 41,0 |
| Dự báo sai, độ lớn nhỏ | −0,1 | −0,05 | 1 | 1,21 | 1,105 |

Theo $CE$, trường hợp **sai** tốt hơn trường hợp **đúng** 37 lần. Đây không phải một tình huống hiếm: nó xảy ra thường xuyên khi mô hình cũ dự báo đúng nhưng rất tự tin, hoặc sai nhưng rất “nhẹ”. Vì vậy $CE$ không thể là đại lượng dùng để xếp hạng các cấu hình theo ACE.

#### 2.1.2. Vì sao đây không chỉ là “bound lỏng”

Một bound lỏng vẫn có thể hữu ích nếu nó **cùng chiều** với đại lượng cần đo: nếu cấu hình A có bound nhỏ hơn B thì ACE của A cũng nhỏ hơn B. Định lý 1 không bảo đảm điều đó, vì $CE_t$ là một hàm mất mát khác. Trong thực nghiệm E9, chúng tôi đo trực tiếp trên từng mẫu:

- Với **meta loss bình phương** (đúng như Mục 6 của bài báo), $CE_t$ có AUC chỉ **0,37** trong việc phát hiện mẫu bị dự báo sai — tệ hơn cả tung đồng xu. Lý do: một mô hình cũ dự báo rất tự tin nhưng đúng dấu sẽ có $(y-\hat y)^2$ lớn, nên $CE_t$ phạt nó nặng, trong khi ACE bằng 0. Ngược lại, một dự báo sai dấu nhưng có độ lớn nhỏ có thể có $CE_t$ nhỏ.
- Với **meta loss hinge** (lựa chọn của bản tái lập, cho số gần bài báo), $CE_t$ có AUC 0,95 — tốt hơn nhiều, nhưng vẫn là một đại lượng khác ACE, và bound vẫn lớn hơn ACE hàng chục lần.

Đây là lý do định lý không thể được dùng để giải thích **cơ chế** thành công của AKLO. Nó chỉ nói: nếu cả hai chuyên gia đều tốt, thì trung bình có trọng số của hai mất mát của chúng không quá tệ. Nó không nói dự báo hỗn hợp sẽ tốt.

#### 2.1.3. Cấu trúc “tổng hai oracle”, không phải “min hai oracle”

Vế phải của Định lý 1 gồm:

$$
\underbrace{\sum_i \alpha_i e_{t,i}(f^\star)}\_{\text{chuyên gia cũ tốt nhất}}
+
\underbrace{\sum_i (1-\alpha_i)\ell\_{t,i}(w^\star)}\_{\text{bộ dự báo hiện tại tốt nhất}}
+
\text{regret}.
$$

Cả $f^\star$ và $w^\star$ đều được chọn **sau khi đã thấy toàn bộ nhiệm vụ**:

$$
f^\star = \arg\min_{f \in \lbrace f_1,\dots,f_{t-1}\rbrace } \sum_i e_{t,i}(f),
\qquad
w^\star = \arg\min_{\|w\|\le R}\sum_i \ell_{t,i}(w).
$$

Đây là hai **oracle**. Bound là tổng của hai oracle, không phải giá trị nhỏ nhất của chúng. Vì vậy nó không thể chứng minh rằng AKLO tốt hơn **bộ dự báo hiện tại đơn lẻ** (ITOL) hay **mô hình cũ tốt nhất**. Muốn có kết luận “chuyển giao dương”, cần thêm giả thiết rằng số hạng chuyên gia nhỏ hơn số hạng hiện tại một khoảng đủ lớn — đó chính là điều Hệ quả 1.1 cố gắng làm, nhưng với những điều kiện rất mạnh (xem 2.2.7).

Nói cách khác, định lý có dạng “AKLO không tệ hơn **tổng** của hai oracle”, trong khi tuyên bố thực dụng là “AKLO tốt hơn **từng** oracle nhờ kiến thức cũ”. Khoảng trống giữa hai câu này là một lỗ hổng lý thuyết, không phải một chi tiết kỹ thuật. Trong E9 trên syn1, số hạng oracle tốt hơn (bộ dự báo hiện tại) gần như bằng 0 — 0,00018 mỗi mẫu — trong khi số hạng chuyên gia cũ là 4,38 (hinge) hoặc 2.368,56 (bình phương). Bound là 18,06 (hinge) hoặc 2.382,24 (bình phương), tức lớn hơn oracle tốt hơn khoảng **102.000 lần** (hinge) hoặc **13,5 triệu lần** (bình phương). Bound bị chi phối bởi oracle **tệ hơn**, nên nó không thể là bằng chứng cho việc “kiến thức cũ giúp ích”; nó chỉ nói rằng tổng của một oracle tốt và một oracle tệ không quá lớn.

#### 2.1.4. Công thức in ra không khớp với chứng minh

Trong bản PDF, dấu căn $\sqrt{(\log m_t + 1)/m_t}$ được in như thể nó nhân **toàn bộ** ngoặc vuông chứa cả số hạng chuyên gia và số hạng hiện tại. Nhưng chứng minh trong Phụ lục A cho hai số hạng riêng:
$$
\sqrt{2\log(t-1)\sum_i \alpha_i}
+
KR\sqrt{\frac{\log m_t+1}{m_t}}\sum_i(1-\alpha_i).
$$
Hai cách đọc này khác nhau về bậc. Kiểm tra bằng hai trường hợp đặc biệt mà chính bài báo nêu:

- Nếu $\alpha_i \equiv 1$ (chỉ dùng kiến thức cũ), bài báo nói bound rút về $\sum_i e_{t,i}(f^\star) + \sqrt{2m_t\log(t-1)}$. Công thức **theo chứng minh** cho đúng kết quả này. Công thức **in ra**, nếu đọc theo nghĩa dấu căn phủ toàn bộ ngoặc, cho thêm một thừa số $\sqrt{\log m_t+1}$, tức một bound khác.
- Nếu $\alpha_i \equiv 0$ (chỉ dùng bộ dự báo hiện tại), bài báo nói bound rút về $\sum_i \ell_{t,i}(w^\star) + KR\sqrt{m_t(\log m_t+1)}$. Trường hợp này không phân biệt được hai cách đọc nếu đọc đúng ngoặc, nhưng trường hợp $\alpha_i \equiv 1$ đã đủ cho thấy công thức in ra không nhất quán với chính các trường hợp đặc biệt mà bài báo dùng để kiểm tra.

Vậy **công thức được in không phải là công thức được chứng minh**, và nó không tái tạo được trường hợp $\alpha_i \equiv 1$ mà bài báo dùng để “xác nhận tính đúng đắn”. Đây là một lỗi hình thức nghiêm trọng: một định lý được phát biểu mạnh hơn những gì chứng minh được. Trong kiểm tra lý thuyết giai đoạn 1, cách đọc theo chứng minh bao phủ 100% nhiệm vụ syn1, còn cách đọc theo công thức in ra (cách hiểu dấu căn phủ toàn bộ ngoặc, được cài trong `theory.py`) chỉ bao phủ 0%. Với meta loss bình phương, ngay cả cách đọc theo chứng minh cũng chỉ bao phủ 5,1% nhiệm vụ syn1 trong E9 (1,5% trong kiểm tra 200 nhiệm vụ giai đoạn 1) — tức định lý bị **vi phạm thực nghiệm**, không chỉ lỏng.

Về mặt kỹ thuật, chứng minh Proposition 1 còn một bước chưa chặt: bất đẳng thức Chebyshev cho $\sum_i \beta_i d_i$ cần dãy $d_i$ đơn điệu (cùng chiều hoặc ngược chiều với $\beta_i$), nhưng bài báo không chứng minh $d_i = f_i(w_i)-f_i(w^\star)$ đơn điệu. Bước này có thể sửa được bằng Abel summation hoặc một chặn thô hơn, nhưng như viết thì chứng minh chưa khép kín. Đây là lỗi kỹ thuật nhỏ hơn lỗi công thức, nhưng cùng chỉ về một vấn đề: định lý được trình bày như một kết quả đã đóng, trong khi các bước chứng minh còn chỗ hở.

### 2.2. Lỗ hổng 2: Những giả thiết bị che giấu, và cái giá của việc thỏa mãn chúng

#### 2.2.1. Meta loss bị chặn trong $[0,1]$ — nhưng bài báo dùng bình phương

Định lý 1 giả thiết $e_{t,i} \in [0,1]$. Đây không phải giả thiết phụ: trong chứng minh Định lý 1 (Phụ lục A), bước
$$
\sum_q \beta_{t,i}(q)e_{t,i}^2(q) \le \sum_q \beta_{t,i}(q)e_{t,i}(q)
$$
chỉ đúng khi $0 \le e \le 1$. Nếu $e > 1$, bước này sai và số hạng regret thực tế lớn hơn bound.

Mục 6 của bài báo nói rõ: với phân loại, dùng **bình phương** $e_{t,i} = (y_{t,i} - \hat y_{t,i})^2$ cho các thành viên trong siêu dự báo. Với dự báo tuyến tính không bị chặn, $e$ có thể lớn tùy ý. Ngay cả nếu chuẩn hóa mọi dự báo về $[-1,1]$, bình phương vẫn nằm trong $[0,4]$, không phải $[0,1]$; cần thêm một phép chia hoặc clipping để thỏa giả thiết. Trong thực nghiệm E9 trên syn1 (50 nhiệm vụ, 10 hạt giống), với meta loss bình phương:

- 94,8% số mẫu có $e > 1$;
- giá trị lớn nhất của $e$ trong một run lên tới **258.746**;
- tỉ số $\sum_q \beta_q e_q^2 / \sum_q \beta_q e_q$ trung bình là **3.894,4**, tức bước “$e^2 \le e$” bị vi phạm khoảng 3.894 lần;
- regret thực tế của siêu dự báo lớn hơn bound regret của Định lý 1 khoảng **1.085 lần**;
- bound của Định lý 1 **không bao phủ** 94,9% nhiệm vụ trên syn1 (65,9% trên syn2): $CE_t$ thực tế lớn hơn vế phải.

Đây là một phản ví dụ trực tiếp cho tính đúng đắn của định lý **trong đúng cấu hình mà bài báo mô tả**. Không cần dựng dữ liệu đối kháng đặc biệt: chỉ cần dùng hàm mất mát bình phương mà bài báo nói nó dùng.

#### 2.2.2. $\|w\|\le R$ — nhưng không có phép chiếu

Định lý giả thiết $\|w\|\le R$ và dùng $R$ trong hằng số $\lambda$ và trong bound. Mục 6 không nói đến phép chiếu hay giá trị $R$; mã tái lập (và mô tả thuật toán) không chiếu sau mỗi bước. Trong thực nghiệm, chuẩn trọng số lớn nhất quan sát được trên syn1 là **54,4**; nếu lấy $R$ bằng giá trị này, bound tăng tuyến tính theo $R$ và trở nên rất lỏng. Nếu chọn $R$ nhỏ để bound có nghĩa, thuật toán bị ép vào một quả cầu nhỏ và mất độ chính xác (xem 3.2). Đây là một “con dao hai lưỡi”: $R$ vừa là giả thiết của định lý, vừa là siêu tham số không được bài báo quy định.

#### 2.2.3. $\eta_i = 1/(i\lambda)$ — nhưng thực nghiệm dùng $\eta$ hằng

Định lý yêu cầu lịch học $\eta_i = 1/(i\lambda)$. Mục 6 dùng $\eta = 1{,}0$ cho phân loại và $\eta = 0{,}05$ cho hồi quy, **hằng số** theo $i$; $\lambda = 0{,}001$ và $0{,}25$. Với syn1, hằng số $\lambda$ theo định lý là
$$
\lambda_{\text{thm}} = \frac{K}{R}\sqrt{\frac{\log m_t+1}{m_t}}
$$
với $K \approx 24{,}12$, $R \approx 44{,}81$, $m_t = 50$, cho $\lambda_{\text{thm}} \approx 0{,}1687$ — lớn hơn $\lambda = 0{,}001$ khoảng **169 lần**. Lịch $\eta_i$ theo định lý bắt đầu ở $\eta_1 = 1/\lambda \approx 5{,}93$ và giảm xuống $\eta_{50} \approx 0{,}119$, trong khi thực nghiệm giữ $\eta = 1$ suốt nhiệm vụ. Vì vậy **các thí nghiệm của bài báo không phải là các thí nghiệm của định lý**. Chúng có thể chứng minh thuật toán hữu ích, nhưng không thể xác nhận định lý.

#### 2.2.4. $\epsilon_i$ phụ thuộc $m_t$ — nhưng bài báo tuyên bố $m_t$ không biết trước

Công thức
$$
\epsilon_i = \sqrt{\frac{\log(t-1)}{2\sum_{i=1}^{m_t}\alpha_i}}
$$
cần biết $m_t$ để tính tổng ở mẫu số. Công thức của $\lambda$ cũng cần $m_t$. Trong khi đó, phần mở đầu và Mục 3 của bài báo liệt kê “số quan sát không biết trước trong mỗi nhiệm vụ” như một thách thức mà khung lý thuyết giải quyết. Thuật toán trong mã tái lập nhận `n_samples` ở đầu mỗi nhiệm vụ để tính $\epsilon$. Về mặt lý thuyết, đây là một giả thiết bị che giấu: **thuật toán không anytime**; nó cần biết trước độ dài nhiệm vụ, hoặc phải dùng một lịch khác không được bài báo phân tích.

Thực nghiệm E10 thay đổi giả định $m_t$ trong khoảng 0,25× đến 4× độ dài thật. Kết quả cho thấy ACE thay đổi rất ít (dưới 2% trong hầu hết cấu hình). Điều này có hai hệ quả: (i) vấn đề “không biết $m_t$” **không** được giải quyết về mặt lý thuyết, nhưng (ii) trong thực tế, lịch $\epsilon$ không phải là yếu tố quyết định thành công — losses bình phương quá lớn làm trọng số mũ bão hòa, nên $\epsilon$ gần như không ảnh hưởng. Cả hai đều là tin xấu cho câu chuyện lý thuyết: định lý cần một tham số mà thuật toán không có, và tham số đó không phải là thứ tạo ra hiệu năng.

#### 2.2.5. $\alpha_i$ không tăng — nhưng không thích nghi

Định lý chỉ cần $\alpha_1=1$ và $\alpha_i$ không tăng. Điều này được thỏa mãn bởi $\alpha_{i+1} = \max\lbrace 0,\alpha_i-\Delta\alpha\rbrace $. Nhưng bài báo kể một câu chuyện mạnh hơn: “nếu kiến thức cũ hữu ích thì giảm chậm, nếu không thì giảm nhanh để tránh chuyển giao âm”. Thuật toán **không** làm điều đó: $\Delta\alpha$ là một siêu tham số cố định, được chọn theo từng bộ dữ liệu trong thực nghiệm. Không có cơ chế nào đo mức hữu ích của kiến thức cũ để điều chỉnh $\alpha$. Vì vậy tuyên bố “tránh chuyển giao âm” là một diễn giải của người viết, không phải một tính chất của thuật toán hay của định lý. Trong E4 (giai đoạn 1), $\Delta\alpha=0$ cho ACE tốt nhất trên syn1 (6,65%) và $\Delta\alpha=1$ cho ACE tệ nhất (37,02%); nghĩa là hiệu năng phụ thuộc rất mạnh vào một siêu tham số không có hướng dẫn lý thuyết.

#### 2.2.6. $f^\star$ và $w^\star$ là oracle

Như đã nói ở 2.1.3, cả hai đều được chọn sau khi thấy toàn bộ nhiệm vụ. Định lý là một **bound oracle**, không phải một bound regret so với một chiến lược có thể tính được. Điều này không sai về mặt kỹ thuật — nhiều bound trong học trực tuyến có dạng oracle — nhưng nó có nghĩa là định lý không thể giải thích **tại sao** AKLO chọn đúng mô hình cũ, hay **khi nào** nó làm được. Nó chỉ nói: nếu tồn tại một mô hình cũ tốt và một mô hình hiện tại tốt, thì trung bình có trọng số của hai mất mát không quá tệ.

#### 2.2.7. Hệ quả 1.1 gần như không áp dụng được trong chính thực nghiệm của bài báo

Hệ quả 1.1 cần $m_t \le i_0$, với

$$
i_0 = \max\lbrace i : \alpha_i \ge N/(1+N)\rbrace, \qquad N \ge \frac{1}{\gamma}\max\left\lbrace \frac{\zeta_\ell}{\zeta_e}, \frac{KR}{\sqrt{2\log(t-1)}}\right\rbrace.
$$

Với syn1, $K \approx 24{,}12$, $R \approx 44{,}81$, $\sqrt{2\log(t-1)} \approx 2{,}8$ ở $t=50$, nên $KR/\sqrt{2\log(t-1)} \approx 387$. Do đó $N/(1+N) \ge 0{,}9974$, tức $\alpha_i$ phải ở trên 0,9974 trong suốt nhiệm vụ. Với $\Delta\alpha=0{,}001$, $\alpha_i$ giảm xuống dưới ngưỡng này chỉ sau **3 bước**. Nhưng $m_t = 100$. Vậy điều kiện $m_t \le i_0$ **không thể thỏa** với cấu hình mặc định. Trong 48 nhiệm vụ được phân tích ở giai đoạn 1, **0 nhiệm vụ** thỏa điều kiện. Hệ quả 1.1, kết quả được bài báo dùng để nói “kiến thức cũ giúp khi có ít quan sát”, chỉ áp dụng được cho những nhiệm vụ cực ngắn ($m_t \le 3$) hoặc những bài toán có $R$ rất nhỏ. Nó không giải thích được thực nghiệm $m_t = 10$ đến $300$ trong Hình 3.

Điều đáng chú ý: nếu chiếu $R=1$ như chế độ trung thành định lý, $N \approx 8{,}8$, ngưỡng $\approx 0{,}898$, $i_0 \approx 102$, và Hệ quả 1.1 **trở nên khả thi** ở $m=100$. Nhưng chính chế độ đó cho ACE 35,8% (xem Y2), tức corollary chỉ đúng trong một chế độ mà thuật toán không còn hiệu quả. Đây là một mâu thuẫn nội tại: điều kiện để lý thuyết phát biểu được lại là điều kiện làm thuật toán mất độ chính xác.

#### 2.2.8. Hệ quả 1.2 không “độc lập với kích thước tri thức”

Bài báo viết: “the bound is independent of the size of the accumulated knowledge”. Nhưng vế phải chứa $N(\tau,S_t)$, số phủ của chuỗi hàm mất mát. $N(\tau,S_t)$ có thể bằng $t-1$ (toàn bộ tri thức). Khi đó
$$
2\sqrt{N\log N \sum_i \alpha_i}
\gg \sqrt{2\log(t-1)\sum_i \alpha_i},
$$
tức bound của Hệ quả 1.2 **tệ hơn** bound của Định lý 1. Nó chỉ tốt hơn nếu $N$ nhỏ hơn khoảng $\log(t-1)/4$ — một điều kiện cực mạnh, thường chỉ đạt được khi $\tau$ rất lớn. Nhưng khi $\tau$ lớn, số hạng $2\tau\sum_i\alpha_i$ lại tăng. Không có bữa trưa miễn phí: không có $\tau$ nào vừa giữ $N$ nhỏ vừa giữ $2\tau$ nhỏ.

Trong thực nghiệm E11 trên syn1 (50 nhiệm vụ, 5 hạt giống, grid 11 mốc), với $\tau \le 1$ tập phủ chứa **98%** tri thức; với $\tau = 10$ còn **94,9%**; $\tau = 20$ còn **89,4%**; $\tau = 30$ còn **83,6%**; $\tau = 50$ còn **73,8%**; $\tau = 70$ còn **63,7%**; $\tau = 100$ còn **50,9%** nhưng ACE tăng từ khoảng 17,1% lên 27,1% (hinge). Với hinge, C1.2/CE là 6,05–6,44 còn T1/CE là 2,81–2,92, tức bound của Hệ quả 1.2 lỏng hơn Định lý 1 khoảng **2,1–2,3 lần** ngay cả ở $\tau = 0{,}1$ và $1$. Với bình phương, cả hai tỉ số đều nhỏ hơn 1, tức cả hai bound đều bị vi phạm. Vậy “cải tiến” không những không cải thiện bound, mà còn làm nó lỏng hơn trong đúng vùng thực nghiệm của bài báo; và với loss bình phương, nó không còn là bound.

#### 2.2.9. Tập phủ được xây trong không gian dự báo, nhưng lý thuyết định nghĩa trong không gian mất mát

Định nghĩa số phủ / số packing của bài báo dùng **chuỗi hàm mất mát**:
$$
|e_{t,i}(p) - e_{t,i}(q)| \le \tau.
$$
Nhưng Algorithm 3 lại thêm mô hình khi **dự báo thô** cách xa:
$$
|h(x_{t,i}) - f(x_{t,i})| \ge 2\tau.
$$
Với hàm mất mát bị chặn và Lipschitz, hai tiêu chí này gần nhau. Với **bình phương** — hàm mất mát mà bài báo dùng — chúng không gần nhau:
$$
|(y-p)^2 - (y-q)^2| = |p-q|\cdot|2y-p-q|.
$$
Hệ số $|2y-p-q|$ có thể rất lớn khi dự báo hoặc nhãn có độ lớn lớn. Vì vậy hai mô hình có thể **gần nhau trong không gian dự báo** nhưng **xa nhau trong không gian mất mát**. Trong E11 với meta loss bình phương, $\tau = 100$: thuật toán giữ trung bình 11,8 mô hình, nhưng packing trong không gian mất mát là 25,5; **45,7%** các cặp mô hình là “gần dự báo nhưng xa mất mát” trên syn1 (54,8% trên syn2). Nói cách khác, tập phủ mà thuật toán xây không phủ được chuỗi mất mát mà định lý cần. Đây là một lỗi trong cách hiện thực hóa định nghĩa, không chỉ là một bound lỏng.

#### 2.2.10. Khởi động lại không được tính trong bound

Mỗi lần $\Lambda_t$ thay đổi, Algorithm 3 đặt lại $E=0$ và $\beta$ đều. Chứng minh Hệ quả 1.2 chia chuỗi thành các “giai đoạn” giữa các lần khởi động lại và áp dụng Proposition 2 cho từng giai đoạn. Nhưng bound cuối cùng dùng $\sqrt{N\log N}$ mà không có số hạng nào cho **số lần khởi động lại** và **mất mát do mất trí nhớ**. Việc khởi động lại có thể là một cách chính đáng để bắt đầu lại regret khi tập chuyên gia thay đổi, nhưng nó không miễn phí: nó xóa thông tin về hiệu năng trước đó. Trong E11, số lần khởi động lại trung bình khoảng 1–1,3 mỗi nhiệm vụ; bỏ khởi động lại (giữ $E$ và $\beta$, chỉ thêm hàng 0 cho thành viên mới) cho ACE gần như y hệt (chênh lệch dưới 0,1 điểm phần trăm ở $\tau=1$ và $\tau=10$). Vậy khởi động lại không cần thiết cho hiệu năng, nhưng lại là một chi tiết chưa được lý thuyết hóa.

#### 2.2.11. Chi phí tính toán bị che giấu

Bài báo nói “thời gian so sánh khoảng cách gần như không đáng kể so với thời gian dự báo” và Hình 8 cho thấy $\tau$ càng lớn thì chạy càng nhanh. Nhưng Algorithm 3 phải, tại **mỗi mẫu**, tính dự báo của **toàn bộ** $t-1$ mô hình trong tri thức để kiểm tra xem có mô hình nào cách xa tập phủ hay không. Chi phí này là $O(t)$ mỗi mẫu, không phụ thuộc vào $|\Lambda_t|$. Chỉ phần dự báo của siêu mô hình là $O(|\Lambda_t|)$. Vì vậy tổng chi phí vẫn là $O(T^2 m)$ trong trường hợp xấu nhất, và việc giảm $|\Lambda_t|$ không làm giảm chi phí kiểm tra. Trong E11 (syn1, 100 nhiệm vụ, 100 mẫu mỗi nhiệm vụ, không ghi thành viên), $\tau=0$ chạy 0,0037 giây/nhiệm vụ, còn $\tau=1$ chạy 0,0094 giây và $\tau=100$ chạy 0,0066 giây — **chậm hơn** $\tau=0$ khoảng 1,8–2,5 lần, dù ở $\tau=100$ tập phủ chỉ còn khoảng một nửa. Con số tuyệt đối phụ thuộc máy, nhưng xu hướng thì rõ: kiểm tra tập phủ là chi phí thật, và nó không biến mất khi giảm số mô hình.

Ngoài ra, AKLOMS vẫn phải **lưu toàn bộ** $t-1$ mô hình để có thể kiểm tra và thêm vào tập phủ; nó chỉ giảm số mô hình dùng để dự báo, không giảm bộ nhớ lưu trữ. Bound “độc lập với kích thước tri thức” không phải là một bound về bộ nhớ.

### 2.3. Lỗ hổng 3: Định nghĩa bài toán, thước đo và thủ tục thực nghiệm

#### 2.3.1. ACE trung bình theo nhiệm vụ không phải CE theo mẫu

Định lý chặn $CE_t$ cho **từng nhiệm vụ**, với tổng theo $m_t$ mẫu. Bài báo báo cáo
$$
\mathrm{ACE} = \frac{1}{T}\sum_{t=1}^{T}\frac{1}{m_t}\sum_{i=1}^{m_t}\text{error}_{t,i},
$$
tức trung bình **đều** trên các nhiệm vụ, bất kể $m_t$ lớn nhỏ. Với các bộ dữ liệu thực có $m_t$ rất khác nhau (Landmine 150, Spam 200, London 139 trường với số học sinh khác nhau), hai đại lượng này không cùng trọng số. Một nhiệm vụ khó nhưng ít mẫu có thể chi phối ACE nhiều hơn mức nó chi phối CE. Đây là một điểm nhỏ nhưng cần nói rõ khi so sánh bound với số báo cáo.

#### 2.3.2. Bảng 2 không đo “quên thảm khốc” theo nghĩa thông thường

Bài báo định nghĩa quên thảm khốc là khả năng học nhiệm vụ mới mà vẫn giữ hiệu năng trên nhiệm vụ cũ. Nhưng thủ tục Bảng 2 được mô tả rất mơ hồ: “feed the whole test set constituted of samples from previous tasks to the model after training”. Có ít nhất hai cách hiểu:

1. **Đánh giá mô hình cuối cùng** (sau khi học xong toàn bộ chuỗi) trên test set của tất cả nhiệm vụ cũ. Đây là định nghĩa chuẩn của quên thảm khốc: một mô hình duy nhất phải nhớ tất cả.
2. **Đánh giá từng snapshot tại thời điểm kết thúc nhiệm vụ đó** trên test set của chính nhiệm vụ đó. Cách này không đo quên; nó đo chất lượng của từng mô hình trên nhiệm vụ mà nó vừa học.

Bản tái lập giai đoạn 1 dùng cách hiểu thứ hai (snapshot theo từng nhiệm vụ) và thấy AKLO vượt ITOL trên nhiều bộ dữ liệu. Nhưng khi đó, AKLO được lợi vì snapshot của nó chứa **cả mô hình của nhiệm vụ đó** trong tập kiến thức, cộng với siêu dự báo. Đây gần như là một phép so sánh tự thân: mô hình được đánh giá trên nhiệm vụ nó vừa học, với sự trợ giúp của chính nó. Nó không chứng minh rằng AKLO **giữ được** hiệu năng trên nhiệm vụ cũ khi học nhiệm vụ mới. Bài báo cần nói rõ thủ tục, và nếu muốn chứng minh chống quên, cần đánh giá mô hình cuối cùng trên toàn bộ test set cũ — hoặc ít nhất so sánh hai thủ tục.

#### 2.3.3. Chuyển giao âm vẫn có thể xảy ra

Vì $\alpha_i$ giảm cố định và siêu dự báo có thể chứa các mô hình đối kháng, AKLO có thể bị chuyển giao âm trên từng nhiệm vụ. Bài báo báo cáo ACE trung bình, không báo cáo **tỉ lệ nhiệm vụ** mà AKLO tệ hơn ITOL. Trong E9, chúng tôi đo trực tiếp: trên syn2, AKLO vẫn tốt hơn ITOL trung bình, nhưng có khoảng **9,0%** nhiệm vụ AKLO tệ hơn (6,8% trên syn1, trung bình 10 hạt giống). Định lý không ngăn được điều này, vì nó là một bound oracle, không phải một bảo đảm từng nhiệm vụ. Đây là một hạn chế của cách đặt vấn đề: “an toàn trước chuyển giao âm” cần một bound **theo từng nhiệm vụ** hoặc một cơ chế từ chối kiến thức cũ, không chỉ một trung bình đẹp.

---

## 3. Ba điểm mạnh của bài báo (có bằng chứng)

Phê phán có giá trị nhất khi đặt cạnh những gì bài báo làm tốt. Ba điểm mạnh dưới đây được rút từ việc đọc bài báo và từ kết quả tái lập giai đoạn 1, không phải từ lời khen suông.

### 3.1. Khung hai bộ dự báo là một ý tưởng đúng và có hiệu quả thực tế

AKLO không chỉ là một thuật toán học trực tuyến; nó là một **cách đặt vấn đề**: tách “kiến thức cũ” và “kinh nghiệm mới” thành hai nguồn dự báo, rồi trộn chúng theo thời gian. Cách đặt này giải quyết đúng một vấn đề thực: trong học suốt đời theo lô, mô hình phải chờ có đủ dữ liệu của nhiệm vụ mới; còn AKLO có thể dự báo ngay từ mẫu đầu tiên và cải thiện dần.

Bằng chứng từ bản tái lập (Bảng 1, 10 hạt giống): trên syn1, AKLO đạt ACE 12,29% so với ITOL 37,05%, TOL 23,86%, Unif_Sum 49,65%; trên syn3, AKLO đạt 0,96% so với ITOL 7,94% và TOL 7,93%. Đây là những khoảng cách lớn, có ý nghĩa thực tiễn, không phải nhiễu.

### 3.2. Cơ chế trọng số mũ giúp chịu được thứ tự nhiệm vụ đối kháng

Trên syn2, bộ dữ liệu được thiết kế để phá các phương pháp dựa vào phân phối chung, TOL và Unif_Sum sụp đổ (TOL 37,82%, Unif_Sum 50,36%), trong khi AKLO giữ được ACE 10,72%. Trên syn4, AKLO đạt 1,00%, tốt nhất trong các phương pháp (ITOL 5,17%, TOL 5,18%; Unif_Sum 1,39% — gần AKLO nhưng vẫn cao hơn). Cơ chế trọng số mũ theo hiệu năng quá khứ, cộng với việc giảm dần $\alpha$, cho phép thuật toán “quên” những mô hình cũ không còn phù hợp mà không cần biết trước nhiệm vụ nào sẽ đến. Đây là một điểm mạnh thật của thiết kế, ngay cả khi định lý không giải thích được nó.

### 3.3. Thuật toán đơn giản, một lượt, và có một núm vặn rõ ràng

AKLO chỉ cần một lượt qua dữ liệu, không cần lưu mẫu, không cần biên giới nhiệm vụ, và mỗi bước cập nhật là một phép hạ gradient tuyến tính. AKLOMS thêm một núm $\tau$ để đánh đổi số mô hình và độ chính xác; khi $\tau=0$ nó trùng AKLO. Trong bản tái lập, quan hệ “$\tau$ tăng → tập phủ giảm → ACE tăng” được tái hiện nhất quán (E6/E7), và $\tau=0$ thật sự cho kết quả gần AKLO. Đây là một thiết kế dễ hiểu, dễ kiểm thử, và dễ triển khai — những phẩm chất mà nhiều phương pháp học suốt đời phức tạp không có. Điểm mạnh này đi kèm một cảnh báo: như Y3 sẽ chỉ ra, vùng $\tau$ mà việc nén thật sự có lợi lại là vùng hiệu năng bị giảm mạnh; nhưng bản thân thiết kế một núm vặn như vậy là hợp lý và có thể sửa được.

---

## 4. Ba điểm yếu đã được chứng minh bằng thực nghiệm

Phần này là phần trọng tâm của giai đoạn 2. Mỗi điểm yếu gồm: phát biểu lý thuyết, thiết kế thực nghiệm, số liệu, và cách đọc. Hai điểm yếu được đề xuất cho poster là **Y1** và **Y2** (xem 4.4); **Y3** là điểm yếu thứ ba, được mô tả đầy đủ trong tài liệu này và trong README của kho.

### 4.1. Y1 — Bảo đảm hoặc sai, hoặc rỗng: định lý không chặn sai số được báo cáo

**Phát biểu.** Định lý 1 chặn $CE_t$, một trung bình có trọng số của hai hàm mất mát thay thế, không phải ACE của dự báo hỗn hợp. Với hàm mất mát bình phương mà bài báo nói nó dùng, trong cấu hình không chiếu $R$ của Mục 6, $CE_t$ không thỏa giả thiết bị chặn và bound bị vi phạm. Với hàm mất mát hinge mà bản tái lập dùng để khớp số bài báo, bound đúng nhưng lớn hơn ACE hàng chục đến hàng trăm lần, và lớn hơn cả bound tầm thường “lỗi ≤ 1”.

**Thiết kế.** E9 chạy AKLO và ITOL trên syn1–syn4, 50 nhiệm vụ, 10 hạt giống, hai chế độ meta loss cho phân loại: `squared` (đúng Mô tả Mục 6) và `hinge` (lựa chọn của bản tái lập). Với mỗi mẫu, chúng tôi ghi lại dự báo hiện tại, dự báo siêu mô hình, dự báo hỗn hợp, $\alpha$, các hàm mất mát thành phần, và tính:
- ACE thực tế;
- mất mát của dự báo hỗn hợp (hinge/tuyệt đối);
- mất mát “ủy ban” $C_t$ (Jensen);
- $CE_t$ của định lý;
- bound đầy đủ của Định lý 1 (cách đọc theo chứng minh);
- AUC của từng đại lượng trong việc phát hiện mẫu bị lỗi;
- tỉ lệ nhiệm vụ mà $CE_t \le$ bound.

**Kết quả chính** (syn1, 50 nhiệm vụ, trung bình 10 hạt giống; bảng đầy đủ ở Phụ lục A):

| Meta loss | ACE | Mất mát hỗn hợp | Mất mát ủy ban | $CE_t$ / mẫu | Bound / mẫu | Bound / ACE | Bound / tầm thường | AUC của $CE_t$ | Tỉ lệ $e>1$ | Bound bao phủ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bình phương (bài báo) | 23,4% | 6,39 | 8,73 | 2.565,47 | 2.382,24 | 10.172× | 2.382× | 0,396 | 94,8% | 5,1% |
| Hinge (bản tái lập) | 17,1% | 6,62 | 8,58 | 8,58 | 18,06 | 106,6× | 18,1× | 0,956 | 12,9% | 100% |

Đọc bảng:

- **Với meta loss bình phương**, trong cấu hình không chiếu $R$ của bài báo, trên syn1 bound của định lý **không bao phủ** 94,9% nhiệm vụ. Đây không phải “bound lỏng”; đây là một **phản ví dụ về tính áp dụng**: $CE_t$ thực tế lớn hơn vế phải. Nguyên nhân đúng như phân tích: $e$ vượt 1 ở 94,8% mẫu (giá trị lớn nhất trong một run lên tới 258.746), làm bước $e^2 \le e$ trong chứng minh sai; regret thực tế lớn hơn bound regret 1.085 lần. Và ngay cả $CE_t$ cũng lớn hơn ACE khoảng 11.000 lần, với AUC 0,396 — nó **xếp hạng sai** mẫu đúng/sai. Trên syn2, tỉ lệ không bao phủ là 65,9%; trên syn3/syn4 là 16,5%/7,8%. Mức độ phụ thuộc dữ liệu, nhưng hiện tượng không biến mất. Khi chiếu $R=1$ (chế độ của Y2), $e_{\max}$ giảm còn khoảng 9,6, bound bao phủ 100%, nhưng ACE là 31–33% — bound đúng nhưng thuật toán kém. Vậy nguyên nhân không chỉ là bình phương; đó là **sự kết hợp** của bình phương với việc không chiếu $R$.
- **Với meta loss hinge**, bound bao phủ 100% nhiệm vụ trên syn1/syn2 (83,5%/92,2% trên syn3/syn4), nhưng lớn hơn ACE 106,6 lần và lớn hơn bound tầm thường “lỗi ≤ 1” 18,1 lần. Một bảo đảm mà mọi cấu hình đều thỏa một cách hiển nhiên thì không có nội dung. AUC 0,956 cho thấy hinge là một đại lượng cùng chiều với lỗi, nhưng bound vẫn quá lỏng để dùng.
- **ITOL** (không dùng kiến thức cũ) đạt ACE 37,5% trên cùng stream. AKLO tốt hơn thật, nhưng định lý không phải là thứ giải thích mức tốt hơn đó: bound của nó lớn hơn ACE của cả hai phương pháp.
- **Bound bị chi phối bởi oracle/regret, không phải ACE.** Với bình phương, expert oracle chiếm 99,4% bound; với hinge, regret chiếm 75,8% (xem `e9_anatomy.png`). Số hạng oracle tốt hơn (bộ dự báo hiện tại) chỉ 0,00018 mỗi mẫu, trong khi bound là 18,06 (hinge) hoặc 2.382,24 (bình phương). Bound lớn hơn oracle tốt hơn khoảng 102.000 lần (hinge) hoặc 13,5 triệu lần (bình phương). Vì vậy bound không thể chứng minh rằng kiến thức cũ giúp ích; nó chỉ chặn một tổng có một số hạng rất tệ.

**Hình.** `reports/critique/figures/e9_scale_syn1.png` (bản syn1 dành cho poster), `e9_scale.png` (bốn panel syn1–syn4 cho phụ lục), `e9_scatter.png` (phân tán theo từng nhiệm vụ), và bảng đầy đủ trong `reports/critique/results.md`.

**Kết luận cho Y1.** Định lý 1 hoặc (i) sai trong cấu hình bài báo mô tả (meta loss bình phương, không chiếu $R$; bound bị vi phạm ở 94,9% nhiệm vụ syn1), hoặc (ii) đúng nhưng rỗng (hinge, nơi bound lớn hơn ACE 106,6 lần và lớn hơn bound tầm thường 18,1 lần). Không có cách đọc nào biến nó thành một bảo đảm có ý nghĩa cho ACE. Đây là lỗ hổng lý thuyết trung tâm: bài báo dùng định lý để giải thích “vì sao kiến thức tích lũy giúp ích”, nhưng định lý không nói về đại lượng mà bài báo đo.

### 4.2. Y2 — Cái giá của việc thỏa mãn định lý: chế độ “đúng lý thuyết” làm ACE tăng 1,6–2,2 lần

**Phát biểu.** Các giả thiết của Định lý 1 không phải là trang trí: chúng định nghĩa một **chế độ vận hành** khác với thuật toán trong Mục 6. Khi ta thật sự thỏa mãn chúng — chiếu vào quả cầu $\|w\|\le R$, dùng $\eta_i=1/(i\lambda)$, dùng meta loss bị chặn — độ chính xác giảm mạnh. Và không có giá trị $R$ nào vừa làm bound có nghĩa vừa giữ được độ chính xác.

**Thiết kế.** E10 có ba phần:
1. **Kiểm toán giả thiết** trên các run E9: đo $e_{\max}$, tỉ lệ $e>1$, chuẩn trọng số, so sánh $\lambda$ và $\eta$ của định lý với giá trị Mục 6.
2. **Quét $R$** với chế độ trung thành định lý: chiếu $\|w\|\le R$, $\eta_i=1/(i\lambda)$, $\lambda=(K/R)\sqrt{(\log m+1)/m}$, meta loss `clipped_squared` (bị chặn trong $[0,1]$), $R \in \lbrace 1,2,5,10,25,45\rbrace $, 50 nhiệm vụ, 10 hạt giống.
3. **Ablation A–F** trên syn1 để tách nguyên nhân, suy trực tiếp từ factorial 2⁴ (10 hạt giống): (A) Mục 6 + bình phương; (B) Mục 6 + clipped; (F) Mục 6 + hinge (tham chiếu); (C) định lý + bình phương; (D) định lý + clipped; (E) định lý + hinge.

**Kết quả chính** (syn1, 50 nhiệm vụ, trung bình 10 hạt giống; bảng đầy đủ ở Phụ lục A):

| Cấu hình | ACE | Bound / mẫu | Ghi chú |
| --- | ---: | ---: | --- |
| Mục 6, hinge (bản tái lập) | 17,1% | 18,06 | Không thỏa giả thiết; bound rỗng |
| Mục 6, bình phương (bài báo) | 23,4% | 2.382,24 | Không thỏa giả thiết; bound sai |
| P=on, H=on, $\lambda=0{,}001$, bình phương | 20,1% | 1,24 | Coverage 100% thực nghiệm; vi phạm $\lambda$ và loss bị chặn |
| Định lý, bình phương, $R=1$ (factorial) | 31,3% | 1,27 | Gần thỏa giả thiết; bound đúng nhưng ACE tệ |
| Định lý, clipped, $R=1$ | 37,0% | 0,88 | Thỏa giả thiết; bound chặt nhưng ACE tệ |
| Định lý, clipped, $R=5$ | 37,1% | 2,00 | Thỏa giả thiết; ACE không đổi, bound lỏng hơn |
| Định lý, clipped, $R=45$ | 37,1% | 13,27 | Thỏa giả thiết; ACE không đổi, bound rỗng |

Ghi chú: các dòng $R=5$ và $R=45$ dùng $\lambda$ cố định (`e10-rsweep`) để tách tác động của $R$; bảng quét $R$ đầy đủ với $\lambda_{\text{thm}}(R)$ nằm ở Phụ lục A.3.

Ablation trên syn1:

| Biến thể | ACE |
| --- | ---: |
| A. Mục 6 + bình phương | 23,40% |
| B. Mục 6 + clipped | 48,50% |
| F. Mục 6 + hinge | 17,09% |
| C. Định lý + bình phương | 31,25% |
| D. Định lý + clipped | 37,04% |
| E. Định lý + hinge | 35,51% |

Về giả định độ dài nhiệm vụ: thay đổi hệ số giả định $m_t$ từ 0,25× đến 4× chỉ làm ACE đổi từ 16,94% đến 17,18% trên syn1 hinge (dưới 1,5%) và từ 1,612 đến 1,638 trên syn3 bình phương (dưới 1,6%; đây là loss phù hợp cho hồi quy). Nói cách khác, thuật toán **không cần** biết đúng $m_t$ trong thực tế, dù định lý cần. Đây là một nghịch lý: giả thiết “không biết $m_t$” không được giải quyết về mặt lý thuyết, nhưng cũng không phải là yếu tố tạo ra hiệu năng; lịch $\epsilon$ gần như không có tác dụng vì loss bình phương quá lớn làm trọng số mũ bão hòa.

Đọc bảng:

- **Không có $R$ tốt.** $R=1$ cho bound gần như chặt ($0{,}88$ mỗi mẫu, nhỏ hơn 1 — lần đầu tiên bound có nội dung), nhưng ACE 37,0%, cao hơn baseline bình phương (23,4%) 1,6 lần. Tăng $R$ lên 5 hay 45 **không cải thiện ACE** (vẫn 37,0–37,1%) mà chỉ làm bound lỏng hơn (2,00 và 13,27). Đây là kết quả của R sweep sạch (giữ $\lambda$ cố định); nếu thay đổi cả $\lambda$ theo $R$ như định lý, ACE còn tệ hơn. Vì vậy $R$ không phải là một núm vặn giúp thuật toán tốt lên; nó chỉ là một giả thiết để bound có nghĩa.
- **Clipping là nguyên nhân lớn.** Cùng Mục 6, đổi bình phương sang clipped làm ACE từ 23,40% lên 48,50%. Clipping làm mất thông tin phân biệt giữa các chuyên gia: hai mô hình cùng sai lớn đều có $e=1$, nên trọng số mũ không còn ưu tiên mô hình tốt hơn. Đây là một mâu thuẫn cơ bản: giả thiết bị chặn **cần thiết cho chứng minh**, nhưng **phá hủy cơ chế học**.
- **Chiếu $R$ làm bound đúng nhưng không làm thuật toán tốt lên.** Định lý + bình phương + $R=1$ cho 31,3% ACE và bound 1,27 (bao phủ 100%); tức khi chiếu, bình phương không còn phá bound, nhưng độ chính xác vẫn kém Mục 6 hinge (17,1%) gần gấp đôi. Vậy không thể “sửa” Y1 bằng cách chỉ đổi loss; cái giá nằm ở chính chế độ vận hành của định lý.
- **Lịch $\eta_i$ cũng góp phần.** Cùng clipped, Mục 6 cho 48,50%, định lý cho 37,04% — lịch chậm của định lý tốt hơn clipping thuần, nhưng vẫn kém xa hinge Mục 6. Không có biến thể nào vừa thỏa giả thiết vừa đạt 17,1%.

**Phân rã theo từng giả thiết.** Khi tách 4 yếu tố trong một factorial 2⁴ (Mục 4.5.3), Shapley cho thấy $\lambda$ theorem (+10,6 điểm) và loss bị chặn (+10,5) là hai giả thiết đắt nhất; chiếu $R$ cộng +5,8; ngược lại, lịch $\eta$ giãn **giảm** ACE 13,3 điểm. Vì vậy câu “thuật toán kém đi khi thỏa định lý” đúng cho **gói cả bốn giả thiết**, nhưng không đúng cho từng giả thiết riêng lẻ. Đây là lý do phải tách giả thiết thay vì gộp thành một nhãn “theorem” như ablation cũ.

**Kết luận cho Y2.** Định lý mô tả một chế độ vận hành mà bài báo không chạy, và khi chạy đúng chế độ đó, ACE tăng từ 23,4% (baseline bình phương của bài báo) lên 37,0% — gấp 1,6 lần; so với baseline hinge tốt nhất (17,1%) thì hơn gấp đôi. Đây là một dạng “lỗ hổng giữa lý thuyết và thực nghiệm” mạnh hơn một bound lỏng: lý thuyết không chỉ không giải thích được thành công; nó còn **dự đoán một thuật toán kém hơn** thuật toán thực tế. Điểm tốt nhất có coverage 100% (20,1% ACE, bound 1,24) lại vi phạm $\lambda$ và loss bị chặn — tức cấu hình thực dụng tốt nhất không phải cấu hình mà định lý bảo đảm.

### 4.3. Y3 — AKLOMS không nén được tri thức: tập phủ gần như đầy đủ, bound lỏng hơn, và chạy chậm hơn

**Phát biểu.** AKLOMS được thiết kế để giảm số mô hình trong siêu dự báo khi số nhiệm vụ lớn. Nhưng (i) trong vùng $\tau$ mà hiệu năng còn giữ được, tập phủ chứa gần như toàn bộ tri thức; (ii) bound của Hệ quả 1.2 lỏng hơn Định lý 1; (iii) tiêu chí phủ dựa trên dự báo, không phải mất mát, nên với hàm mất mát bình phương nó không phủ được chuỗi mất mát; (iv) chi phí kiểm tra phủ là $O(t)$ mỗi mẫu, làm AKLOMS chạy **chậm hơn** AKLO.

**Thiết kế.** E11 chạy AKLOMS trên syn1 và syn2, 50 nhiệm vụ, 5 hạt giống, $\tau \in \lbrace 0, 0{,}1, 0{,}3, 1, 3, 10, 20, 30, 50, 70, 100\rbrace $, hai meta loss (hinge và bình phương), có và không có khởi động lại. Một thí nghiệm thời gian riêng (100 nhiệm vụ) tắt việc ghi dự báo của toàn bộ thành viên để đo chi phí thật của thuật toán.

**Kết quả chính** (syn1, 50 nhiệm vụ, 5 hạt giống; bảng đầy đủ ở Phụ lục A):

| $\tau$ | Tỉ lệ phủ | ACE (hinge) | ACE (bình phương) | Restarts / nhiệm vụ |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 98,0% | 17,08% | 23,89% | 0,00 |
| 1 | 98,0% | 17,20% | 23,80% | 1,06 |
| 10 | 94,9% | 17,58% | 23,98% | 1,36 |
| 30 | 83,6% | 19,01% | 25,11% | 1,19 |
| 70 | 63,7% | 23,57% | 29,59% | 1,07 |
| 100 | 50,9% | 27,11% | 33,50% | 1,05 |

So sánh bound (tỉ số trên $CE$, trung bình 5 hạt giống):

| $\tau$ | C1.2/CE (hinge) | T1/CE (hinge) | C1.2/CE (bình phương) | T1/CE (bình phương) |
| ---: | ---: | ---: | ---: | ---: |
| 0,1 | 6,05 | 2,92 | 0,75 | 0,73 |
| 1 | 6,44 | 2,81 | 0,75 | 0,73 |

Với meta loss bình phương ở $\tau=100$: thuật toán giữ 50,9% mô hình, nhưng packing trong không gian mất mát là 100%; **45,7%** các cặp mô hình là “gần dự báo nhưng xa mất mát” trên syn1 (54,8% trên syn2). Đây là bằng chứng định lượng cho lỗi không gian phủ.

Thời gian (syn1, 100 nhiệm vụ, 100 mẫu/nhiệm vụ, không ghi thành viên):

| $\tau$ | Giây / nhiệm vụ | Tỉ lệ phủ |
| ---: | ---: | ---: |
| 0 | 0,0256 | 99% |
| 0,1 | 0,0421 | 99% |
| 1 | 0,0366 | 99% |
| 10 | 0,0464 | 95% |
| 30 | 0,0399 | 84% |
| 100 | 0,0370 | 50% |

Các số tuyệt đối phụ thuộc máy; điều đáng đọc là **tỉ lệ**: $\tau>0$ chậm hơn $\tau=0$ khoảng 1,4–1,8 lần trên syn1 (1,4–1,7 lần trên syn2), dù ở $\tau=100$ tập phủ chỉ còn một nửa.

Đọc bảng:

- **Không có nén ở vùng hiệu năng tốt.** Với $\tau \le 3$, tập phủ vẫn giữ 97,8–98,0% mô hình; $\tau=10$ còn 94,9%; $\tau=30$ còn 83,6%; $\tau=100$ còn 50,9%, nhưng ACE tăng từ 17,1% lên 27,1% (hinge) hoặc 23,8% lên 33,5% (bình phương) — một cái giá quá lớn cho việc giảm một nửa số mô hình. Bài báo nói “giảm còn 20–30% mà mất rất ít hiệu năng”; chúng tôi không tái hiện được vùng đó.
- **Với hinge, bound của Hệ quả 1.2 lỏng hơn Định lý 1.** Ở $\tau=0{,}1$ và $1$, C1.2/CE là 6,05–6,44, còn T1/CE là 2,81–2,92; tức C1.2 lỏng hơn T1 khoảng 2,1–2,3 lần. Con số này dùng $|\Lambda_t|$ làm surrogate cho $N(\tau,S_t)$; vì $|\Lambda_t| \le N(\tau,S_t)$ theo định nghĩa, tỉ số thật còn **lớn hơn**, tức bound còn lỏng hơn. Nguyên nhân: số hạng $2\sqrt{N\log N\sum\alpha}$ lớn hơn $\sqrt{2\log(t-1)\sum\alpha}$ khi $N$ gần $t$. “Cải tiến” chỉ có lợi nếu $N$ nhỏ hơn khoảng $\log(t-1)/4$, nhưng trong thực nghiệm $N$ gần như bằng $t$.
- **Với bình phương, cả hai bound đều bị vi phạm.** C1.2/CE là 0,75 và T1/CE là 0,73 ở $\tau=0{,}1$ và $1$; cả hai nhỏ hơn 1, tức $CE$ thực tế lớn hơn bound. Điều này nhất quán với Y1: trong cấu hình không chiếu $R$, bình phương phá vỡ giả thiết bị chặn, và mọi bound dựa trên nó đều không còn đúng.
- **Phủ dự báo không phủ mất mát.** Với bình phương, 45,7% cặp mô hình (syn1) và 54,8% (syn2) gần nhau về dự báo nhưng xa nhau về mất mát ở $\tau=100$. Đây là lỗi của tiêu chí $\tau$, không phải của việc chọn $\tau$ chưa tốt.
- **Restart không cần thiết cho hiệu năng.** Bỏ khởi động lại (giữ $E$ và $\beta$, chỉ thêm hàng 0 cho thành viên mới) cho ACE gần như y hệt: chênh lệch dưới 0,1 điểm phần trăm ở mọi $\tau$ trên syn1 và syn2. Vậy restart là một chi tiết chưa được lý thuyết hóa, nhưng không phải nguồn gốc của hiệu năng.
- **Chạy chậm hơn, không nhanh hơn.** $\tau>0$ chậm hơn $\tau=0$ khoảng 1,4–1,8 lần trên syn1 (1,4–1,7 lần trên syn2), vì mỗi mẫu phải dự báo toàn bộ tri thức để kiểm tra phủ. Ở $\tau=100$, dù tập phủ chỉ còn 50%, thời gian vẫn cao hơn $\tau=0$. Bài báo nói chi phí so sánh “gần như không đáng kể”; trong một hiện thực vector hóa, nó là chi phí lớn nhất.

**Kết luận cho Y3.** AKLOMS không phải là một “cải tiến hiệu quả” trong vùng thực nghiệm của bài báo: nó không nén được nhiều (98% mô hình vẫn được giữ ở $\tau \le 1$), bound không chặt hơn (với hinge, C1.2 lỏng hơn T1 khoảng 2,1–2,3 lần; với bình phương, cả hai bound đều bị vi phạm), tiêu chí phủ sai không gian (45,7–54,8% cặp “gần dự báo, xa mất mát”), và chi phí kiểm tra làm nó chậm hơn. Đây là một lỗ hổng về **tính phức tạp và tính tổng quát**, không chỉ về bound.

### 4.4. Hai điểm yếu cho poster

Nhóm đã chọn **Y1 và Y2** cho poster. Hai điểm này kể một câu chuyện liền mạch: Y1 nói định lý chặn một đại lượng khác với sai số được báo cáo; Y2 nói ngay cả khi ép thuật toán vào đúng giả thiết của định lý, cái giá về độ chính xác là quá lớn, và không phải mọi giả thiết đều đắt như nhau. Cặp này cho phép poster có hai hình lớn — “confidence paradox” và “Shapley + ablation” — và một thông điệp thống nhất: **bảo đảm của định lý không phải là bảo đảm cho hiệu năng thực tế**.

Y3 (AKLOMS không nén được tri thức) vẫn là một điểm yếu đã được chứng minh đầy đủ; nó được mô tả trong tài liệu này và trong `README.md`, theo quy định của đồ án khi có nhiều hơn hai điểm yếu. Nếu sau này poster cần thêm một hình về chi phí/tính phức tạp, Y3 là nguồn sẵn có.

### 4.5. Năm hình mở rộng cho poster

Năm hình dưới đây được sinh bởi `scripts/make_critique_report.py` và nằm trong `reports/critique/figures/`.

#### 4.5.1. `e9_confidence.png` — nghịch lý tự tin

Chia mẫu thành 10 decile theo $|k_t(x)|$ (độ tự tin của siêu dự báo), rồi đo ACE thật và $CE_t$ của định lý trong từng decile. Trên syn1:

- Với meta loss bình phương: ACE giảm từ **38,5%** ở decile thấp nhất xuống **9,7%** ở decile 8, rồi tăng lại 22,8% ở đuôi; $CE_t$ tăng từ **6,7** lên **21.537** — gấp khoảng **3.200 lần**.
- Với hinge: ACE giảm từ **43,1%** xuống **5,7%**, còn $CE_t$ chỉ tăng từ **4,4** lên **42,7** — khoảng **10 lần**.
- Ở decile tự tin nhất, $CE_t$ của bình phương lớn hơn hinge **504 lần** (21.537 so với 42,7), trong khi ACE gần như nhau (22,8% so với 22,3%).

Đây là hình trực tiếp cho Y1: định lý phạt độ lớn dự báo, không phạt dấu; càng tự tin, loss của định lý càng lớn trong khi sai số thật lại giảm (trên syn1). Trên syn2 đối kháng, ACE gần như phẳng nhưng $CE_t$ vẫn bùng nổ — càng cho thấy loss của định lý không theo sai số thật.

#### 4.5.2. `e9_anatomy.png` — giải phẫu bound

Hình 100% stacked bar cho thấy bound được cấu thành từ đâu:

| Bộ / meta loss | Expert oracle | Current oracle | Regret |
| --- | ---: | ---: | ---: |
| syn1 / hinge | 24,25% | 0,001% | **75,75%** |
| syn1 / bình phương | **99,43%** | 0,000% | 0,57% |
| syn2 / hinge | 22,14% | 0,002% | **77,86%** |
| syn2 / bình phương | **98,53%** | 0,000% | 1,47% |

Với bình phương, bound gần như chính là oracle chuyên gia; với hinge, bound bị chi phối bởi regret. Trong cả hai trường hợp, **ACE không phải là thành phần chính** — nó nhỏ hơn bound hàng chục đến hàng nghìn lần. Hình này trả lời câu hỏi “bound đang đo cái gì?”: nó đo oracle/regret, không đo hiệu năng của dự báo hỗn hợp.

#### 4.5.3. `e10_attribution.png` — Shapley + ablation A–F

Hình gồm hai panel:
- trái: Shapley của 4 yếu tố P, Λ, H, B (đơn vị ΔACE);
- phải: ACE tuyệt đối của 6 biến thể ablation A–F, suy trực tiếp từ factorial 10 hạt giống.

Shapley trên syn1:

| Yếu tố | Shapley (điểm ACE) |
| --- | ---: |
| P — chiếu $R$ | **+5,8 ± 0,6** |
| Λ — $\lambda$ | **+10,6 ± 1,5** |
| H — lịch $\eta$ | **−13,3 ± 3,2** |
| B — loss bị chặn | **+10,5 ± 1,6** |
| **Tổng** | **+13,6** |

Baseline (paper) = **23,4%** ACE; full theorem = **37,0%** ACE. Điều bất ngờ: **lịch $\eta$ giãn làm ACE giảm** (đóng góp âm), trong khi $\lambda$ theorem và clipping là hai giả thiết đắt nhất. Với hinge, tương tác rõ: khi $\eta$ hằng, hinge tốt hơn bình phương **6,5 điểm**; khi $\eta$ giãn, hinge lại tệ hơn **5,5 điểm**.

Ablation A–F (10 hạt giống):

| Biến thể | ACE | bound/m | coverage |
| --- | ---: | ---: | ---: |
| A. Section6 · squared | 23,40% | — | — |
| B. Section6 · clipped | 48,50% | — | — |
| F. Section6 · hinge | **17,09%** | — | — |
| C. Theorem · squared | 31,25% | 1,27 | 100% |
| D. Theorem · clipped (full) | 37,04% | 0,88 | 100% |
| E. Theorem · hinge | 35,51% | 1,18 | 100% |

F là **Section6-hinge**, cấu hình thực dụng tốt nhất (17,1% ACE); vì không chiếu, bound tại $R=1$ không có hiệu lực. Bound không chiếu của F là 18,06 — lớn hơn bound tầm thường 18 lần và do đó rỗng, dù coverage 100% (xem bảng Y2). D là full theorem, bound chặt nhất (0,88) nhưng ACE 37,0%. Không có biến thể nào vừa thỏa đủ bốn giả thiết vừa đạt ACE thấp.

#### 4.5.4. `e10_tradeoff.png` — paired dot plot cho 9 cấu hình

Hình gồm hai panel chia sẻ trục y:
- trái: ACE của từng cấu hình;
- phải: bound/m của cùng cấu hình.

Mỗi hàng là một cấu hình coverage 100%, sắp theo ACE tăng dần; màu biểu thị meta loss (xanh dương = squared, cam = clipped, xanh lá = hinge). Full theorem được đánh dấu sao, cấu hình tốt nhất được đánh dấu kim cương. Baseline là hàng riêng ở trên, với bound 2.369 **ngoài trục** và coverage 1,2%.

Cách đọc:
- **Full theorem**: ACE **37,0%**, bound **0,88** — bound chặt nhất nhưng ACE cao.
- **Tốt nhất coverage 100%**: P=on, $\lambda=0{,}001$, H=on, squared — ACE **20,1%**, bound **1,24**. Điểm này tốt hơn baseline trên cả hai trục, nhưng **vi phạm $\lambda$ và loss bị chặn**; nó không phải là cấu hình mà định lý bảo đảm.
- Các cấu hình còn lại nằm giữa hai cực: P1·L0·H1·hinge (27,8%/1,06), P1·L1·H1·squared (31,2%/1,27), P0·L1·H1·squared (31,3%/1,27), P1·L0·H1·clipped (32,0%/0,91), P0·L1·H1·hinge (35,5%/1,18), P1·L1·H1·hinge (35,5%/1,18), P0·L1·H1·clipped (37,1%/0,89).
- **Baseline**: ACE 23,4% nhưng bound 2.369 và coverage 1,2% — bound gần như vô dụng.

Hình này thay cho scatter cũ vì mỗi cấu hình có một hàng riêng, không chồng điểm, không cần trục log và không cần đường Pareto. Kết luận vẫn là: chỉ cấu hình thỏa **đồng thời cả bốn giả thiết** mới có bound đúng; cấu hình cho ACE thấp hơn baseline thì vi phạm ít nhất một giả thiết.

#### 4.5.5. `e10_rsweep.png` — R chỉ làm bound lỏng hơn

Hai panel dọc, chung trục $R \in \{1,2,5,10,25,45\}$:
- panel trên: ACE gần như phẳng ở **37,0–37,1%** (Δ < 0,25 điểm);
- panel dưới: bound/m tăng từ **0,88** lên **13,27** (khoảng 15 lần).

Kết luận: tăng $R$ không cải thiện ACE, chỉ làm bound lỏng hơn. $R$ không phải là một núm vặn giúp thuật toán tốt lên; nó chỉ là một giả thiết để bound có nghĩa. Đây là lý do hình R sweep được tách riêng khỏi hình trade-off.

---

## 5. Ba hướng phát triển

Mỗi hướng gắn trực tiếp với một điểm yếu đã nêu, theo yêu cầu của đồ án.

### 5.1. Từ Y1: một bảo đảm cho đúng đại lượng được triển khai

Vấn đề gốc của Y1 là định lý chặn $CE_t$, không chặn ACE. Hướng sửa có ba lựa chọn:

1. **Chứng minh một bất đẳng thức nối $CE_t$ với ACE**, có tính đến biên (margin) và dấu. Ví dụ, với hinge loss, $\mathrm{ACE} \le D_t \le C_t$; nhưng $C_t$ dùng $\ell$ cho cả hai thành phần, không phải $e$. Cần một bound dạng
   $$
   \mathrm{ACE} \le \sum_i \alpha_i \ell_{t,i}(k_t) + (1-\alpha_i)\ell_{t,i}(f_t) - \text{margin term},
   $$
   và một định lý mới cho $C_t$ khi cả hai thành phần dùng cùng một hàm mất mát lồi. Đây là hướng “làm cho đại lượng được chặn trùng với đại lượng được đo”.
2. **Đổi mục tiêu tối ưu**: thay vì trộn dự báo rồi đo 0/1, tối ưu trực tiếp một hàm mất mát lồi của dự báo hỗn hợp (ví dụ logistic loss), rồi dùng một bound PAC-Bayes cho 0/1. Khi đó định lý nói về đúng bộ dự báo được triển khai.
3. **Báo cáo cả hai**: nếu giữ $CE_t$ làm đại lượng trung gian, bài báo nên báo cáo kèm $D_t$ và ACE, và chứng minh khoảng cách $CE_t - D_t$ bị chặn bởi một số hạng phụ thuộc vào biên và số chuyên gia. Hiện tại bài báo chỉ báo cáo ACE, nên người đọc không thấy khoảng cách.

Hướng này có thể kiểm chứng bằng một thí nghiệm đơn giản: chạy cùng thuật toán, báo cáo $CE_t$, $C_t$, $D_t$, ACE, và kiểm tra xem bound mới có bao phủ ACE hay không. E9 đã cung cấp đúng bốn đại lượng này; một bound mới chỉ cần vượt qua bài kiểm tra bao phủ trên cùng dữ liệu.

### 5.2. Từ Y2: lý thuyết cho chế độ không cần biết trước độ dài và không cần hàm mất mát bị chặn

Y2 cho thấy ba giả thiết gây khó: $m_t$ biết trước, $R$ cố định, và $e \in [0,1]$. Hướng sửa:

1. **Lịch anytime**: dùng doubling trick hoặc một lịch $\epsilon_i$ không phụ thuộc $m_t$, ví dụ $\epsilon_i = \sqrt{\log(t-1)/(2i)}$ khi $\alpha_i=1$, và khởi động lại ở các mốc $2^k$. Cần chứng minh regret tăng thêm không quá một hằng số log. Thực nghiệm E10 cho thấy thay đổi giả định $m_t$ 4× chỉ làm ACE đổi dưới 2%, nên một lịch anytime có thể không mất mát gì trên dữ liệu này — nhưng cần một định lý.
2. **Tự điều chỉnh $R$**: thay vì một $R$ cố định, dùng một bound phụ thuộc vào chuẩn quan sát được (self-bounding) hoặc một quả cầu thích nghi. Có thể dùng kỹ thuật “online mirror descent with adaptive radius” để không phải chọn $R$ trước.
3. **Hàm mất mát bị chặn nhưng vẫn phân biệt**: clipping làm mất thông tin (Ablation B: ACE 48,50%). Một hàm mất mát bị chặn tốt hơn là **truncated hinge** hoặc **logistic loss** với nhiệt độ phù hợp, vẫn giữ được gradient và không bão hòa quá sớm. Cần một phân tích regret cho hàm mất mát bị chặn nhưng không làm mất thứ tự giữa các chuyên gia.

Hướng này có thể kiểm chứng bằng cách chạy lại E10 với lịch anytime và truncated hinge, so sánh ACE và bound coverage với bảng hiện tại.

### 5.3. Từ Y3: tập phủ trong không gian mất mát và phân tích có tính đến khởi động lại

Y3 cho thấy tập phủ dựa trên dự báo không phủ được mất mát, và chi phí kiểm tra phủ là $O(t)$. Hướng sửa:

1. **Xây tập phủ trên mất mát** thay vì dự báo: lưu, cho mỗi mô hình, một vectơ mất mát trên một tập đại diện (hoặc một sketch), và thêm mô hình khi vectơ mất mát cách xa tập phủ. Với bình phương, có thể dùng một bất đẳng thức
   $$
   |e_p - e_q| \le |p-q|\cdot(2|y| + |p| + |q|)
   $$
   để chặn mất mát bằng dự báo và độ lớn nhãn; khi đó tiêu chí dự báo có thể được hiệu chỉnh theo $|y|$ và chuẩn trọng số. Đây là một sửa nhỏ nhưng có cơ sở.
2. **Cấu trúc dữ liệu lười** cho việc kiểm tra phủ: thay vì duyệt toàn bộ $t-1$ mô hình mỗi mẫu, dùng một cây tìm kiếm hoặc một bảng băm theo dự báo, để chi phí kiểm tra gần $O(\log t)$ hoặc $O(|\Lambda_t|)$. Khi đó việc giảm $|\Lambda_t|$ mới thật sự giảm thời gian.
3. **Phân tích có restart**: thêm số hạng cho số lần khởi động lại và mất mát do reset vào bound, hoặc chứng minh rằng restart là không cần thiết (E11 cho thấy bỏ restart không làm ACE xấu đi). Nếu bỏ restart mà vẫn giữ được bound, thuật toán đơn giản hơn và lý thuyết sạch hơn.

Hướng này có thể kiểm chứng bằng E11: thay `cover_mismatch` hiện tại bằng một cover trong không gian mất mát, đo lại tỉ lệ phủ, ACE, bound và thời gian.

---

## 6. Thiết lập thực nghiệm và khả năng tái lập

### 6.1. Dữ liệu và mô hình

- **syn1, syn2**: phân loại, 200 nhiệm vụ (100 nhiệm vụ từ D1, 100 từ D2), 100 mẫu mỗi nhiệm vụ, hai đặc trưng. syn1 thay đổi cả phân phối biên và hàm nhãn; syn2 giữ nguyên phân phối biên nhưng đảo nhãn ở D2 (đối kháng).
- **syn3, syn4**: hồi quy, cùng cấu trúc; syn4 là phiên bản đối kháng của syn3.
- **Landmine, Spam, London**: ba bộ thực, dùng trong giai đoạn 1; giai đoạn 2 dùng chủ yếu syn1–syn4 cho các phép đo lý thuyết, vì cần giải bài toán oracle $w^\star$ trong không gian hai chiều. Các kết luận lý thuyết không phụ thuộc vào ba bộ thực; các bộ thực được dùng để kiểm tra tính tổng quát của điểm mạnh (xem Phụ lục B).
- **Mô hình**: tuyến tính, đúng như bài báo. Với phân loại, hinge loss cho bộ dự báo hiện tại; meta loss `squared` (theo bài báo) hoặc `hinge` (theo bản tái lập). Với hồi quy, absolute loss cho bộ dự báo hiện tại; meta loss `squared`.
- **Siêu tham số Mục 6**: $\eta=1$, $\lambda=0{,}001$, $\Delta\alpha=0{,}001$ cho phân loại; $\eta=0{,}05$, $\lambda=0{,}25$, $\Delta\alpha=0{,}001$ cho hồi quy. Đây là các giá trị bài báo nêu; bản tái lập dùng đúng.

### 6.2. Các hạt giống và thứ tự

- Dữ liệu và cách chia được cố định bởi `data_seed=0`; chỉ thứ tự nhiệm vụ và thứ tự mẫu thay đổi theo `seed`.
- E9, E10-theorem, E10-factorial, E10-rsweep: 10 hạt giống (0–9), 50 nhiệm vụ.
- E10-horizon, E11: 5 hạt giống (0–4), 50–100 nhiệm vụ.
- Ablation A–F được suy từ `e10_factorial` (10 hạt giống), không chạy một họ riêng.
- Lưu ý: E1 (giai đoạn 1, dùng cho các điểm mạnh) chạy 200 nhiệm vụ; E9 dùng 50 nhiệm vụ theo mô tả syn1 của bài báo. Vì vậy ACE tuyệt đối giữa Bảng 1 và bảng E9 không so sánh trực tiếp được; chỉ các tỉ số bound/ACE trong cùng một run là so sánh được. Sự khác biệt này không ảnh hưởng đến kết luận về bound.
- Mọi run đều ghi cấu hình đầy đủ vào JSON; có thể chạy lại bằng `python scripts/run_critique.py ...` với cùng tham số.

### 6.3. Theo dõi W&B

- Các run thực nghiệm được chạy cục bộ với `--no-wandb` để tránh chi phí khởi tạo W&B cho hàng trăm cấu hình; sau đó `scripts/log_critique_to_wandb.py` mở **một run W&B offline cho mỗi họ thực nghiệm**, ghi bảng run-level (mỗi dòng là một cấu hình × hạt giống) và các scalar trung bình. Tám run tổng hợp này đã được sync lên W&B; bản ghi chi tiết từng cấu hình nằm trong JSON.
- Thư mục `wandb/offline-run-*` chứa metadata, metric và bảng run-level; bản offline vẫn được giữ sau khi sync.
- `results/critique/<experiment>/<run>.json` là bản ghi chính, chứa cấu hình, summary và per-task records.
- Danh sách mã run, thư mục offline và URL W&B cho tám họ thực nghiệm nằm ở `reports/critique/wandb_runs.json`.
- Các thay đổi giai đoạn 2 nằm trên branch `empirical-demonstration`; commit và merge vào default branch trước khi nộp.

### 6.4. Mã và kiểm thử

- Mã phân tích: `src/aklo/critique.py` (phân rã surrogate → ACE, cover mismatch).
- Mã chạy: `scripts/run_critique.py` (E9/E10/E11, gồm `e9-confidence`, `e10-factorial`, `e10-rsweep`), `scripts/run_critique_all.ps1` (ma trận đầy đủ), `scripts/run_poster_experiments.ps1` (các hình poster), `scripts/make_critique_report.py` (bảng và hình), `scripts/log_critique_to_wandb.py` (tracking offline).
- Kiểm thử: `tests/test_critique.py` (9 test cho phép chiếu, lịch $\eta$, horizon, restart, phân rã, confidence bins, Shapley, `eta_lambda`); toàn bộ bộ test hiện có 106 test, chạy `python -m pytest -q`.
- Kiểm tra docstring: `python scripts/check_docstrings.py` báo không thiếu docstring.

### 6.5. Sai lệch so với bài báo

- **Meta loss**: bài báo nói bình phương; bản tái lập dùng hinge cho phân loại để khớp số (khoảng 12–17% thay vì 23–25%, tùy số nhiệm vụ). Đây không phải một chi tiết nhỏ: nó chính là bằng chứng cho Y1/Y2. Chúng tôi báo cáo cả hai chế độ, không che giấu.
- **Số nhiệm vụ**: bài báo nói 50 nhiệm vụ cho syn1 trong phần mô tả, nhưng Hình 3/7 dùng 200–400. Giai đoạn 1 dùng 200; E9 dùng 50 để so sánh với mô tả syn1 và để giữ bài toán oracle tractable; E11 dùng 50 để phân tích cover.
- **Landmine/Spam**: bản tái lập có sai lệch lớn so với bài báo (Landmine 30% so với 7,3%; Spam 20,9% so với 17,4%), do thiếu bias, cách lấy mẫu, và các quyết định tiền xử lý. Các sai lệch này được ghi trong `docs/paper_decisions.md`; chúng không ảnh hưởng đến các kết luận lý thuyết trên syn1–syn4.
- **Không có mã chính thức**: bài báo không cung cấp một kho mã công khai mà chúng tôi tìm thấy; vì vậy không có so sánh “chạy mã gốc” theo quy định reproduction. Đây là một hạn chế của việc tái lập; chúng tôi so sánh với mô tả trong bài báo và với số liệu công bố.

---

## 7. Kết luận

Bài báo đặt một bài toán hay, đề xuất một thuật toán đơn giản và có hiệu quả thực tế, và cung cấp một khung lý thuyết hấp dẫn. Nhưng khung lý thuyết đó có ba lỗ hổng lớn:

1. **Định lý không chặn đại lượng được báo cáo.** Nó chặn một trung bình có trọng số của hai hàm mất mát thay thế, không phải ACE của dự báo hỗn hợp. Với meta loss bình phương (và không chiếu $R$), bound bị vi phạm; với hinge, bound đúng nhưng rỗng.
2. **Các giả thiết của định lý không được thỏa mãn, và khi thỏa mãn thì thuật toán kém đi.** Chiếu $R$, lịch $\eta_i$, và meta loss bị chặn là một chế độ vận hành khác, làm ACE tăng 1,6–2,2 lần. Định lý không mô tả thuật toán đã chạy.
3. **AKLOMS không nén được tri thức trong vùng hiệu năng tốt.** Tập phủ gần như đầy đủ, bound lỏng hơn, tiêu chí phủ sai không gian, và chi phí kiểm tra làm nó chậm hơn.

Những lỗ hổng này không làm mất giá trị của AKLO như một phương pháp thực dụng. Chúng làm mất giá trị của **câu chuyện lý thuyết** mà bài báo kể: “kiến thức tích lũy giúp ích vì định lý X”. Câu chuyện đúng có thể là: “kiến thức tích lũy giúp ích vì cơ chế trọng số mũ và giảm $\alpha$ hoạt động tốt trên dữ liệu có cấu trúc; định lý hiện tại chưa giải thích được vì sao, và cần một định lý khác cho đúng đại lượng được triển khai”. Đó là một kết luận khiêm tốn hơn, nhưng trung thực hơn — và là hướng đi đúng cho một bài báo lý thuyết tiếp theo.

---

## 8. Gợi ý dàn ý poster (A2 dọc)

Phần này không phải là poster hoàn chỉnh; đây là dàn ý để người làm poster chọn nội dung. Poster nên có một câu chốt, hai cột cho hai điểm yếu, và một dải dưới cho điểm mạnh/hướng đi.

**Tiêu đề gợi ý:** “Khi định lý không đo cái thuật toán làm: phê phán lý thuyết của AKLO.”

**Câu chốt:** AKLO là một thuật toán học suốt đời có hiệu quả thực tế, nhưng định lý được bài báo dùng để giải thích nó chặn một đại lượng khác với sai số được báo cáo; khi ép thuật toán vào đúng giả thiết của định lý, cái giá về độ chính xác là quá lớn, và không phải mọi giả thiết đều đắt như nhau.

**Cột trái — Y1: Bảo đảm hoặc sai, hoặc rỗng.**
- Ba số: bound/ACE = 106× (hinge) và 10.172× (bình phương); bound bao phủ 5,1% nhiệm vụ với bình phương; AUC của $CE_t$ = 0,396 (tệ hơn tung đồng xu).
- Một câu: định lý chặn $CE_t$, không chặn ACE; với bình phương (không chiếu $R$), $CE_t$ lớn hơn ACE 10.172 lần và bound vi phạm ở 94,9% nhiệm vụ syn1; với hinge, bound đúng nhưng lớn hơn bound tầm thường 18×.
- Hình lớn: `figures/e9_confidence.png` — càng tự tin, ACE giảm nhưng $CE_t$ bình phương tăng 3.200 lần.
- Hình thang đo (bản poster): `figures/e9_scale_syn1.png` — bound 2.382/18,1 so với ACE 23,4%/17,1%; bản bốn panel `e9_scale.png` để phụ lục.
- Hình nhỏ: `figures/e9_anatomy.png` — bình phương bị oracle chi phối (99,4%), hinge bị regret chi phối (75,8%).

**Cột phải — Y2: Cái giá của việc thỏa mãn định lý.**
- Ba số: baseline 23,4% ACE → full theorem 37,0%; Shapley: $\lambda$ +10,6, loss bị chặn +10,5, chiếu $R$ +5,8, lịch $\eta$ −13,3; điểm tốt nhất có coverage 100% là 20,1% ACE nhưng vi phạm $\lambda$ và loss bị chặn.
- Một câu: không phải mọi giả thiết đều có hại — lịch $\eta$ giãn giúp giảm ACE; cái giá nằm ở $\lambda$, loss bị chặn và việc thỏa mãn đồng thời cả bốn giả thiết.
- Hình lớn: `figures/e10_attribution.png` — trái: Shapley từng giả thiết; phải: ablation A–F (gồm Section6-hinge).
- Hình nhỏ: `figures/e10_tradeoff.png` — paired dot plot 9 cấu hình coverage 100%; full theorem bound chặt nhất nhưng ACE cao.
- Hình phụ: `figures/e10_rsweep.png` — R chỉ làm bound lỏng hơn, không cải thiện ACE (để phụ lục nếu poster chật).

**Dải dưới — Điểm mạnh và hướng đi.**
- Ba điểm mạnh: (1) khung hai bộ dự báo có hiệu quả thực tế (syn1: 12,29% so với ITOL 37,05%); (2) chịu được syn2 đối kháng (10,72% so với TOL 37,82%); (3) đơn giản, một lượt, $\tau=0$ trùng AKLO.
- Ba hướng đi: (1) bound cho đúng dự báo hỗn hợp; (2) lịch anytime + $R$ thích nghi + loss bị chặn nhưng phân biệt; (3) cover trong không gian mất mát + cấu trúc lười + phân tích restart.
- Kết luận: giá trị thực dụng của AKLO không bị phủ nhận; điều bị phủ nhận là câu chuyện “định lý X giải thích thành công”. Cần một định lý khác cho đúng đại lượng được triển khai.

**Góc poster:** mã kho, lệnh tái lập, và link W&B trong `reports/critique/wandb_runs.json` (8 run tổng hợp đã sync).

---

## Phụ lục A. Bảng số liệu đầy đủ

Bảng đầy đủ cho mọi bộ dữ liệu, mọi hạt giống và mọi cấu hình nằm trong
[`results.md`](results.md). Dưới đây là các bảng chính được dùng trong bài.

### A.1. E9 — surrogate so với sai số thực (phân loại, 50 nhiệm vụ, 10 hạt giống)

| Bộ | Meta loss | ACE (%) | Hỗn hợp | Ủy ban | Surrogate | Bound/m | Bound/ACE | Bound/tầm thường | AUC | $e>1$ | $\beta e^2/e$ | Regret/bound | Bao phủ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| syn1 | hinge | 17,09 | 6,62 | 8,58 | 8,58 | 18,06 | 106,6 | 18,1 | 0,956 | 12,9% | 38,0 | 7,8 | 100% |
| syn1 | bình phương | 23,40 | 6,39 | 8,73 | 2.565,47 | 2.382,24 | 10.171,7 | 2.382,2 | 0,396 | 94,8% | 3.894,4 | 1.085,4 | 5,1% |
| syn1 | ITOL | 37,49 | 54,69 | 54,69 | 54,69 | – | – | – | 1,000 | 0% | – | – | – |
| syn2 | hinge | 16,86 | 3,67 | 5,04 | 5,04 | 12,08 | 71,9 | 12,1 | 0,957 | 13,9% | 24,8 | 3,6 | 100% |
| syn2 | bình phương | 42,24 | 7,63 | 9,33 | 640,65 | 637,67 | 1.465,3 | 637,7 | 0,542 | 94,2% | 951,1 | 104,8 | 34,1% |
| syn2 | ITOL | 38,40 | 35,48 | 35,48 | 35,48 | – | – | – | 1,000 | 0% | – | – | – |

### A.2. E9 — hồi quy (50 nhiệm vụ, 10 hạt giống)

| Bộ | Phương pháp | ACE | Hỗn hợp | Ủy ban | Surrogate | Bound/m | Bound/ACE | $e>1$ | Bao phủ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| syn3 | AKLO | 1,43 | 1,43 | 1,70 | 4,69 | 5,01 | 3,2 | 46,2% | 83,5% |
| syn3 | ITOL | 7,90 | 7,90 | 7,90 | 7,90 | – | – | 46,9% | – |
| syn4 | AKLO | 1,43 | 1,43 | 1,62 | 4,22 | 4,46 | 2,9 | 50,4% | 92,2% |
| syn4 | ITOL | 5,17 | 5,17 | 5,17 | 5,17 | – | – | 51,1% | – |

### A.3. E10 — quét $R$ với chế độ trung thành định lý

| $R$ | syn1 ACE (%) | syn1 Bound/m | syn1 Bound/ACE | syn1 Bao phủ | syn3 ACE | syn3 Bound/m | syn3 Bound/ACE | syn3 Bao phủ |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 37,03 | 0,88 | 2,4 | 100% | 1,01 | 1,05 | 1,0 | 100% |
| 2 | 36,56 | 1,17 | 3,2 | 100% | 1,00 | 1,31 | 1,3 | 100% |
| 5 | 35,00 | 2,07 | 6,0 | 100% | 1,02 | 2,13 | 2,1 | 100% |
| 10 | 34,09 | 3,55 | 10,5 | 100% | 1,12 | 3,55 | 3,2 | 100% |
| 25 | 39,67 | 7,90 | 20,2 | 100% | 1,69 | 7,84 | 4,7 | 100% |
| 45 | 44,21 | 13,64 | 31,1 | 100% | 2,37 | 13,53 | 5,8 | 100% |
| 1 (bình phương) | 31,10 | 1,27 | 4,1 | 100% | – | – | – | – |

Ghi chú: bảng A.3 dùng $\lambda_{\text{thm}}(R)$ thay đổi theo $R$ (đúng lịch định lý). Bảng $R$ trong Mục 4.2 dùng $\lambda$ cố định để tách riêng tác động của $R$ (`e10-rsweep`); hai bảng không so sánh trực tiếp.

### A.4. E10 — ablation A–F suy từ factorial (syn1, 50 nhiệm vụ, 10 hạt giống)

| Biến thể | ACE (%) | Surrogate | Bound / mẫu | Coverage |
| --- | ---: | ---: | ---: | ---: |
| A. Mục 6 + bình phương | 23,40 | 2.565,47 | — | — |
| B. Mục 6 + clipped | 48,50 | 3,50 | — | — |
| F. Mục 6 + hinge | **17,09** | 8,58 | — | — |
| C. Định lý + bình phương | 31,25 | 0,83 | 1,27 | 100% |
| D. Định lý + clipped | 37,04 | 0,55 | 0,88 | 100% |
| E. Định lý + hinge | 35,51 | 0,77 | 1,18 | 100% |

A–F được suy trực tiếp từ các ô factorial đã sửa $m_t=100$; F là Section6-hinge, đóng vai trò tham chiếu và không nằm trong tổng Shapley. Bound/coverage chỉ áp dụng cho C–E; A/B/F không chiếu nên bound tại $R=1$ không có hiệu lực. Bound của Mục 6 hinge trong bảng Y2 (18,06) là bound không chiếu, dùng để so sánh. Đối chiếu 5 hạt giống đầu với run `e10_ablation` cũ: A/B khớp từng hạt giống, C/D/E lệch không quá 0,2 điểm ACE.

### A.5. E11 — cover và bound (syn1, 50 nhiệm vụ, 5 hạt giống)

| $\tau$ | Phủ | ACE hinge | ACE bình phương | Restarts | C1.2/CE hinge | T1/CE hinge | C1.2/CE bình phương | T1/CE bình phương |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 98,0% | 17,08 | 23,89 | 0,00 | – | 3,25 | – | 0,80 |
| 0,1 | 98,0% | 17,16 | 23,84 | 0,97 | 6,05 | 2,92 | 0,75 | 0,73 |
| 0,3 | 98,0% | 17,16 | 23,82 | 0,99 | – | – | – | – |
| 1 | 98,0% | 17,20 | 23,80 | 1,06 | 6,44 | 2,81 | 0,75 | 0,73 |
| 3 | 97,8% | 17,38 | 23,83 | 1,24 | – | – | – | – |
| 10 | 94,9% | 17,58 | 23,98 | 1,36 | – | – | – | – |
| 20 | 89,4% | 18,15 | 24,57 | 1,30 | – | – | – | – |
| 30 | 83,6% | 19,01 | 25,11 | 1,19 | – | – | – | – |
| 50 | 73,8% | 20,66 | 26,38 | 1,10 | – | – | – | – |
| 70 | 63,7% | 23,57 | 29,59 | 1,07 | – | – | – | – |
| 100 | 50,9% | 27,11 | 33,50 | 1,05 | – | – | – | – |

### A.6. E11 — phủ dự báo so với packing mất mát (syn1, $\tau=100$)

| Meta loss | Phủ dự báo | Packing dự báo $2\tau$ | Packing mất mát $2\tau$ | Cặp “gần dự báo, xa mất mát” |
| --- | ---: | ---: | ---: | ---: |
| hinge | 11,84 | 3,86 | 3,10 | 0% |
| bình phương | 11,84 | 3,86 | 25,50 | 45,7% |

### A.7. E11 — thời gian (syn1, 100 nhiệm vụ, 5 hạt giống)

| $\tau$ | Giây/nhiệm vụ | Phủ |
| ---: | ---: | ---: |
| 0 | 0,0256 | 99,0% |
| 0,1 | 0,0421 | 99,0% |
| 0,3 | 0,0416 | 99,0% |
| 1 | 0,0366 | 99,0% |
| 3 | 0,0423 | 98,7% |
| 10 | 0,0464 | 95,0% |
| 20 | 0,0360 | 89,4% |
| 30 | 0,0399 | 83,6% |
| 50 | 0,0398 | 73,5% |
| 70 | 0,0394 | 63,5% |
| 100 | 0,0370 | 50,4% |

### A.8. Kho run

| Họ | Số run | Hạt giống | Bộ dữ liệu | W&B run |
| --- | ---: | --- | --- | --- |
| e9_surrogate | 120 | 0–9 | syn1–syn4 | [`cok296ig`](https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/cok296ig) |
| e9_confidence | 40 | 0–9 | syn1, syn2 | [`u92p6g1a`](https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/u92p6g1a) |
| e10_horizon | 100 | 0–4 | syn1, syn3 | [`iusep3fa`](https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/iusep3fa) |
| e10_theorem | 125 | 0–9 | syn1, syn3 | [`mjn3qvqt`](https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/mjn3qvqt) |
| e10_factorial | 240 | 0–9 | syn1 | [`8ck1efqk`](https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/8ck1efqk) |
| e10_rsweep | 60 | 0–9 | syn1 | [`zuhmrvf6`](https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/zuhmrvf6) |
| e11_cover | 440 | 0–4 | syn1, syn2 | [`buac3l5g`](https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/buac3l5g) |
| e11_timing | 110 | 0–4 | syn1, syn2 | [`ixaxyrh8`](https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/ixaxyrh8) |

Các mã run ở trên đã được sync lên W&B (link tương ứng); bản gốc offline vẫn nằm trong `wandb/offline-run-*` và thư mục được ghi trong `reports/critique/wandb_runs.json`. E9 có 120 tệp JSON (ITOL được chạy ở cả hai nhánh meta loss); bảng E9 trong `results.md` bỏ bản trùng ITOL nên còn 100 dòng. Ablation A–F được suy từ `e10_factorial` (10 hạt giống), không dùng run `e10_ablation` 5 hạt giống cũ; run cũ vẫn còn trong lịch sử W&B nhưng không còn được dùng. E11 dùng grid 11 mốc; hai run cũ `chu349l1` và `69r36416` đã được tag `superseded` và `replaced`, không còn là nguồn chính.

## Phụ lục B. Điểm mạnh trên dữ liệu thực (giai đoạn 1)

Bảng 1 của bản tái lập (10 hạt giống, ACE %, càng thấp càng tốt) cho thấy AKLO vượt các baseline trên hầu hết bộ dữ liệu:

| Bộ dữ liệu | ITOL | TOL | Unif_Sum | TranOL | OTB | AKLO (tái lập) | AKLO (bài báo) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Syn1 | 37,05 | 23,86 | 49,65 | 36,71 | 19,84 | **12,29** | 10,10 |
| Syn2 | 38,17 | 37,82 | 50,36 | 43,11 | 37,79 | **10,72** | 10,16 |
| Landmine | 39,35 | 38,93 | 51,97 | 41,03 | 33,71 | **30,96** | 7,30 |
| Spam | 25,76 | 20,37 | 24,51 | 20,94 | **18,34** | 20,93 | 17,36 |
| Syn3 | 7,94 | 7,93 | 1,52 | 5,17 | – | **0,96** | 4,06 |
| Syn4 | 5,17 | 5,18 | 1,39 | 3,61 | – | **1,00** | 2,98 |
| London | 14,81 | 12,60 | 14,89 | 13,21 | – | **11,77** | 10,05 |

Ghi chú: các số Landmine/Spam của bản tái lập khác bài báo do thiếu bias và cách lấy mẫu; các số syn3/syn4/London cũng khác do cách sinh dữ liệu và quy ước chia. Bảng này dùng số tái lập (trung bình 10 hạt giống) và cột cuối là số bài báo để đối chiếu, không phải số tái lập. Các số tái lập đầy đủ nằm trong `reports/report.md`.

Điểm mạnh này vẫn đứng vững sau phê phán: AKLO **thực sự** tốt hơn trên dữ liệu có cấu trúc, đặc biệt khi nhiệm vụ đến theo chuỗi và có thể đối kháng. Vấn đề chỉ là định lý không phải là lời giải thích.

## Phụ lục C. Bảng đối chiếu nhanh các ký hiệu

| Ký hiệu | Ý nghĩa |
| --- | --- |
| $T$ | Số nhiệm vụ |
| $m_t$ | Số mẫu của nhiệm vụ $t$ (bài báo nói không biết trước) |
| $f_t$ | Bộ dự báo tuyến tính của nhiệm vụ hiện tại |
| $k_t$ | Siêu dự báo, tổ hợp có trọng số của các mô hình cũ |
| $\alpha_i$ | Trọng số trộn giữa siêu dự báo và bộ dự báo hiện tại |
| $\beta_t(q)$ | Trọng số của mô hình $q$ trong siêu dự báo |
| $\ell$ | Mất mát của bộ dự báo hiện tại (hinge/tuyệt đối) |
| $e$ | Mất mát của thành viên siêu dự báo (bình phương/hinge) |
| $CE_t$ | Đại lượng Định lý 1 chặn |
| ACE | Đại lượng bài báo báo cáo |
| $R$ | Bán kính quả cầu trọng số trong định lý |
| $K$ | Hằng số Lipschitz của $\ell$ |
| $\tau$ | Ngưỡng phủ của AKLOMS |
| $N(\tau,S_t)$ | Số phủ của chuỗi mất mát |
| bound | chặn trên (cận trên) |
| surrogate | hàm mất mát thay thế |
| cover / packing | tập phủ / tập packing (tập đại diện) |
