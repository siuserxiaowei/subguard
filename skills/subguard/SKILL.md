---
name: subguard
description: AI subscription & recharge anti-scam triage, tamper-evident local receipt journaling, and merchant anti-triangle-scam risk checker. Works in Taku OS, Codex, and Claude Code.
---

# SubGuard — AI 代充防骗排雷 & 反三角诈骗风控 Skill

`subguard` 是一个面向 **AI 订阅买家** 与 **合规发卡/代充商家** 的开源本地风控 Skill，兼容 **Taku OS Community Skills**、**Codex** 与 **Claude Code**。

它的设计目标很务实：**只基于公开定价底线、可核验的交易行为特征与本地存证做事，绝不下法律意义上的“定罪”结论，也不替代官方支付渠道。**

## 适用场景

1. **买家下单前 30 秒排雷（`check-buyer`）**
   - 核对报价与官方硬成本的偏离度（识别低价黑卡/杀猪盘/共享车/日抛号高危信号）
   - 扫描 12 类高频诈骗链路特征（小额秒到大额收割、只留 TG 且锁群表情、私转微信/口令红包/USDT 无担保、发死 Key/验号套娃、退款克扣差价等）
   - 生成一键交叉核验检索链接（X 曝光帖 / X 评论区 / Google / Trustpilot）与 3 句专业反问话术
2. **交易中防双向删除留痕 + 翻车窗口日历提醒（`record`）**
   - 把卖家 ID、平台、金额、核心承诺（独享/官充/质保/退款规则）写入本地 JSON 并生成 SHA-256 存证指纹
   - 同步导出 `.ics` 日历文件，自动埋点 **第 3 天（防日抛号/异地风控）**、**第 7 天（防黑卡拒付/掉订阅）**、**第 27 天（防自动续费/到期核验）**
3. **卖家/发卡站「反三角诈骗（借壳跑分）」风控审计（`check-merchant`）**
   - 对单笔或批量导出的订单 CSV/JSON 进行三角诈骗打分（`QR-to-Pay` 延迟异常、同源多笔异名支付宝付款、首次高客单自动发卡、批量临时/iCloud 邮箱等）
   - 输出 `ALLOW / HOLD_VERIFY / BLOCK_REFUND` 处置建议
4. **翻车后脱敏时间线 & 申诉包生成（`dispute`）**
   - 读取本地存证记录，自动脱敏隐私信息，输出客观时间线（仅陈述事实与凭证，用于社区避雷或支付平台申诉参考）

## 使用方式（本地脚本，零第三方付费依赖）

脚本路径：`scripts/subguard.py`（仅依赖 Python 3 标准库）。

### 1. 买家下单前排雷

```bash
python3 scripts/subguard.py check-buyer \
  --product chatgpt-pro \
  --price-cny 635 \
  --seller "@example_seller" \
  --channel "x-to-wechat" \
  --flags "small-first-big-scam,direct-transfer-no-escrow,no-official-receipt"
```

### 2. 生成防删本地交易回执 + `.ics` 翻车窗口提醒

```bash
python3 scripts/subguard.py record \
  --product chatgpt-plus \
  --price-cny 168 \
  --seller "@trusted_vendor" \
  --platform "X/WeChat" \
  --payment "Alipay" \
  --promise "官方直充独享，质保30天，掉订阅按天原路退" \
  --out-dir ./receipts
```

### 3. 卖家/发卡站反三角诈骗订单体检

```bash
python3 scripts/subguard.py check-merchant \
  --amount-cny 1450 \
  --qr-to-pay-sec 260 \
  --orders-in-1h 5 \
  --distinct-payers 4 \
  --first-time-buyer \
  --auto-deliver \
  --email-domain "icloud.com"
```

批量审计 CSV 订单（需包含列 `order_id,amount_cny,qr_to_pay_sec,orders_in_1h,distinct_payers,first_time_buyer,auto_deliver,email_domain`）：

```bash
python3 scripts/subguard.py audit-csv --input orders.csv
```

### 4. 从本地存证导出脱敏时间线

```bash
python3 scripts/subguard.py dispute --receipt ./receipts/<receipt_id>.json --role buyer
```

## 合规与边界说明

- 本 Skill **不绕过**任何平台登录态，**不读取**微信/支付宝受保护支付窗口，也**不连接**未授权第三方黑灰产接口。
- 风险评分仅基于公开官方定价常识与历史高发诈骗行为模式，结果仅供下单前或发货前交叉核验参考，不构成法律定性。
- 在 **Taku OS** 环境下安装后，可通过 Agent 结合用户主动提供的截图、对话文本或导出的订单文件调用本 Skill；具体系统能力以当前 Taku OS Research Preview 版本实际权限为准。

详见 `references/scam-patterns.md` 了解完整规则库与参考价格基准。
