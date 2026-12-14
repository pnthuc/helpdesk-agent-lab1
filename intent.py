"""Phân loại ý định khách hàng bằng structured output (kiểu s1_01).

Schema Pydantic + validate + retry (kèm thông báo lỗi) khi model trả JSON sai.
"""
import json

from pydantic import BaseModel, Field, ValidationError, field_validator

from common import llm

MAX_TRIES = 3  # tối đa 3 lần hỏi, sau đó bỏ cuộc (bàn giao người thật)

ALLOWED_INTENTS = {"track_order", "check_inventory", "exchange", "warranty", "advice", "other"}

SYSTEM = (
    "Bạn là bộ phân loại ý định cho helpdesk TechZone (cửa hàng công nghệ).\n"
    "Đọc câu của khách, trả lời CHỈ một JSON hợp lệ với các trường:\n"
    "- intent: một trong " + " | ".join(sorted(ALLOWED_INTENTS)) + "\n"
    "- order_id: mã đơn (vd HD-2026-001) nếu khách có nêu, ngược lại null\n"
    "- phone: số điện thoại nếu khách có nêu, ngược lại null\n"
    "- product: sản phẩm khách nhắc tới nếu có, ngược lại null\n"
    "Không trả lời thêm bất kỳ chữ nào khác JSON."
)


class Intent(BaseModel):
    """Ý định của khách hàng, đã được validate."""
    intent: str = Field(description="Loại ý định của khách")
    order_id: str | None = None
    phone: str | None = None
    product: str | None = None

    @field_validator("intent")
    @classmethod
    def _check_intent(cls, v):
        v = v.lower().strip()
        if v not in ALLOWED_INTENTS:
            raise ValueError(f"intent phải thuộc {sorted(ALLOWED_INTENTS)}")
        return v

    @field_validator("phone")
    @classmethod
    def _check_phone(cls, v):
        if v is None:
            return None
        digits = "".join(ch for ch in v if ch.isdigit())
        if not 9 <= len(digits) <= 11:
            raise ValueError("phone phải là số điện thoại 9-11 chữ số")
        return digits


def _parse(text: str) -> Intent:
    start, end = text.find("{"), text.rfind("}")  # bỏ prose quanh JSON
    return Intent.model_validate(json.loads(text[start:end + 1]))


def _check(raw: str):
    """Trả về (intent, None) nếu hợp lệ, (None, lỗi ngắn) nếu sai."""
    try:
        return _parse(raw), None
    except ValidationError as e:
        return None, "; ".join(f"{x['loc'][0] if x['loc'] else 'json'}: {x['msg']}"
                               for x in e.errors())
    except ValueError as e:
        return None, f"not JSON: {e}"


def classify_intent(query: str) -> Intent:
    """Hỏi model, validate bằng Pydantic, retry kèm lỗi nếu sai."""
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": query}]
    errors = None
    for attempt in range(1, MAX_TRIES + 1):
        raw = llm.chat(messages, json_schema=Intent.model_json_schema())["content"] or ""
        intent, errors = _check(raw)
        if intent:
            return intent
        messages += [{"role": "assistant", "content": raw},
                     {"role": "user",
                      "content": f"validation error: {errors}. Trả lời CHỈ JSON."}]
    raise RuntimeError(f"classify_intent thất bại sau {MAX_TRIES} lần ({errors})"
                       " -> bàn giao người thật")
