# Helpdesk Agent tối thiểu — Lab Buổi 1

## Doanh nghiệp hư cấu: TechZone

**TechZone** là cửa hàng bán lẻ đồ công nghệ hư cấu (laptop, điện thoại,
phụ kiện) với 2 chi nhánh tại TP. Hồ Chí Minh. Khách hàng mua sắm online
và gửi tin nhắn cho helpdesk khi cần hỗ trợ.

## 5 loại yêu cầu khách hàng hay gửi

1. **Tra đơn hàng** — "đơn HD-2026-001 của tôi đang ở khâu nào rồi?"
2. **Hỏi tồn kho** — "còn laptop Dell XPS 13 trong kho không?"
3. **Đổi / trả hàng** — "mua sai cấu hình, đổi được không?"
4. **Hỏi bảo hành** — "laptop bảo hành bao lâu, bảo hành những gì?"
5. **Tư vấn / báo giá** — "cần laptop học tập tầm 20 triệu, chọn con nào?"

## Mục tiêu buổi 1

Dựng một Helpdesk Agent tối thiểu (thuần Python + SDK OpenAI + Pydantic):

1. **Phân loại ý định** bằng Pydantic schema: validate + retry khi model trả JSON sai (`intent.py`).
2. **Hai tool đọc dữ liệu JSON**: `lookup_order` (tra đơn hàng) và `check_stock` (tra tồn kho) (`tools.py`, `data/helpdesk.json`).
3. **Vòng lặp agent** có ngân sách bước (`MAX_STEPS`) và loop detector
   (`seen[key] > MAX_REPEATS` → dừng sớm, bàn giao người thật) (`agent.py`).

## Cấu trúc repo

```
.
├── common/llm.py       # wrapper API (đọc .env: OPENAI_BASE_URL, OPENAI_API_KEY, DEMO_MODEL)
├── intent.py           # schema Pydantic phân loại ý định + validate + retry
├── tools.py            # 2 tool đọc dữ liệu JSON + OpenAI tool schema
├── agent.py            # vòng lặp agent: budget bước + loop detector
├── main.py             # CLI: python main.py "câu hỏi"
├── run_buoi1.py        # chạy 3 câu hỏi mẫu -> runs/buoi1.txt
├── ui.py               # giao diện web test cục bộ (chỉ dùng stdlib)
├── ui/index.html       # frontend HTML/CSS/JS cho ui.py
├── data/helpdesk.json  # dữ liệu GIẢ: đơn hàng + tồn kho
└── runs/buoi1.txt      # output của buổi 1
```

## Chạy thử (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env    # rồi điền OPENAI_API_KEY vào .env
python main.py "Đơn HD-2026-001 đang ở đâu rồi?"
python run_buoi1.py            # chạy 3 câu mẫu, ghi ra runs/buoi1.txt
python ui.py                   # mở giao diện test tại http://localhost:8787
```

> Đây là repo demo: mọi dữ liệu đơn hàng / tồn kho trong `data/helpdesk.json`
> đều là **hư cấu**, không liên quan khách hàng thật.
