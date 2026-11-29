# Taku OS 本地开发路径实测验收记录（Phone-Free SDK + God Mode Plugin Host）

- **测试日期**：2026-11-30
- **测试环境**：macOS Apple Silicon · Node `v22.23.2` · OpenJDK `17.0.21` · Python 3
- **Taku OS 源码版本**：`Taku-OS/taku-os` commit `663cbc1`
- **验证边界说明（如实披露）**：本次实测采用 Taku OS 官方文档提供的**免真机开发路径**（`sdk/cli/taku.mjs` + `system/plugins` JVM God Mode Plugin Host + `taku-plugin godmode mcp` 聚合桥接），**未刷入 Pixel 9 真机或启动完整 Android 17 ARM64 镜像**。Android 设备端部署仍需配合设备支持与运行环境单独验证。

---

## 1. 官方 SDK CLI（`sdk/cli/taku.mjs`）实测

```sh
env -u TAKU_OS_TRANSPORT -u TAKU_OS_SERIAL node sdk/cli/taku.mjs call methods.list
env -u TAKU_OS_TRANSPORT -u TAKU_OS_SERIAL node sdk/cli/taku.mjs call capabilities.list
env -u TAKU_OS_TRANSPORT -u TAKU_OS_SERIAL node sdk/cli/taku.mjs call extensions.list
```

- `methods.list` 返回 `ok: true`，共列出 12 个已实现接口（`system.info`、`displays.status`、`tasks.status`、`methods.list`、`capabilities.list`、`extensions.list` 以及 6 个 `audio.*` 接口）。
- `capabilities.list` 返回能力目录统计：`emulator_verified: 20`、`research: 37`、`device_verified: 0`。
- `extensions.list` 返回 2 个内置示例扩展：`device-report`、`screen-owner`。

## 2. 官方插件清单校验（`sdk/plugins/validate.mjs`）

```sh
node sdk/plugins/validate.mjs /path/to/subguard/taku-plugin/manifest.json
```

实测输出：

```json
{"ok":true,"errors":[]}
```

## 3. 编译并启动 Taku OS God Mode Plugin Host，实测安装与调用 SubGuard

```sh
bash system/plugins/build-host.sh /tmp/taku-godmode-build
java -cp /tmp/taku-godmode-build/taku-godmode-host.jar org.taku.plugins.host.Server /tmp/state /tmp/taku-godmode.sock &

bash taku-plugin/build.sh /tmp/pkg
taku-plugin godmode install /tmp/pkg/io.github.siuserxiaowei.subguard-1.0.0.zip
taku-plugin godmode list
taku-plugin godmode tools
```

实测关键结果：
- 插件包 `io.github.siuserxiaowei.subguard-1.0.0.zip`（SHA-256：`b83ba56064cecf5788263787da6a45dc4be02d654c65b7fd90cfc01b1472e038`）成功安装并进入 `state: "started"`、`health: "running"`。
- `taku-plugin godmode tools` 自动发现 3 个 MCP 工具：`check_buyer`、`check_merchant_order`、`create_receipt`，并关联 `skills/subguard/SKILL.md`。

### 实测 `call-tool`（3 个工具全部通过）

1. **买家 635 元低价 GPT Pro 杀猪单排雷**：
   ```sh
   taku-plugin godmode call-tool io.github.siuserxiaowei.subguard check_buyer '{"product":"chatgpt-pro","price_cny":635,"seller":"@demo_scam_case","channel":"wechat-direct","flags":["small-first-big-scam","direct-transfer-no-escrow","no-official-receipt"]}'
   ```
   输出：`[RED 100/100] ChatGPT Pro (月付) 报价 ¥635：高危拦截：建议立刻停止付款，切勿直转或交出主账号凭据。`

2. **卖家发卡站三角诈骗订单速判**（1450 元、260 秒生码到付款延迟、1 小时 5 单 4 个不同实名付款人）：
   ```sh
   taku-plugin godmode call-tool io.github.siuserxiaowei.subguard check_merchant_order '{"amount_cny":1450,"qr_to_pay_sec":260,"orders_in_1h":5,"distinct_payers":4,"first_time_buyer":true,"auto_deliver":true,"email_domain":"icloud.com"}'
   ```
   输出：`[RED 100/100 · BLOCK_REFUND]`

3. **生成防双向删除本地交易存证**：
   ```sh
   taku-plugin godmode call-tool io.github.siuserxiaowei.subguard create_receipt '{"product":"ChatGPT Plus 月付代充","price_cny":168,"seller":"@verified_demo","payment":"Alipay","promise":"正规官充独享，质保30天，掉订阅原路退"}'
   ```
   输出：`SG-20261130-000900-8A02DD`（含完整 SHA-256 指纹及第 3/7/27 天核验日期）。

## 4. `taku-plugin godmode mcp` 聚合桥接与完整生命周期实测

- 通过 `taku-plugin godmode mcp` 发送标准 MCP `initialize` → `tools/list` → `tools/call`，成功暴露聚合工具名：
  - `io_github_siuserxiaowei_subguard__check_buyer`
  - `io_github_siuserxiaowei_subguard__check_merchant_order`
  - `io_github_siuserxiaowei_subguard__create_receipt`
- 调用 `io_github_siuserxiaowei_subguard__check_buyer` 成功返回 `[RED 82/100]` 风险结论。
- `disable`（`state: "stopped"`）→ `enable`（`state: "started"`）→ `remove`（`removed: true`）→ `shutdown`（`stopping: true`）全生命周期均返回 `ok: true`。
