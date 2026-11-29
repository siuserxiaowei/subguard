# SubGuard — AI 代充防骗排雷 & 反三角诈骗风控工具箱

> **开源、零后端、纯本地运行**｜同时提供 **免登录 Web 工具** 与 **Taku OS / Codex / Claude Code 开源 Community Skill**。

针对近期 X（Twitter）与中文 AI 社群高发的 **AI 订阅代充骗局**（杀猪低价单、假卡网清空订单、删 TG 双向记录、死 Key、封号克扣退款）以及代充/发卡商家侧遭遇的 **「二维码三角诈骗（借壳跑分封支付宝）」**，`SubGuard` 把一线防骗经验沉淀为一套可运行、可复用的开源工具与 Agent Skill。

---

## 核心功能一览

1. **买家 30 秒下单排雷（Web + CLI Skill）**
   - 自动比对官方公开定价与硬成本红线（ChatGPT Plus / Pro、Claude Pro / Max 5x / 20x、Cursor、Google AI Pro）
   - 扫描 12 条高频诈骗特征，一键生成 **X 曝光帖 / X 最新提及 / Google / Reddit** 交叉检索链接
   - 自动给出 **3 句针对性反问话术** 与可截图分享的《风险体检单》
2. **防双向删除本地交易存证 & 翻车窗口提醒（Web + CLI Skill）**
   - 把卖家 ID、支付方式、书面承诺条款生成 **SHA-256 存证指纹** 并保存在本地，卖家删记录或关站也删不掉
   - 一键导出 **`.ics` 日历提醒**，自动埋点 **第 3 天（防日抛号） / 第 7 天（防黑卡拒付掉订阅） / 第 27 天（防自动续费扣款）**
   - 翻车后一键导出**脱敏客观时间线**（只陈述事实与凭证，不下法律定罪结论）
3. **卖家 / 发卡站「反三角诈骗」收款码护盾（Web + CLI Skill）**
   - **纯浏览器本地 Canvas 合成防借壳水印收款码**：把醒目红黑反诈警示 + 动态备注口令直接焊在二维码四周，图片绝不上传服务器
   - **订单三角诈骗风控审计**：支持单笔速判与 CSV 批量审计（检测 `QR-to-Pay` 延迟异常、同源多实名付款、首次高客单自动发卡等信号）
   - 内置**商户无辜卷入三角诈骗申诉说明模板**

---

## 三种使用方式

### 方式一：直接打开 Taku Site 免费网页版（零安装）

- **Taku Site 在线版（推荐，含 Taku `storage.submissions` 新骗局线索投稿）**：`https://ai-term-radar.taku.site/`
- **GitHub Pages 静态镜像**：`https://siuserxiaowei.github.io/subguard/`（或本地打开 `docs/index.html`，核心风控与反诈水印合成 100% 浏览器本地运行）

### 方式二：作为 Taku OS God Mode `tool-provider` 插件安装与调用（已实测通过）

本仓库 `taku-plugin/` 目录提供了一个通过 Taku OS 官方 `sdk/plugins/validate.mjs` 校验的完整 `tool-provider` 插件包（`io.github.siuserxiaowei.subguard`），已在 `Taku-OS/taku-os@663cbc1` 的官方 JVM God Mode Plugin Host 与 `taku-plugin godmode mcp` 桥接下完成全生命周期实测（详见 [docs/taku-os-verification.md](docs/taku-os-verification.md)）：

```bash
# 1. 打包插件 ZIP 与 SHA-256
bash taku-plugin/build.sh /tmp/subguard-pkg

# 2. 安装到 Taku OS God Mode Host 并调用
taku-plugin godmode install /tmp/subguard-pkg/io.github.siuserxiaowei.subguard-1.0.0.zip
taku-plugin godmode tools
taku-plugin godmode call-tool io.github.siuserxiaowei.subguard check_buyer \
  '{"product":"chatgpt-pro","price_cny":635,"seller":"@demo","channel":"wechat-direct","flags":["small-first-big-scam","direct-transfer-no-escrow"]}'
```

### 方式三：作为 Skill 装进 Taku OS / Codex / Claude Code（或直接运行 CLI）

本仓库遵循公开 Skill 目录规范（`skills/subguard/SKILL.md` + `skills/subguard/agents/openai.yaml`）：

- **在 Taku OS（Research Preview）中**：在 Skills Community 源中添加公开仓库 `siuserxiaowei/subguard`（目录 `skills`），详见 [Taku OS 开发者文档](https://docs.taku.ai) 与 [Taku OS GitHub](https://github.com/Taku-OS/taku-os)。
- **在本地 CLI / Codex / Claude Code 中直接运行**（仅依赖 Python 3 标准库）：

```bash
# 1. 买家下单前 30 秒排雷
python3 skills/subguard/scripts/subguard.py check-buyer \
  --product chatgpt-pro \
  --price-cny 635 \
  --seller "@example_seller" \
  --channel "wechat-direct" \
  --flags "small-first-big-scam,direct-transfer-no-escrow,no-official-receipt"

# 2. 生成防双向删除本地回执 + .ics 翻车提醒日历
python3 skills/subguard/scripts/subguard.py record \
  --product chatgpt-plus \
  --price-cny 168 \
  --seller "@example_vendor" \
  --promise "官方直充独享，质保30天，掉订阅按天原路退" \
  --out-dir ./receipts

# 3. 卖家/发卡站单笔三角诈骗风控检测
python3 skills/subguard/scripts/subguard.py check-merchant \
  --amount-cny 1450 \
  --qr-to-pay-sec 260 \
  --orders-in-1h 5 \
  --distinct-payers 4 \
  --first-time-buyer \
  --auto-deliver \
  --email-domain "icloud.com"
```

---

## 合规与安全边界

- 本项目**不绕过**任何平台登录态，**不读取**微信/支付宝受保护支付窗口，**不采集**任何用户数据。
- 所有风险评分均基于官方公开价格常识与历史高发欺诈行为模式，仅供交易前交叉核验参考，不构成法律意义上的定罪或背书。
- 与 Taku OS 相关的系统级能力讨论请以 [Taku OS 官方仓库](https://github.com/Taku-OS/taku-os) 与当前 Research Preview Build 实际文档为准。

## License

[Apache-2.0](LICENSE)
