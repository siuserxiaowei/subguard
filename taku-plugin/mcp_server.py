#!/usr/bin/env python3
"""
SubGuard MCP tool-provider server for Taku OS God Mode Plugin Host.
Zero external dependencies; speaks JSON-RPC 2.0 over stdio.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import urllib.parse
from typing import Any, Dict, List

USD_TO_CNY = 7.25

PRODUCTS: Dict[str, Dict[str, Any]] = {
    "chatgpt-plus": {"name": "ChatGPT Plus (月付)", "official_usd": 20.0, "redline_cny": 95.0, "warn_cny": 125.0},
    "chatgpt-pro": {"name": "ChatGPT Pro (月付)", "official_usd": 200.0, "redline_cny": 900.0, "warn_cny": 1200.0},
    "claude-pro": {"name": "Claude Pro (月付)", "official_usd": 20.0, "redline_cny": 95.0, "warn_cny": 125.0},
    "claude-max-5x": {"name": "Claude Max 5x (月付)", "official_usd": 100.0, "redline_cny": 500.0, "warn_cny": 640.0},
    "claude-max-20x": {"name": "Claude Max 20x (月付)", "official_usd": 200.0, "redline_cny": 950.0, "warn_cny": 1250.0},
    "cursor-pro": {"name": "Cursor Pro (月付)", "official_usd": 20.0, "redline_cny": 90.0, "warn_cny": 120.0},
    "gemini-pro": {"name": "Google AI Pro (月付)", "official_usd": 19.99, "redline_cny": 85.0, "warn_cny": 115.0},
    "custom": {"name": "自定义订阅/卡密", "official_usd": 0.0, "redline_cny": 0.0, "warn_cny": 0.0},
}

BUYER_FLAGS: Dict[str, Dict[str, Any]] = {
    "small-first-big-scam": {
        "label": "先小额秒到再诱导大额升级（典型杀猪盘节奏）",
        "weight": 30,
        "question": "这笔高客单支持可追溯担保或分步验货吗？请先出示近期同档位脱敏官方账单。",
    },
    "direct-transfer-no-escrow": {
        "label": "强制微信直转 / 口令红包 / USDT 无第三方担保",
        "weight": 25,
        "question": "为什么不能走可留痕的平台订单或带备注收款？私转掉订阅后如何保证原路退赔？",
    },
    "tg-only-locked-reactions": {
        "label": "仅留 TG 客服 / 假大群控评锁死负面表情",
        "weight": 25,
        "question": "除了 TG 频道外是否有公开售后工单或实名主体？频道为何限制负面反馈表情？",
    },
    "deletes-chat-or-orders": {
        "label": "存在删双向记录或卡网清空订单风险",
        "weight": 35,
        "question": "下单后能否把订单号、质保期与赔付条款同步发到我邮箱作为不可撤销回执？",
    },
    "dead-key-or-extra-fee": {
        "label": "发死 Key 或以验号/激活/解冻名义追加转账",
        "weight": 35,
        "question": "总价是否一次性封顶？如出现验号费、解冻费等二次收费是否承诺全额退款？",
    },
    "refund-haircut": {
        "label": "封号官方退全款后商家克扣差价",
        "weight": 25,
        "question": "若因渠道风控导致官方封号或取消订阅，退款是按官方实退全额退还是扣手续费？",
    },
    "region-mismatch-burner": {
        "label": "承诺美区独享疑似发异区日抛垃圾号",
        "weight": 20,
        "question": "发货后能否当场核验注册地区、账单国家与换绑权限？不符是否秒退？",
    },
    "no-official-receipt": {
        "label": "拒绝说明充值渠道或拒绝提供脱敏官方收据",
        "weight": 20,
        "question": "充值完成后能否提供隐藏敏感信息后的官方 Invoice / 扣款确认邮件截图？",
    },
    "impossible-annual-discount": {
        "label": "宣称官方不打折产品年付半价/内部漏洞价",
        "weight": 30,
        "question": "官方几乎不做第三方半价年付，你的低价具体来自哪类正规渠道？",
    },
    "asks-for-password-or-token": {
        "label": "索要主账号密码 / Cookie / Session Token",
        "weight": 30,
        "question": "为什么不能走合规支付链接而必须交出我的主账号登录凭据？",
    },
    "borrows-money-or-rushes": {
        "label": "极度催单 / 甚至向客户借钱周转",
        "weight": 35,
        "question": "正规商家不会向客户借钱或阻挠核验，建议立刻终止交易。",
    },
    "no-auto-renew-cancel": {
        "label": "不取消续费协议或退款路径完全归属代充方",
        "weight": 15,
        "question": "到期后如何解除支付绑定？若中途触发官方退款退回你卡上，多久返还给我？",
    },
}

DEFAULT_QUESTIONS = [
    "这笔充值的底层支付渠道是什么？充值后能否提供脱敏后的官方收据？",
    "如果 7 天内发生黑卡拒付、掉订阅或封号，具体赔付标准是什么？能否文字写明？",
    "是否支持可留痕的交易凭证，并写明卖家主体与售后响应时限？",
]


def build_search_links(query: str) -> Dict[str, str]:
    bare = query.strip().lstrip("@")
    if not bare:
        return {}
    q_x_scam = urllib.parse.quote(f'"{bare}" (骗子 OR 被骗 OR 跑路 OR 避雷 OR 维权)')
    q_x_all = urllib.parse.quote(f'"{bare}"')
    q_google = urllib.parse.quote(f'"{bare}" 骗子 OR 被骗 OR 跑路 OR 避雷 OR scam')
    return {
        "x_scam_reports": f"https://x.com/search?q={q_x_scam}&src=typed_query&f=live",
        "x_latest_mentions": f"https://x.com/search?q={q_x_all}&src=typed_query&f=live",
        "google_cross_check": f"https://www.google.com/search?q={q_google}",
    }


def tool_check_buyer(args: Dict[str, Any]) -> Dict[str, Any]:
    product_key = str(args.get("product", "chatgpt-pro"))
    price_cny = float(args.get("price_cny", 0) or 0)
    seller = str(args.get("seller", "")).strip()
    channel = str(args.get("channel", "wechat-direct")).strip()
    flags = args.get("flags", []) or []

    product = PRODUCTS.get(product_key, PRODUCTS["custom"])
    official_cny = round(product["official_usd"] * USD_TO_CNY, 1) if product["official_usd"] > 0 else 0.0

    score = 0
    signals: List[str] = []
    questions: List[str] = []

    if official_cny > 0 and price_cny > 0:
        ratio = price_cny / official_cny
        if product_key != "custom" and price_cny < product["redline_cny"]:
            score += 40
            signals.append(
                f"报价 ¥{price_cny:g} 远低于官方参考价 ¥{official_cny:g}（仅 {ratio:.0%}），跌破成本红线 ¥{product['redline_cny']:g}。"
            )
        elif product_key != "custom" and price_cny < product["warn_cny"]:
            score += 18
            signals.append(f"报价 ¥{price_cny:g} 低于官方参考价 ¥{official_cny:g}（{ratio:.0%}），需核验是否为拼车/异区号。")

    if any(k in channel.lower() for k in ["tg", "telegram", "wechat", "private", "usdt", "fakawang"]):
        score += 12
        signals.append(f"交易渠道（{channel}）缺乏第三方资金担保，防删记录能力弱。")

    for flag in flags:
        meta = BUYER_FLAGS.get(str(flag).strip())
        if meta:
            score += meta["weight"]
            signals.append(meta["label"])
            if meta["question"] not in questions:
                questions.append(meta["question"])

    score = min(score, 100)
    if score >= 60:
        level, verdict = "RED", "高危拦截：建议立刻停止付款，切勿直转或交出主账号凭据。"
    elif score >= 30:
        level, verdict = "YELLOW", "中危预警：请先完成全网曝光检索与下方 3 句反问核验。"
    else:
        level, verdict = "GREEN", "暂未命中高危红线：仍建议走可追溯渠道并留存本地交易回执。"

    for dq in DEFAULT_QUESTIONS:
        if len(questions) >= 3:
            break
        if dq not in questions:
            questions.append(dq)

    structured = {
        "plugin": "io.github.siuserxiaowei.subguard",
        "tool": "check_buyer",
        "product": product["name"],
        "official_ref_cny": official_cny,
        "quoted_cny": price_cny,
        "seller": seller,
        "risk_score": score,
        "risk_level": level,
        "verdict": verdict,
        "matched_signals": signals,
        "counter_questions": questions[:3],
        "cross_check_links": build_search_links(seller),
    }
    text = f"[{level} {score}/100] {product['name']} 报价 ¥{price_cny:g}：{verdict}"
    return {"content": [{"type": "text", "text": text}], "structuredContent": structured}


def tool_check_merchant_order(args: Dict[str, Any]) -> Dict[str, Any]:
    amount_cny = float(args.get("amount_cny", 0) or 0)
    latency = int(args.get("qr_to_pay_sec", 30) or 30)
    orders_1h = int(args.get("orders_in_1h", 1) or 1)
    payers = int(args.get("distinct_payers", 1) or 1)
    first_buyer = bool(args.get("first_time_buyer", False))
    auto_deliver = bool(args.get("auto_deliver", False))
    domain = str(args.get("email_domain", "")).strip().lower()

    score = 0
    signals: List[str] = []
    if latency >= 180:
        score += 32
        signals.append(f"生码到付款耗时 {latency}s（≥180s），高度符合骗子截码转给第三方路人扫码的延迟特征。")
    elif latency >= 90:
        score += 16
        signals.append(f"生码到付款耗时 {latency}s，高于正常本人扫码耗时。")
    if payers >= 2 and orders_1h >= 2:
        score += 38
        signals.append(f"1 小时内 {orders_1h} 笔关联订单出现 {payers} 个不同实名付款人（典型同源异付三角跑分）。")
    if first_buyer and amount_cny >= 500:
        score += 20
        signals.append(f"新客首次下单即达 ¥{amount_cny:g}，高价值卡密风险高。")
    if auto_deliver and amount_cny >= 300:
        score += 15
        signals.append("高客单开启自动秒发卡密，缺乏人工拦截缓冲。")
    if domain in {"icloud.com", "tempmail.com", "guerrillamail.com", "10minutemail.com"}:
        score += 10
        signals.append(f"收货邮箱域名（{domain}）易批量生成别名。")

    score = min(score, 100)
    if score >= 65:
        level, action = "RED", "BLOCK_REFUND"
        advice = "高危三角诈骗单：立刻暂停发卡，人工核实付款人购买意图，无法核实建议原路退回。"
    elif score >= 35:
        level, action = "YELLOW", "HOLD_VERIFY"
        advice = "中危挂起：关闭自动秒发，核对支付宝账单与动态备注口令后再发货。"
    else:
        level, action = "GREEN", "ALLOW"
        advice = "常规放行：建议开启 90 秒短效码与防借壳反诈水印。"

    structured = {
        "plugin": "io.github.siuserxiaowei.subguard",
        "tool": "check_merchant_order",
        "amount_cny": amount_cny,
        "risk_score": score,
        "risk_level": level,
        "recommended_action": action,
        "advice": advice,
        "matched_signals": signals,
    }
    text = f"[{level} {score}/100 · {action}] ¥{amount_cny:g} 订单评估：{advice}"
    return {"content": [{"type": "text", "text": text}], "structuredContent": structured}


def tool_create_receipt(args: Dict[str, Any]) -> Dict[str, Any]:
    now = dt.datetime.now(dt.timezone.utc).astimezone()
    payload = {
        "schema": "subguard.receipt.v1",
        "created_at": now.isoformat(timespec="seconds"),
        "product": str(args.get("product", "AI 订阅代充")),
        "price_cny": float(args.get("price_cny", 0) or 0),
        "seller": str(args.get("seller", "")),
        "payment": str(args.get("payment", "")),
        "promise": str(args.get("promise", "")),
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    receipt_id = f"SG-{now.strftime('%Y%m%d-%H%M%S')}-{digest[:6].upper()}"
    checkpoints = [
        (now + dt.timedelta(days=3)).strftime("%Y-%m-%d") + " (第3天：核验是否异区日抛号)",
        (now + dt.timedelta(days=7)).strftime("%Y-%m-%d") + " (第7天：核验是否黑卡拒付/掉订阅)",
        (now + dt.timedelta(days=27)).strftime("%Y-%m-%d") + " (第27天：到期前核验续费协议)",
    ]
    structured = {
        "plugin": "io.github.siuserxiaowei.subguard",
        "tool": "create_receipt",
        "receipt_id": receipt_id,
        "sha256": digest,
        "payload": payload,
        "review_checkpoints": checkpoints,
    }
    text = f"已生成防删交易存证 {receipt_id} (SHA-256: {digest[:16]}...)，建议核验日期：第3/7/27天。"
    return {"content": [{"type": "text", "text": text}], "structuredContent": structured}


TOOLS = [
    {
        "name": "check_buyer",
        "description": "Evaluate an AI subscription recharge offer before paying (official cost redline, 12 scam patterns, counter-questions, public search links).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product": {"type": "string", "description": "Product key such as chatgpt-pro, chatgpt-plus, claude-max-5x"},
                "price_cny": {"type": "number", "description": "Quoted price in CNY"},
                "seller": {"type": "string", "description": "Seller handle, domain, or TG ID"},
                "channel": {"type": "string", "description": "Payment/chat channel"},
                "flags": {"type": "array", "items": {"type": "string"}, "description": "Observed risk flag codes"},
            },
            "required": ["product", "price_cny"],
            "additionalProperties": False,
        },
    },
    {
        "name": "check_merchant_order",
        "description": "Score a recharge/card-shop order for QR-code triangle scam risk (QR-to-pay latency, multi-payer mismatch, high-ticket auto-delivery).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "amount_cny": {"type": "number"},
                "qr_to_pay_sec": {"type": "integer"},
                "orders_in_1h": {"type": "integer"},
                "distinct_payers": {"type": "integer"},
                "first_time_buyer": {"type": "boolean"},
                "auto_deliver": {"type": "boolean"},
                "email_domain": {"type": "string"},
            },
            "required": ["amount_cny"],
            "additionalProperties": False,
        },
    },
    {
        "name": "create_receipt",
        "description": "Create a local SHA-256 tamper-evident trade commitment receipt and 3/7/27-day verification checkpoints.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product": {"type": "string"},
                "price_cny": {"type": "number"},
                "seller": {"type": "string"},
                "payment": {"type": "string"},
                "promise": {"type": "string"},
            },
            "required": ["product", "price_cny", "seller", "promise"],
            "additionalProperties": False,
        },
    },
]


def handle(req: Dict[str, Any]) -> Dict[str, Any] | None:
    if "id" not in req:
        return None
    req_id = req["id"]
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "initialize":
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "taku-subguard", "version": "1.0.0"},
        }
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        name = params.get("name", "")
        arguments = params.get("arguments") or {}
        if name == "check_buyer":
            result = tool_check_buyer(arguments)
        elif name == "check_merchant_order":
            result = tool_check_merchant_order(arguments)
        elif name == "create_receipt":
            result = tool_create_receipt(arguments)
        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name}"},
            }
    else:
        result = {}
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        reply = handle(req)
        if reply is not None:
            print(json.dumps(reply, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
