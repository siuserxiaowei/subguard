#!/usr/bin/env python3
"""
SubGuard CLI — Zero-dependency anti-scam triage, local tamper-evident receipts,
and merchant anti-triangle-scam auditor for AI subscription / recharge workflows.

Compatible with Taku OS Community Skills, Codex, and Claude Code.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List

USD_TO_CNY = 7.25

PRODUCTS: Dict[str, Dict[str, Any]] = {
    "chatgpt-plus": {
        "name": "ChatGPT Plus (月付)",
        "official_usd": 20.0,
        "redline_cny": 95.0,
        "warn_cny": 125.0,
    },
    "chatgpt-pro": {
        "name": "ChatGPT Pro (月付)",
        "official_usd": 200.0,
        "redline_cny": 900.0,
        "warn_cny": 1200.0,
    },
    "claude-pro": {
        "name": "Claude Pro (月付)",
        "official_usd": 20.0,
        "redline_cny": 95.0,
        "warn_cny": 125.0,
    },
    "claude-max-5x": {
        "name": "Claude Max 5x (月付)",
        "official_usd": 100.0,
        "redline_cny": 500.0,
        "warn_cny": 640.0,
    },
    "claude-max-20x": {
        "name": "Claude Max 20x (月付)",
        "official_usd": 200.0,
        "redline_cny": 950.0,
        "warn_cny": 1250.0,
    },
    "cursor-pro": {
        "name": "Cursor Pro (月付)",
        "official_usd": 20.0,
        "redline_cny": 90.0,
        "warn_cny": 120.0,
    },
    "gemini-pro": {
        "name": "Google AI Pro (月付)",
        "official_usd": 19.99,
        "redline_cny": 85.0,
        "warn_cny": 115.0,
    },
    "custom": {
        "name": "自定义订阅/卡密",
        "official_usd": 0.0,
        "redline_cny": 0.0,
        "warn_cny": 0.0,
    },
}

BUYER_FLAGS: Dict[str, Dict[str, Any]] = {
    "small-first-big-scam": {
        "label": "小额秒到引导大额升级（典型杀猪盘节奏）",
        "weight": 30,
        "question": "这笔高客单支持走可追溯担保或分期验货吗？如果不支持，请先出示近期同档位脱敏官方账单。",
    },
    "direct-transfer-no-escrow": {
        "label": "只收微信直转 / 口令红包 / USDT 且无第三方担保",
        "weight": 25,
        "question": "为什么不能走可留痕的平台订单或带备注收款？私转发生掉订阅时如何保证原路退赔？",
    },
    "tg-only-locked-reactions": {
        "label": "仅留 TG 客服 / 假大群控评锁死负面表情",
        "weight": 25,
        "question": "除了 TG 频道外，是否有公开可查的售后工单页或实名主体？频道评论区为什么关闭/限制负面反馈？",
    },
    "deletes-chat-or-orders": {
        "label": "过往存在删双向记录或卡网清空订单反馈",
        "weight": 35,
        "question": "下单后能否把订单号、质保期与赔付条款同步发一份到我指定邮箱作为不可撤销回执？",
    },
    "dead-key-or-extra-fee": {
        "label": "曾发死 Key 或以验号/解冻/激活为由追加费用",
        "weight": 35,
        "question": "总价是否一次性封顶？如出现验号费、解冻费等二次收费是否承诺全额退款？",
    },
    "refund-haircut": {
        "label": "封号/官方退款后克扣差价、不退全款",
        "weight": 25,
        "question": "如果因支付渠道风控导致官方封号或取消订阅，退款金额是按官方实退全额退还是扣手续费？请明确写下来。",
    },
    "region-mismatch-burner": {
        "label": "承诺正规美区独享，疑似发异区日抛垃圾号",
        "weight": 20,
        "question": "发货后我是否可以当场核验注册地区、账单国家与邮箱修改权限？不符是否秒退？",
    },
    "no-official-receipt": {
        "label": "拒绝说明充值渠道或拒绝提供脱敏官方收据",
        "weight": 20,
        "question": "能否在充值完成后提供隐藏敏感信息后的官方 Invoice / 扣款确认邮件截图？",
    },
    "impossible-annual-discount": {
        "label": "宣称不打折官方产品“年付半价/内部漏洞价”",
        "weight": 30,
        "question": "OpenAI / Anthropic 官方从不提供第三方半价年付，你的低价具体来自哪类正规渠道？",
    },
    "asks-for-password-or-token": {
        "label": "索要主账号密码 / Cookie / Session Token",
        "weight": 30,
        "question": "为什么不能用官方支付链接或礼品卡/合规代付流程，而必须交出我的主号登录凭据？",
    },
    "borrows-money-or-rushes": {
        "label": "极度催单 / 制造紧迫感 / 甚至向客户借钱周转",
        "weight": 35,
        "question": "正常合规商家不会向客户借钱或以秒杀名义阻挠核验，建议立刻终止交易。",
    },
    "no-auto-renew-cancel": {
        "label": "无法取消自动续费协议或退款路径完全归属代充方",
        "weight": 15,
        "question": "本期到期后如何解除你的支付绑定？若中途触发官方退款，款项原路退回给你后多久返还给我？",
    },
}

DEFAULT_QUESTIONS = [
    "这笔充值的底层支付渠道是什么（正规信用卡/App Store/礼品卡），充值后能否提供脱敏后的官方收据？",
    "如果 7 天内发生黑卡拒付、掉订阅或封号，具体赔付标准是什么？能否文字写明并留存？",
    "是否支持可留痕的交易方式，并写明卖家主体与售后响应时限？",
]


def build_search_links(query: str) -> Dict[str, str]:
    clean = query.strip()
    if not clean:
        return {}
    bare = clean.lstrip("@")
    q_x_scam = urllib.parse.quote(f'"{bare}" (骗子 OR 被骗 OR 跑路 OR 避雷 OR 维权)')
    q_x_all = urllib.parse.quote(f'"{bare}"')
    q_google = urllib.parse.quote(f'"{bare}" 骗子 OR 被骗 OR 跑路 OR 避雷 OR scam')
    q_reddit = urllib.parse.quote(f'site:reddit.com "{bare}" scam OR fraud OR review')
    return {
        "x_scam_reports": f"https://x.com/search?q={q_x_scam}&src=typed_query&f=live",
        "x_latest_mentions": f"https://x.com/search?q={q_x_all}&src=typed_query&f=live",
        "google_cross_check": f"https://www.google.com/search?q={q_google}",
        "reddit_check": f"https://www.google.com/search?q={q_reddit}",
    }


def evaluate_buyer(
    product_key: str,
    price_cny: float,
    seller: str,
    channel: str,
    flags: List[str],
    official_usd_override: float | None = None,
) -> Dict[str, Any]:
    product = PRODUCTS.get(product_key, PRODUCTS["custom"])
    official_usd = (
        official_usd_override
        if official_usd_override is not None and official_usd_override > 0
        else product["official_usd"]
    )
    official_cny = round(official_usd * USD_TO_CNY, 1) if official_usd > 0 else 0.0

    score = 0
    reasons: List[Dict[str, Any]] = []
    questions: List[str] = []

    if official_cny > 0 and price_cny > 0:
        ratio = price_cny / official_cny
        if product_key != "custom" and price_cny < product["redline_cny"]:
            score += 40
            reasons.append(
                {
                    "code": "price-below-redline",
                    "severity": "high",
                    "detail": f"报价 ¥{price_cny:g} 远低于官方参考价 ¥{official_cny:g}（仅 {ratio:.0%}），跌破硬成本红线 ¥{product['redline_cny']:g}，黑卡/杀猪/日抛号风险极高。",
                }
            )
        elif ratio < 0.65:
            score += 38
            reasons.append(
                {
                    "code": "price-extreme-discount",
                    "severity": "high",
                    "detail": f"报价 ¥{price_cny:g} 仅为官方参考价 ¥{official_cny:g} 的 {ratio:.0%}，不符合正常代充成本结构。",
                }
            )
        elif (product_key != "custom" and price_cny < product["warn_cny"]) or ratio < 0.85:
            score += 18
            reasons.append(
                {
                    "code": "price-below-market",
                    "severity": "medium",
                    "detail": f"报价 ¥{price_cny:g} 低于官方参考价 ¥{official_cny:g}（{ratio:.0%}），需重点核验是否为拼车/黑卡/异区低价号。",
                }
            )

    channel_lower = channel.lower().strip()
    if any(k in channel_lower for k in ["tg", "telegram", "wechat-direct", "private", "口令", "usdt"]):
        score += 12
        reasons.append(
            {
                "code": "unprotected-channel",
                "severity": "medium",
                "detail": f"交易链路（{channel}）缺乏第三方资金担保，一旦发生删记录或拉黑几乎无法原路追回。",
            }
        )

    for flag in flags:
        f = flag.strip()
        if f in BUYER_FLAGS:
            meta = BUYER_FLAGS[f]
            score += meta["weight"]
            reasons.append(
                {
                    "code": f,
                    "severity": "high" if meta["weight"] >= 25 else "medium",
                    "detail": meta["label"],
                }
            )
            if meta["question"] not in questions:
                questions.append(meta["question"])

    score = min(score, 100)
    if score >= 60:
        level = "RED"
        verdict = "高危拦截：建议立刻停止付款，切勿转账或交出主账号凭据。"
    elif score >= 30:
        level = "YELLOW"
        verdict = "中危预警：务必先完成全网曝光检索与下方 3 句反问核验，确认后再决定。"
    else:
        level = "GREEN"
        verdict = "暂未命中明显高危红线：仍建议走可追溯渠道，并用 SubGuard 留存本地交易回执与翻车提醒。"

    for dq in DEFAULT_QUESTIONS:
        if len(questions) >= 3:
            break
        if dq not in questions:
            questions.append(dq)

    return {
        "mode": "buyer_triage",
        "checked_at": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds"),
        "product": product["name"],
        "official_ref_cny": official_cny,
        "quoted_cny": price_cny,
        "seller": seller,
        "channel": channel,
        "risk_score": score,
        "risk_level": level,
        "verdict": verdict,
        "matched_signals": reasons,
        "counter_questions": questions[:3],
        "cross_check_links": build_search_links(seller),
        "disclaimer": "本结果仅基于公开官方定价常识与常见高危交易特征，供下单前交叉核验参考，不构成法律定性。",
    }


def evaluate_merchant_order(
    amount_cny: float,
    qr_to_pay_sec: int,
    orders_in_1h: int,
    distinct_payers: int,
    first_time_buyer: bool,
    auto_deliver: bool,
    email_domain: str = "",
    has_anti_scam_watermark: bool = False,
    has_dynamic_memo: bool = False,
    order_id: str = "",
) -> Dict[str, Any]:
    score = 0
    signals: List[Dict[str, Any]] = []

    if qr_to_pay_sec >= 180:
        score += 32
        signals.append(
            {
                "code": "qr-latency-high",
                "severity": "high",
                "detail": f"生码到付款耗时 {qr_to_pay_sec} 秒（≥180 秒），高度符合骗子截码转发给外部第三方扫码的延迟特征。",
            }
        )
    elif qr_to_pay_sec >= 90:
        score += 16
        signals.append(
            {
                "code": "qr-latency-medium",
                "severity": "medium",
                "detail": f"生码到付款耗时 {qr_to_pay_sec} 秒（90~179 秒），高于正常本人扫码耗时。",
            }
        )

    if distinct_payers >= 2 and orders_in_1h >= 2:
        score += 38
        signals.append(
            {
                "code": "multi-payer-mismatch",
                "severity": "high",
                "detail": f"1 小时内关联 {orders_in_1h} 笔订单，但出现 {distinct_payers} 个不同实名付款人，典型「同源异付」三角跑分信号。",
            }
        )
    elif orders_in_1h >= 4:
        score += 20
        signals.append(
            {
                "code": "burst-orders",
                "severity": "medium",
                "detail": f"1 小时内连下 {orders_in_1h} 笔订单，疑似脚本或团伙集中套卡密。",
            }
        )

    if first_time_buyer and amount_cny >= 500:
        score += 20
        signals.append(
            {
                "code": "new-buyer-high-ticket",
                "severity": "high",
                "detail": f"新客首次下单即达 ¥{amount_cny:g}（≥¥500），高客单卡密被骗子盯上概率高。",
            }
        )

    if auto_deliver and amount_cny >= 300:
        score += 15
        signals.append(
            {
                "code": "high-value-auto-deliver",
                "severity": "medium",
                "detail": "高客单订单开启全自动秒发卡密，一旦卷入三角诈骗几乎没有追回窗口。",
            }
        )

    domain = email_domain.strip().lower()
    if domain in {"icloud.com", "tempmail.com", "guerrillamail.com", "10minutemail.com", "mailinator.com"}:
        score += 10
        signals.append(
            {
                "code": "disposable-or-alias-email",
                "severity": "low",
                "detail": f"收货邮箱域名（{domain}）易批量生成隐藏别名，建议结合付款人一致性核验。",
            }
        )

    if not has_anti_scam_watermark:
        score += 8
        signals.append(
            {
                "code": "naked-qr-no-watermark",
                "severity": "low",
                "detail": "收款码未叠加防借壳警示水印，极易被直接转发给外部陪玩/兼职/交友受害者扫码。",
            }
        )

    if not has_dynamic_memo:
        score += 8
        signals.append(
            {
                "code": "no-dynamic-memo",
                "severity": "low",
                "detail": "未要求付款人手写动态订单备注口令，难以证明付款人知晓所购商品为 AI 订阅。",
            }
        )

    score = min(score, 100)
    if score >= 65:
        action = "BLOCK_REFUND"
        level = "RED"
        advice = "高危三角诈骗单：立刻暂停发卡！请人工核验付款人本人购买意图；如无法核实，建议原路退回并留存订单 IP/时间戳日志。"
    elif score >= 35:
        action = "HOLD_VERIFY"
        level = "YELLOW"
        advice = "中危挂起：关闭自动秒发，要求下单人提供支付宝账单详情页截图并核对动态备注口令后再发货。"
    else:
        action = "ALLOW"
        level = "GREEN"
        advice = "常规放行：仍建议开启 90 秒短效码与防借壳反诈水印。"

    return {
        "mode": "merchant_anti_triangle",
        "order_id": order_id or f"ORD-{dt.datetime.now().strftime('%H%M%S')}",
        "checked_at": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds"),
        "amount_cny": amount_cny,
        "risk_score": score,
        "risk_level": level,
        "recommended_action": action,
        "advice": advice,
        "matched_signals": signals,
    }


def make_ics(receipt_id: str, product_name: str, seller: str, created: dt.datetime) -> str:
    checkpoints = [
        (3, "【第3天核验】检查是否异区日抛号/风控异常"),
        (7, "【第7天核验】检查是否黑卡拒付/掉订阅"),
        (27, "【第27天核验】到期前检查续费协议与续订状态"),
    ]
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//SubGuard//AI Subscription Watch//CN",
        "CALSCALE:GREGORIAN",
    ]
    stamp = created.astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for days, title in checkpoints:
        target = (created + dt.timedelta(days=days)).strftime("%Y%m%d")
        next_day = (created + dt.timedelta(days=days + 1)).strftime("%Y%m%d")
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{receipt_id}-d{days}@subguard.local",
                f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{target}",
                f"DTEND;VALUE=DATE:{next_day}",
                f"SUMMARY:{title} ({product_name})",
                f"DESCRIPTION:SubGuard 本地存证编号 {receipt_id} | 卖家 {seller} | 如发现掉订阅/异常封号请立即截图留证并核对承诺条款。",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def cmd_record(args: argparse.Namespace) -> Dict[str, Any]:
    now = dt.datetime.now(dt.timezone.utc).astimezone()
    product = PRODUCTS.get(args.product, PRODUCTS["custom"])
    payload = {
        "schema": "subguard.receipt.v1",
        "created_at": now.isoformat(timespec="seconds"),
        "product_key": args.product,
        "product_name": product["name"],
        "price_cny": args.price_cny,
        "seller": args.seller,
        "platform": args.platform,
        "payment": args.payment,
        "promise": args.promise,
        "notes": args.notes or "",
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    receipt_id = f"SG-{now.strftime('%Y%m%d-%H%M%S')}-{digest[:6].upper()}"
    payload["receipt_id"] = receipt_id
    payload["sha256"] = digest

    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"{receipt_id}.json"
    ics_path = out_dir / f"{receipt_id}.ics"

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ics_path.write_text(make_ics(receipt_id, product["name"], args.seller, now), encoding="utf-8")

    return {
        "ok": True,
        "receipt_id": receipt_id,
        "sha256": digest,
        "receipt_file": str(json_path),
        "calendar_file": str(ics_path),
    }


def redact_sensitive(text: str) -> str:
    text = re.sub(r"(\b1[3-9]\d)\d{4}(\d{4}\b)", r"\1****\2", text)
    text = re.sub(r"([\w.+-]{2})[\w.+-]*(@[\w.-]+)", r"\1***\2", text)
    return text


def cmd_dispute(args: argparse.Namespace) -> Dict[str, Any]:
    data = json.loads(Path(args.receipt).expanduser().read_text(encoding="utf-8"))
    if args.role == "merchant":
        md = (
            f"# 商户无辜卷入三角诈骗申诉说明（草稿）\n\n"
            f"- 存证编号：`{data.get('receipt_id', 'N/A')}`\n"
            f"- 存证指纹（SHA-256）：`{data.get('sha256', 'N/A')}`\n"
            f"- 订单时间：{data.get('created_at', 'N/A')}\n"
            f"- 涉及金额：¥{data.get('price_cny', 'N/A')}\n"
            f"- 商品类型：{data.get('product_name', '数字订阅服务')}\n\n"
            f"## 客观情况说明\n"
            f"1. 本商户从事正常数字商品/订阅服务销售，系第三方不法分子冒用本商户收款码对外部付款人实施三角诈骗，导致款项进入本账户且自动/正常交付了数字商品。\n"
            f"2. 发现异常投诉后，本商户已第一时间核查订单 IP、下单时间与发卡日志，并配合向实际受害付款人核实与原路退赔。\n"
            f"3. 附原始交易时间线、交付记录与退赔凭证（提交前请补充真实脱敏截图）。\n"
        )
    else:
        md = (
            f"# AI 订阅交易异常客观记录（脱敏版）\n\n"
            f"- 存证编号：`{data.get('receipt_id', 'N/A')}`\n"
            f"- 本地存证指纹（SHA-256）：`{data.get('sha256', 'N/A')}`\n"
            f"- 交易时间：{data.get('created_at', 'N/A')}\n"
            f"- 交易标的：{data.get('product_name', 'N/A')}（实付 ¥{data.get('price_cny', 'N/A')}）\n"
            f"- 沟通渠道 / 支付方式：{redact_sensitive(str(data.get('platform', '')))} / {redact_sensitive(str(data.get('payment', '')))}\n"
            f"- 对方账号标识：{redact_sensitive(str(data.get('seller', '')))}\n"
            f"- 交易前对方书面承诺：{redact_sensitive(str(data.get('promise', '')))}\n\n"
            f"## 后续核查清单\n"
            f"- [ ] 保留原始付款账单详情截图（含商户单号/交易号）\n"
            f"- [ ] 保留官方封号/取消订阅邮件原文\n"
            f"- [ ] 保留对方沟通、删记录或拒绝售后截图\n\n"
            f"> 免责声明：以上内容仅陈述个人客观交易时间线与留存凭证，供交叉核验与申诉参考。\n"
        )
    return {"ok": True, "role": args.role, "markdown": md}


def cmd_audit_csv(args: argparse.Namespace) -> Dict[str, Any]:
    rows_out: List[Dict[str, Any]] = []
    with Path(args.input).expanduser().open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            res = evaluate_merchant_order(
                order_id=row.get("order_id", ""),
                amount_cny=float(row.get("amount_cny", 0) or 0),
                qr_to_pay_sec=int(float(row.get("qr_to_pay_sec", 0) or 0)),
                orders_in_1h=int(float(row.get("orders_in_1h", 1) or 1)),
                distinct_payers=int(float(row.get("distinct_payers", 1) or 1)),
                first_time_buyer=str(row.get("first_time_buyer", "")).strip().lower() in {"1", "true", "yes", "y"},
                auto_deliver=str(row.get("auto_deliver", "")).strip().lower() in {"1", "true", "yes", "y"},
                email_domain=row.get("email_domain", ""),
                has_anti_scam_watermark=str(row.get("has_anti_scam_watermark", "")).strip().lower() in {"1", "true", "yes", "y"},
                has_dynamic_memo=str(row.get("has_dynamic_memo", "")).strip().lower() in {"1", "true", "yes", "y"},
            )
            rows_out.append(res)
    summary = {
        "total": len(rows_out),
        "red_block": sum(1 for r in rows_out if r["risk_level"] == "RED"),
        "yellow_hold": sum(1 for r in rows_out if r["risk_level"] == "YELLOW"),
        "green_allow": sum(1 for r in rows_out if r["risk_level"] == "GREEN"),
    }
    return {"ok": True, "summary": summary, "orders": rows_out}


def main() -> int:
    parser = argparse.ArgumentParser(description="SubGuard — AI 代充防骗排雷 & 反三角诈骗风控 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_buyer = sub.add_parser("check-buyer", help="买家下单前 30 秒风险体检")
    p_buyer.add_argument("--product", choices=list(PRODUCTS.keys()), default="chatgpt-pro")
    p_buyer.add_argument("--price-cny", type=float, required=True)
    p_buyer.add_argument("--official-usd", type=float, default=None)
    p_buyer.add_argument("--seller", default="")
    p_buyer.add_argument("--channel", default="x-to-wechat")
    p_buyer.add_argument("--flags", default="", help="逗号分隔的风险特征码")

    p_rec = sub.add_parser("record", help="生成不可被双向删除的本地交易回执和 .ics 核验提醒")
    p_rec.add_argument("--product", choices=list(PRODUCTS.keys()), default="chatgpt-plus")
    p_rec.add_argument("--price-cny", type=float, required=True)
    p_rec.add_argument("--seller", required=True)
    p_rec.add_argument("--platform", default="X / WeChat")
    p_rec.add_argument("--payment", default="Alipay")
    p_rec.add_argument("--promise", required=True)
    p_rec.add_argument("--notes", default="")
    p_rec.add_argument("--out-dir", default="./receipts")

    p_merch = sub.add_parser("check-merchant", help="卖家/发卡站单笔订单三角诈骗风险评估")
    p_merch.add_argument("--order-id", default="")
    p_merch.add_argument("--amount-cny", type=float, required=True)
    p_merch.add_argument("--qr-to-pay-sec", type=int, default=30)
    p_merch.add_argument("--orders-in-1h", type=int, default=1)
    p_merch.add_argument("--distinct-payers", type=int, default=1)
    p_merch.add_argument("--first-time-buyer", action="store_true")
    p_merch.add_argument("--auto-deliver", action="store_true")
    p_merch.add_argument("--email-domain", default="")
    p_merch.add_argument("--has-anti-scam-watermark", action="store_true")
    p_merch.add_argument("--has-dynamic-memo", action="store_true")

    p_csv = sub.add_parser("audit-csv", help="批量审计发卡站订单 CSV")
    p_csv.add_argument("--input", required=True)

    p_disp = sub.add_parser("dispute", help="从本地存证生成脱敏时间线/申诉草稿")
    p_disp.add_argument("--receipt", required=True)
    p_disp.add_argument("--role", choices=["buyer", "merchant"], default="buyer")

    args = parser.parse_args()
    if args.command == "check-buyer":
        flags = [x for x in args.flags.split(",") if x.strip()]
        out = evaluate_buyer(
            args.product, args.price_cny, args.seller, args.channel, flags, args.official_usd
        )
    elif args.command == "record":
        out = cmd_record(args)
    elif args.command == "check-merchant":
        out = evaluate_merchant_order(
            order_id=args.order_id,
            amount_cny=args.amount_cny,
            qr_to_pay_sec=args.qr_to_pay_sec,
            orders_in_1h=args.orders_in_1h,
            distinct_payers=args.distinct_payers,
            first_time_buyer=args.first_time_buyer,
            auto_deliver=args.auto_deliver,
            email_domain=args.email_domain,
            has_anti_scam_watermark=args.has_anti_scam_watermark,
            has_dynamic_memo=args.has_dynamic_memo,
        )
    elif args.command == "audit-csv":
        out = cmd_audit_csv(args)
    elif args.command == "dispute":
        out = cmd_dispute(args)
    else:
        return 1

    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
