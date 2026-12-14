"""Hai tool đọc dữ liệu JSON: tra đơn hàng + tra tồn kho (kiểu s1_02).

Nguyên tắc: model chỉ ĐỀ XUẤT call, ứng dụng là bên THỰC THI và kiểm soát.
"""
import json
from pathlib import Path

from common import llm

DATA_PATH = Path(__file__).parent / "data" / "helpdesk.json"


def _load() -> dict:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def lookup_order(order_id: str) -> dict:
    """Tra một đơn hàng theo mã (không phân biệt hoa/thường)."""
    order_id = order_id.strip().upper()
    for o in _load()["orders"]:
        if o["order_id"].upper() == order_id:
            return o
    return {"error": f"Không tìm thấy đơn {order_id}"}


def check_stock(product: str) -> dict:
    """Tra tồn kho theo tên/từ khoá sản phẩm (không phân biệt hoa/thường)."""
    product = product.strip().lower()
    inventory = _load()["inventory"]
    matches = [i for i in inventory if product in i["product"].lower()]
    if not matches:
        return {"error": f"Không có sản phẩm nào khớp với {product!r}",
                "catalog": [i["product"] for i in inventory]}
    return {"matches": matches}


# OpenAI tool schema (model thấy định nghĩa này)
TOOLS = [
    llm.tool_schema("lookup_order",
                    "Tra thông tin một đơn hàng TechZone theo mã, ví dụ order_id='HD-2026-001'.",
                    {"order_id": {"type": "string"}}),
    llm.tool_schema("check_stock",
                    "Tra tồn kho sản phẩm theo tên hoặc từ khoá, ví dụ product='Dell XPS 13'.",
                    {"product": {"type": "string"}}),
]

_FUNCTIONS = {"lookup_order": lookup_order, "check_stock": check_stock}


def run_tool(name: str, args: dict):
    """Thực thi tool; luôn trả về dict (kèm error nếu sai, không bao giờ raise)."""
    fn = _FUNCTIONS.get(name)
    if fn is None:
        return {"error": f"unknown tool: {name}"}
    try:
        return fn(**args)
    except TypeError as e:
        return {"error": f"tham số không hợp lệ: {e}"}
