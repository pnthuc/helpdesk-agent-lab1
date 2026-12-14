"""Vòng lặp agent Helpdesk: ngân sách bước + loop detector (kiểu s1_03/s1_04).

Dòng chảy:
  1. classify_intent (Pydantic, validate + retry)
  2. model chọn hành động: trả lời thẳng, hoặc đề xuất gọi tool
  3. harness thực thi tool, append observation vào history
  4. DỪNG khi: model tự trả lời | hết ngân sách bước | lặp lại tool
     -> các trường hợp 2 và 3 đều bàn giao cho người thật.
"""
import json
from dataclasses import dataclass, field

from common import llm
from intent import Intent, classify_intent
from tools import TOOLS, run_tool

MAX_STEPS = 6       # ngân sách bước (stop condition 1)
MAX_REPEATS = 2     # số lần tối đa lặp lại CÙNG MỘT call (stop condition 2)
HUMAN_HOTLINE = "028.3888.1234"  # số bàn giao người thật (giả lập)

SYSTEM = (
    "Bạn là trợ lý helpdesk của TechZone (cửa hàng công nghệ). "
    "Trả lời ngắn gọn, lịch sự, bằng tiếng Việt.\n"
    "Khi cần dữ liệu (đơn hàng, tồn kho), GỌI TOOL tương ứng, không được đoán.\n"
    "Nếu khách thiếu thông tin cần thiết (ví dụ không có mã đơn) và bạn không thể "
    "xử lý bằng tool, hãy nói rõ cần gì hoặc đề nghị bàn giao người thật "
    f"qua số {HUMAN_HOTLINE}."
)


@dataclass
class AgentResult:
    query: str
    intent: Intent
    answer: str
    handoff: bool = False
    stop_reason: str = "completed"
    steps: int = 0
    trace: list = field(default_factory=list)


def _handoff(query, intent, steps, stop_reason, trace):
    trace.append(f"[STOP] {stop_reason} -> bàn giao người thật: {HUMAN_HOTLINE}")
    return AgentResult(
        query=query, intent=intent, steps=steps,
        answer=f"Xin lỗi, tôi cần chuyển cuộc trò chuyện này cho nhân viên trực. "
               f"Vui lòng gọi {HUMAN_HOTLINE} (giờ làm việc 8:00-21:00).",
        handoff=True, stop_reason=stop_reason, trace=trace)


def run_agent(query: str) -> AgentResult:
    trace = []
    try:
        intent = classify_intent(query)
    except RuntimeError as e:
        return _handoff(query, Intent(intent="other"), 0, str(e), trace)
    intent_json = intent.model_dump_json(ensure_ascii=False)
    trace.append(f"[intent] {intent_json}")

    messages = [
        {"role": "system", "content": f"{SYSTEM}\nKết quả phân loại ý định sơ bộ: {intent_json}"},
        {"role": "user", "content": query},
    ]
    seen = {}
    for step in range(1, MAX_STEPS + 1):
        reply = llm.chat(messages, TOOLS)
        messages.append(llm.assistant_msg(reply))
        if not reply["tool_calls"]:  # stop: model tự trả lời
            trace.append(f"[step {step}] model trả lời cuối")
            return AgentResult(query=query, intent=intent,
                               answer=reply["content"] or "",
                               stop_reason="completed", steps=step, trace=trace)
        for call in reply["tool_calls"]:
            key = call["name"] + json.dumps(call["args"], sort_keys=True, ensure_ascii=False)
            seen[key] = seen.get(key, 0) + 1
            trace.append(f"[step {step}] tool {call['name']}({call['args']}) lần {seen[key]}")
            if seen[key] > MAX_REPEATS:  # stop: loop detector
                return _handoff(query, intent, step,
                                f"loop detector: {call['name']} lặp {seen[key]} lần", trace)
            result = run_tool(call["name"], call["args"])
            messages.append(llm.tool_msg(call["id"], result))
    return _handoff(query, intent, MAX_STEPS, f"hết ngân sách {MAX_STEPS} bước", trace)
