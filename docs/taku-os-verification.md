# Taku OS 1.4.0（Android 17）实测验收记录

- **测试日期**：2026-11-30
- **测试环境**：Apple Silicon Mac · Android Emulator `37.3.10.0` (arm64) · ADB `37.0.3` · Node `v22.23.2` · OpenJDK `17.0.21`
- **镜像来源与校验**：`TakuOS-emulator-arm64-images.tar.gz`（Release `v1.4.0-20261118070714`，SHA-256 `1f086efaa4e658079ae83366af4cecb942a11b735964454b7a637caedbf3323d` 校验 `OK`）
- **实测系统版本**：`TakuOS1.4.0-20261119003000` / Android `17` / API `37` / `arm64-v8a` / `userdebug` / SELinux `Enforcing`
- **验证边界（如实披露）**：本次实测运行在 Apple Silicon Mac 的 **ARM64 官方模拟器（`emulator-5580`）** 及本地 JVM 开发宿主上，**未刷入 Pixel 9 实体机**，也未在模拟器内绑定付费在线模型账号进行多轮自然语言对话；实测重点覆盖系统冷启动、官方 SDK 探测、原生 Android 17 God Mode 插件安装/调用/MCP 桥接与 UI 呈现。

---

## 1. ARM64 模拟器冷启动与官方 SDK 探测（`emulator-5580`）

- 启动命令：`python3 image/emulator/start.py --images taku-emu --avd-home ~/.taku-avd --name TakuOS_1_4_0 --port 5580`
- 冷启动至 `sys.boot_completed=1` 耗时：**约 8 秒**。
- 系统预装包确认：`org.agentos.agent`、`org.agentos.assistant`、`org.agentos.memory`、`org.agentos.audio`、`org.agentos.surfaces`、`org.taku.plugins.ui`、`org.taku.widgets`。
- 官方 SDK 实测（`node sdk/cli/taku.mjs`）：
  - `system.info --transport adb --serial emulator-5580` → `ok: true`（Android 17 / API 37 / `Taku Lineage Island Development` / SELinux `Enforcing`）
  - `displays.status --transport adb --serial emulator-5580` → `ok: true`，实测检测到 `displayIds: [0, 2]`（主屏 + 独立逻辑屏）
  - `tasks.status --transport adb --serial emulator-5580`（UID 2000 shell 身份）→ `PERMISSION_DENIED: Task metadata requires root or system UID`（验证了非 root 权限边界）

## 2. Android 17 真机环境实装并运行 SubGuard God Mode 插件（`taku-plugin-android/`）

由于 Android 17 系统内默认提供 `/system/bin/sh` 而非 Python，我们为 Android 端编写了零外部依赖的 POSIX shell MCP 插件包 `taku-plugin-android/`（通过官方 `sdk/plugins/validate.mjs` 返回 `{"ok":true,"errors":[]}`）：

```sh
adb -s emulator-5580 push taku-plugin-android /data/local/tmp/subguard-android
adb -s emulator-5580 shell 'taku-plugin godmode install /data/local/tmp/subguard-android'
adb -s emulator-5580 shell 'taku-plugin godmode tools'
```

实测结果：
- 安装立即返回 `state: "started"`、`health: "running"`，在 Taku OS 原生 Android 应用 `org.taku.plugins.ui/.PluginActivity`（God Mode Plugins）界面中实时显示 `io.github.siuserxiaowei.subguard · started` 及 `DISABLE / RELOAD / REMOVE` 控制按钮。
- 手机端实时执行 `taku-plugin godmode call-tool`（全部返回 `ok: true` 且 `runtime: "on-device-android17"`）：
  - `check_buyer`（635 元 GPT Pro + 杀猪/私转原话）→ `[RED 100/100] 高危拦截`
  - `check_merchant_order`（1450 元 / 260s 延迟 / 4 个不同付款人）→ `[RED 100/100 · BLOCK_REFUND]`
  - `rescue_plan`（`wechat_alipay`）→ 返回 4 步微信/支付宝直转被拉黑 5 分钟止损清单与防二次诈骗红线
- 手机端实时执行 `taku-plugin godmode mcp`（`initialize` → `tools/list` → `tools/call`）：成功暴露 `io_github_siuserxiaowei_subguard__check_buyer`、`check_merchant_order`、`rescue_plan` 并完成实调。
