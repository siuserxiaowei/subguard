#!/system/bin/sh
# SubGuard On-Device MCP Tool Provider for Taku OS (Android 17 / POSIX sh)
# Zero external dependencies — runs natively inside Taku OS God Mode Host.

while IFS= read -r line; do
  id=$(printf '%s' "$line" | sed -n 's/.*"id"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
  [ -n "$id" ] || continue

  case "$line" in
    *'"initialize"'*)
      printf '{"jsonrpc":"2.0","id":%s,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"taku-subguard-android","version":"1.1.0"}}}\n' "$id"
      ;;
    *'"tools/list"'*)
      printf '{"jsonrpc":"2.0","id":%s,"result":{"tools":[{"name":"check_buyer","description":"Evaluate an AI subscription recharge quote and chat text on-device before paying","inputSchema":{"type":"object","properties":{"product":{"type":"string"},"price_cny":{"type":"number"},"chat_text":{"type":"string"}},"additionalProperties":true}},{"name":"check_merchant_order","description":"Score a card-shop/recharge order for QR-code triangle scam risk on-device","inputSchema":{"type":"object","properties":{"amount_cny":{"type":"number"},"qr_to_pay_sec":{"type":"integer"},"distinct_payers":{"type":"integer"}},"additionalProperties":true}},{"name":"rescue_plan","description":"Return immediate 5-minute stop-loss actions when already scammed (wechat_alipay, blackcard, tg_usdt, merchant_triangle)","inputSchema":{"type":"object","properties":{"scenario":{"type":"string"}},"additionalProperties":true}}]}}\n' "$id"
      ;;
    *'"tools/call"'*)
      case "$line" in
        *'"check_merchant_order"'*)
          amount=$(printf '%s' "$line" | sed -n 's/.*"amount_cny"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
          latency=$(printf '%s' "$line" | sed -n 's/.*"qr_to_pay_sec"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
          payers=$(printf '%s' "$line" | sed -n 's/.*"distinct_payers"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
          [ -n "$amount" ] || amount=0
          [ -n "$latency" ] || latency=30
          [ -n "$payers" ] || payers=1
          score=0
          [ "$latency" -ge 180 ] && score=$((score + 35))
          [ "$payers" -ge 2 ] && score=$((score + 40))
          [ "$amount" -ge 500 ] && score=$((score + 25))
          [ "$score" -gt 100 ] && score=100
          if [ "$score" -ge 65 ]; then
            level="RED"; action="BLOCK_REFUND"
            msg="[RED ${score}/100 · BLOCK_REFUND] 高危三角诈骗单（金额¥${amount}，延迟${latency}s，${payers}个不同付款人）：立刻暂停自动发卡，核实付款人购买意图，无法核实请原路退回。"
          elif [ "$score" -ge 35 ]; then
            level="YELLOW"; action="HOLD_VERIFY"
            msg="[YELLOW ${score}/100 · HOLD_VERIFY] 中危挂起：暂停秒发，要求下单人核对支付宝账单与动态口令备注后再发卡。"
          else
            level="GREEN"; action="ALLOW"
            msg="[GREEN ${score}/100 · ALLOW] 暂未命中明显三角诈骗异常信号，仍建议套用防借壳水印收款码。"
          fi
          printf '{"jsonrpc":"2.0","id":%s,"result":{"content":[{"type":"text","text":"%s"}],"structuredContent":{"plugin":"io.github.siuserxiaowei.subguard","runtime":"on-device-android17","risk_level":"%s","risk_score":%s,"recommended_action":"%s"}}}\n' "$id" "$msg" "$level" "$score" "$action"
          ;;
        *'"rescue_plan"'*)
          case "$line" in
            *merchant_triangle*)
              msg="【卖家三角诈骗紧急止损】1) 60秒内关停高客单自动发卡，更换红黑防借壳水印码+90秒短效码；2) 导出后台下单IP/时间差/卡密核销日志；3) 在支付宝官方投诉通道向受害路人原路退赔并取得撤诉谅解申请解封。"
              ;;
            *blackcard*)
              msg="【黑卡封号/克扣退款止损】1) 完整保留官方封号与全额退款邮件原文；2) 本人Apple ID/外币卡付款走 reportaproblem.apple.com 或银行争议；3) 代充方代付克扣差价时，凭官方退款邮件+聊天承诺走支付投诉并客观时间线留证。"
              ;;
            *tg_usdt*)
              msg="【TG/USDT被删记录止损】1) 立刻锁存对方数字UID、收款地址与链上TxID；2) 链上不可逆，绝不交任何所谓黑客追回费/Gas费（100%二次诈骗）；3) 将涉诈地址与TxID公开标记防同马甲继续骗人。"
              ;;
            *)
              msg="【微信/支付宝直转被拉黑5分钟止损】1) 立刻录屏保留聊天+支付账单单号/商户单号；2) 在支付宝账单「对此订单有疑问-投诉」或微信「腾讯卫士」提交涉诈举报；3) 金额达标带流水去派出所做笔录；4) 绝不信私信里的付费追款黑客（二次杀猪盘）！"
              ;;
          esac
          printf '{"jsonrpc":"2.0","id":%s,"result":{"content":[{"type":"text","text":"%s"}],"structuredContent":{"plugin":"io.github.siuserxiaowei.subguard","runtime":"on-device-android17","tool":"rescue_plan"}}}\n' "$id" "$msg"
          ;;
        *)
          price=$(printf '%s' "$line" | sed -n 's/.*"price_cny"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
          [ -n "$price" ] || price=0
          score=0
          case "$line" in
            *chatgpt-pro*|*claude-max-20x*)
              [ "$price" -gt 0 ] && [ "$price" -lt 900 ] && score=$((score + 45))
              ;;
            *claude-max-5x*)
              [ "$price" -gt 0 ] && [ "$price" -lt 500 ] && score=$((score + 45))
              ;;
            *chatgpt-plus*|*claude-pro*|*cursor-pro*)
              [ "$price" -gt 0 ] && [ "$price" -lt 95 ] && score=$((score + 45))
              ;;
          esac
          case "$line" in *口令*|*直转*|*USDT*|*usdt*|*不走平台*) score=$((score + 28)) ;; esac
          case "$line" in *先买*|*20刀*|*升级*|*内部渠道*|*半价*|*五折*) score=$((score + 30)) ;; esac
          case "$line" in *验号费*|*解冻费*|*TG*|*tg*|*借钱*) score=$((score + 25)) ;; esac
          [ "$score" -gt 100 ] && score=100
          if [ "$score" -ge 60 ]; then
            level="RED"
            msg="[RED ${score}/100] 高危拦截（报价¥${price}）：跌破官方硬成本或命中杀猪/无担保私转红线！建议立刻停付，先反问官方扣款账单与原路全额退赔条款。"
          elif [ "$score" -ge 28 ]; then
            level="YELLOW"
            msg="[YELLOW ${score}/100] 中危预警（报价¥${price}）：建议先去 X/V2EX/NodeSeek 查该卖家曝光记录并核验官方收据。"
          else
            level="GREEN"
            msg="[GREEN ${score}/100] 暂未命中高危红线（报价¥${price}）：仍建议走可追溯渠道并留存本地交易回执。"
          fi
          printf '{"jsonrpc":"2.0","id":%s,"result":{"content":[{"type":"text","text":"%s"}],"structuredContent":{"plugin":"io.github.siuserxiaowei.subguard","runtime":"on-device-android17","risk_level":"%s","risk_score":%s,"quoted_cny":%s}}}\n' "$id" "$msg" "$level" "$score" "$price"
          ;;
      esac
      ;;
    *)
      printf '{"jsonrpc":"2.0","id":%s,"result":{}}\n' "$id"
      ;;
  esac
done
