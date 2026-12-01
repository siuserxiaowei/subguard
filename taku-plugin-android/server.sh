#!/system/bin/sh
# SubGuard v1.2.0 On-Device MCP Tool Provider for Taku OS (Android 17 / POSIX sh)
# Zero external dependencies — runs natively inside Taku OS God Mode Host.
# Encodes the 7-point card-shop anti-triangle AML checklist + buyer scam rules (Nov 2026).

while IFS= read -r line; do
  id=$(printf '%s' "$line" | sed -n 's/.*"id"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
  [ -n "$id" ] || continue

  case "$line" in
    *'"initialize"'*)
      printf '{"jsonrpc":"2.0","id":%s,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"taku-subguard-android","version":"1.2.0"}}}\n' "$id"
      ;;
    *'"tools/list"'*)
      printf '{"jsonrpc":"2.0","id":%s,"result":{"tools":[{"name":"check_buyer","description":"Evaluate an AI subscription recharge quote, $0.5 Pro 500 exploit dump, or third-party QR scam chat on-device before paying","inputSchema":{"type":"object","properties":{"product":{"type":"string"},"price_cny":{"type":"number"},"chat_text":{"type":"string"}},"additionalProperties":true}},{"name":"check_merchant_order","description":"Score a card-shop/recharge order against the 7-point anti-triangle AML defense (IP mismatch, 30s QR TTL, Pro no-CDK, 3-unpaid freeze + Feishu alert, original-route refund)","inputSchema":{"type":"object","properties":{"amount_cny":{"type":"number"},"qr_to_pay_sec":{"type":"integer"},"distinct_payers":{"type":"integer"},"ip_mismatch":{"type":"boolean"},"unpaid_streak":{"type":"integer"},"is_pro_cdk":{"type":"boolean"},"late_night":{"type":"boolean"}},"additionalProperties":true}},{"name":"rescue_plan","description":"Return immediate 5-minute stop-loss actions or compliant self-subscribe steps (wechat_alipay, blackcard, tg_usdt, merchant_triangle, self_subscribe)","inputSchema":{"type":"object","properties":{"scenario":{"type":"string"}},"additionalProperties":true}}]}}\n' "$id"
      ;;
    *'"tools/call"'*)
      case "$line" in
        *'"check_merchant_order"'*)
          amount=$(printf '%s' "$line" | sed -n 's/.*"amount_cny"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
          latency=$(printf '%s' "$line" | sed -n 's/.*"qr_to_pay_sec"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
          payers=$(printf '%s' "$line" | sed -n 's/.*"distinct_payers"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
          unpaid=$(printf '%s' "$line" | sed -n 's/.*"unpaid_streak"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
          [ -n "$amount" ] || amount=0
          [ -n "$latency" ] || latency=20
          [ -n "$payers" ] || payers=1
          [ -n "$unpaid" ] || unpaid=0
          score=0
          feishu="false"
          case "$line" in *'"ip_mismatch":true'*|*'ip_mismatch": true'*) score=$((score + 40)); feishu="true" ;; esac
          [ "$unpaid" -ge 3 ] && score=$((score + 35)) && feishu="true"
          if [ "$latency" -ge 120 ]; then
            score=$((score + 35))
          elif [ "$latency" -gt 30 ]; then
            score=$((score + 22))
          fi
          [ "$payers" -ge 2 ] && score=$((score + 40)) && feishu="true"
          [ "$amount" -ge 500 ] && score=$((score + 25))
          case "$line" in *'"is_pro_cdk":true'*|*'is_pro_cdk": true'*) score=$((score + 30)) ;; esac
          case "$line" in *'"late_night":true'*|*'late_night": true'*) score=$((score + 15)) ;; esac
          [ "$score" -gt 100 ] && score=100
          if [ "$score" -ge 65 ]; then
            level="RED"; action="BLOCK_AND_ORIGINAL_REFUND"
            msg="[RED ${score}/100 · BLOCK_AND_ORIGINAL_REFUND] 高危卡网三角洗钱单（金额¥${amount}，延迟${latency}s，连未付${unpaid}笔，异名付款${payers}人）：1) 立刻停止自动发卡密（Pro/5x/20x一律不发卡密）；2) 触发临时封禁并推送飞书人工解封告警；3) 退款严格只做原路退回；4) 收款码有效期压至30秒并强制校验下单与付款IP一致。"
          elif [ "$score" -ge 35 ]; then
            level="YELLOW"; action="HOLD_MANUAL_REVIEW"
            msg="[YELLOW ${score}/100 · HOLD_MANUAL_REVIEW] 中危挂起：暂停秒发，私域警惕主动索要卡密客户，核对下单/付款IP与动态口令备注后再人工放行。"
          else
            level="GREEN"; action="ALLOW_WITH_30S_QR"
            msg="[GREEN ${score}/100 · ALLOW_WITH_30S_QR] 暂未命中明显三角洗钱信号，仍请保持30秒付款码时效、单日设备限额与防借壳用途警示。"
          fi
          printf '{"jsonrpc":"2.0","id":%s,"result":{"content":[{"type":"text","text":"%s"}],"structuredContent":{"plugin":"io.github.siuserxiaowei.subguard","runtime":"on-device-android17","version":"1.2.0","risk_level":"%s","risk_score":%s,"recommended_action":"%s","feishu_alert_needed":%s,"refund_policy":"ORIGINAL_ROUTE_ONLY","qr_ttl_sec":30}}}\n' "$id" "$msg" "$level" "$score" "$action" "$feishu"
          ;;
        *'"rescue_plan"'*)
          case "$line" in
            *merchant_triangle*)
              msg="【卡网站长三角诈骗7条止损防线】1) Pro/5x/20x一律停发自动卡密改人工；2) 付款码有效时间压至30秒并校验下单IP与付款IP一致性；3) 同设备/IP设单日限额，连续3笔未付款自动封禁并推送飞书提醒人工解封；4) 退款严格只做原路退回（第一时间原路退赔受害者保支付宝通道）；5) 私域警惕主动索要卡密与凌晨集中大额陌生单。"
              ;;
            *self_subscribe*)
              msg="【国内合规自充3步告别代充】1) 申请招行万事达人民币IC借记卡(534293开头)或招行VISA全币种卡并设单笔安全限额；2) 绝不在网页端直接硬刷(CN BIN极易被Stripe拒付)；3) 走安卓Google Play内购，或港区Apple Pay/美区官网数字礼品卡完成稳定续费。"
              ;;
            *blackcard*)
              msg="【黑卡封号/克扣退款止损】1) 保留官方封号与全额退款邮件原文；2) 本人Apple ID/外币卡付款走 reportaproblem.apple.com 或银行争议；3) 代充方克扣20%卡台费或差价时，凭官方退款邮件+聊天承诺走支付投诉并留存客观时间线。"
              ;;
            *tg_usdt*)
              msg="【TG/USDT被删记录止损】1) 立刻锁存对方数字UID、收款地址与链上TxID；2) 链上不可逆，绝不交任何所谓黑客追回费/Gas费（100%二次诈骗）；3) 将涉诈地址与TxID公开标记防同马甲继续骗人。"
              ;;
            *)
              msg="【微信/支付宝直转或扫码被骗5分钟止损】1) 立刻录屏保留聊天+支付账单单号/商户单号；2) 在支付宝账单「对此订单有疑问-投诉」或微信「腾讯卫士」提交涉诈举报；3) 金额达标带流水去派出所做笔录；4) 绝不信私信里的付费追款黑客（二次杀猪盘）！"
              ;;
          esac
          printf '{"jsonrpc":"2.0","id":%s,"result":{"content":[{"type":"text","text":"%s"}],"structuredContent":{"plugin":"io.github.siuserxiaowei.subguard","runtime":"on-device-android17","version":"1.2.0","tool":"rescue_plan"}}}\n' "$id" "$msg"
          ;;
        *)
          price=$(printf '%s' "$line" | sed -n 's/.*"price_cny"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
          [ -n "$price" ] || price=0
          score=0
          case "$line" in
            *chatgpt-pro-500*|*pro500*|*Pro\ 500*)
              [ "$price" -gt 0 ] && [ "$price" -lt 2000 ] && score=$((score + 55))
              ;;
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
          case "$line" in *陪玩*|*公户*|*不会扣钱*|*续单异常*|*原路转回*) score=$((score + 60)) ;; esac
          case "$line" in *0.5*|*漏洞*|*甩库存*|*宽限期*) score=$((score + 45)) ;; esac
          case "$line" in *口令*|*直转*|*USDT*|*usdt*|*不走平台*|*币安UID*) score=$((score + 28)) ;; esac
          case "$line" in *先买*|*20刀*|*升级*|*内部渠道*|*半价*|*五折*|*补齐*|*尾款*) score=$((score + 30)) ;; esac
          case "$line" in *验号费*|*解冻费*|*TG*|*tg*|*借钱*|*我都被骗*) score=$((score + 25)) ;; esac
          [ "$score" -gt 100 ] && score=100
          if [ "$score" -ge 60 ]; then
            level="RED"
            msg="[RED ${score}/100] 高危拦截（报价¥${price}）：命中三角公户扫码诈骗、0.5美元漏洞Pro 500甩尾货或杀猪私转红线！立刻停止扫码/付款，切勿交出主号凭据。"
          elif [ "$score" -ge 28 ]; then
            level="YELLOW"
            msg="[YELLOW ${score}/100] 中危预警（报价¥${price}）：建议先查 X/V2EX/NodeSeek 曝光记录，核验卡网隐形扣费条款与官方扣款账单。"
          else
            level="GREEN"
            msg="[GREEN ${score}/100] 暂未命中高危红线（报价¥${price}）：仍建议走可追溯渠道或直接招行卡+Google Play/Apple Pay合规自充。"
          fi
          printf '{"jsonrpc":"2.0","id":%s,"result":{"content":[{"type":"text","text":"%s"}],"structuredContent":{"plugin":"io.github.siuserxiaowei.subguard","runtime":"on-device-android17","version":"1.2.0","risk_level":"%s","risk_score":%s,"quoted_cny":%s}}}\n' "$id" "$msg" "$level" "$score" "$price"
          ;;
      esac
      ;;
    *)
      printf '{"jsonrpc":"2.0","id":%s,"result":{}}\n' "$id"
      ;;
  esac
done
