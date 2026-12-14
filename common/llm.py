"""Tiny wrapper cho API tương thích OpenAI (FIT-AI).

Đọc .env ở thư mục gốc repo:
    OPENAI_BASE_URL  (mặc định: https://api-fit.hcmus.edu.vn/v1)
    OPENAI_API_KEY   (fallback: FITAI_API_KEY)
    DEMO_MODEL       (mặc định: Qwen-27B)

Mọi call trả về cùng một hình dạng:
    {"content": str | None, "tool_calls": [{"id": str, "name": str, "args": dict}]}
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api-fit.hcmus.edu.vn/v1")
MODEL = os.environ.get("DEMO_MODEL", "Qwen-27B")

_client = None


def client() -> OpenAI:
    """OpenAI client; key lấy từ OPENAI_API_KEY (fallback FITAI_API_KEY)."""
    global _client
    if _client is None:
        key = os.environ.get("OPENAI_API_KEY") or os.environ.get("FITAI_API_KEY")
        if not key:
            raise RuntimeError("Thiếu OPENAI_API_KEY trong .env (xem .env.example)")
        _client = OpenAI(api_key=key, base_url=BASE_URL)
    return _client


def tool_schema(name, description, properties, required=None):
    """Xây định nghĩa tool kiểu OpenAI."""
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties,
                       "required": required or list(properties)}}}


def chat(messages, tools=None, json_schema=None):
    """Gửi messages tới model và trả về reply đã normalize."""
    kw = {"model": MODEL, "messages": messages, "temperature": 0}
    if tools:
        kw["tools"] = tools
    if json_schema:
        kw["response_format"] = {"type": "json_schema",
                                 "json_schema": {"name": "out", "schema": json_schema}}
    try:
        msg = client().chat.completions.create(**kw).choices[0].message
    except Exception:
        # Một số endpoint (vd Qwen) không hỗ trợ response_format json_schema:
        # bỏ đi rồi thử lại, để caller tự parse JSON trong content.
        if "response_format" in kw:
            del kw["response_format"]
            msg = client().chat.completions.create(**kw).choices[0].message
        else:
            raise
    calls = []
    for c in (msg.tool_calls or []):
        try:
            args = json.loads(c.function.arguments or "{}")
            if not isinstance(args, dict):
                args = {"_raw": args}
        except json.JSONDecodeError:
            args = {"_raw": c.function.arguments}
        calls.append({"id": c.id, "name": c.function.name, "args": args})
    return {"content": msg.content, "tool_calls": calls}


def assistant_msg(reply):
    """Đổi reply của model thành message để nối vào history."""
    m = {"role": "assistant", "content": reply["content"]}
    if reply["tool_calls"]:
        m["tool_calls"] = [{"id": c["id"], "type": "function",
                            "function": {"name": c["name"], "arguments": json.dumps(c["args"])}}
                           for c in reply["tool_calls"]]
    return m


def tool_msg(call_id, result):
    """Message trả kết quả tool về cho model."""
    return {"role": "tool", "tool_call_id": call_id,
            "content": json.dumps(result, ensure_ascii=False)}
