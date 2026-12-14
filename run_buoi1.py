"""Chạy agent với API FIT-AI trên 3 câu hỏi mẫu, ghi output ra runs/buoi1.txt (UTF-8).

3 câu phủ: tra đơn hàng, tra tồn kho, tình huống thiếu thông tin.
Chạy: python run_buoi1.py
"""
from pathlib import Path

from agent import MAX_REPEATS, MAX_STEPS, run_agent
from common import llm

QUERIES = [
    # 1) tra đơn hàng
    "Mình đặt đơn HD-2026-001 ngày 10/12, giờ đơn đang ở khâu nào rồi?",
    # 2) tra tồn kho
    "Còn laptop Dell XPS 13 trong kho không?",
    # 3) thiếu thông tin (không có mã đơn) -> kiểm tra cách agent xử lý
    "Mình muốn đổi hàng mua hồi tháng trước, nhưng mình không nhớ mã đơn, "
    "số điện thoại đăng ký là 0901234567.",
]


def main():
    blocks = [
        "# Buổi 1 — Helpdesk Agent tối thiểu (TechZone)",
        f"# Model: {llm.MODEL} | max_steps={MAX_STEPS} | max_repeats={MAX_REPEATS}",
        "# Dữ liệu trong data/helpdesk.json là hư cấu.",
        "",
    ]
    for i, q in enumerate(QUERIES, 1):
        r = run_agent(q)
        blocks += [
            f"===== Câu {i} =====",
            f"Q: {q}",
            f"Intent: {r.intent.model_dump_json(ensure_ascii=False)}",
            "Trace:",
        ]
        blocks += [f"  {line}" for line in r.trace]
        blocks += [
            f"Đáp (stop_reason={r.stop_reason}, steps={r.steps}, handoff={r.handoff}):",
            f"  {r.answer}",
            "",
        ]
    out = Path("runs") / "buoi1.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(blocks), encoding="utf-8")
    print(f"Đã ghi {out.resolve()}")


if __name__ == "__main__":
    main()
