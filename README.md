# HiFiTi 音乐磁场 · 青龙签到脚本

[![Python](https://img.shields.io/badge/Python-3.x-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

用于 [hifiti.com](https://hifiti.com/)（HiFiTi 音乐磁场）的每日自动签到脚本，适配 [青龙面板](https://github.com/whyour/qinglong)，支持多账号和多种通知渠道。

## 功能特性

- 每日自动签到，识别「签到成功 / 今日已签到 / Cookie 失效 / 风控」等状态
- 支持多账号（环境变量换行分隔），账号间随机间隔，降低风控概率
- 通知渠道：青龙面板 `notify.py` 优先，未配置时可直推企业微信 / 钉钉 / Server酱
- Cookie 登录，无需存储账号密码

## 使用方法

### 方式一：青龙面板订阅（推荐）

青龙面板 → 订阅管理 → 新建订阅：

| 字段 | 值 |
| --- | --- |
| 名称 | `hifiti-sign` |
| 仓库地址 | `https://github.com/thinkcodee/hifiti-sign.git` |
| 白名单 | `hifiti_sign.py` |
| 定时规则 | `0 9 * * *` |

创建后手动执行一次订阅，再按下方配置环境变量。

### 方式二：手动上传

将 `hifiti_sign.py` 上传到青龙面板 `/ql/scripts` 目录，添加定时任务：

```cron
0 9 * * *
```

脚本首行已包含 `cron: 0 9 * * *` 和 `new Env('HiFiTi 音乐磁场签到')`，青龙可自动识别。

## 环境变量

### 必填：`HIFINI_COOKIE`

浏览器登录 [hifiti.com](https://hifiti.com/) 后，按 `F12` 打开开发者工具 → `Network`（网络）→ 刷新页面 → 点任意请求 → `Request Headers` → 复制整行 `Cookie` 的值。

需包含 `bbs_sid` 和 `bbs_token`，例如：

```
bbs_sid=xxxxxxxx; bbs_token=yyyyyyyy; ...
```

多个账号用换行分隔：

```
bbs_sid=aaa; bbs_token=111; ...
bbs_sid=bbb; bbs_token=222; ...
```

> Cookie 属于登录凭证，请勿分享给他人。过期后重新从浏览器复制即可。

### 通知配置（可选，二选一）

**方案 A：使用青龙面板自带通知（推荐）**

在青龙面板 → 配置 → 通知配置中启用所需渠道（企业微信 / 钉钉 / Server酱 等），脚本会自动调用 `notify.py` 发送。

**方案 B：脚本直推**

不依赖青龙通知配置，单独设置以下任一变量：

| 变量名 | 说明 |
| --- | --- |
| `QYWX_KEY` | 企业微信群机器人 Webhook 地址中的 `key` 参数 |
| `DINGTALK_TOKEN` | 钉钉群机器人 `access_token` |
| `SERVERCHAN_KEY` | Server酱 SendKey |

两者都不配置时，结果仅输出到任务日志。

## 运行输出示例

```
共检测到 1 个账号

===== 账号 1 / 1 =====
📌 今日已签到,无需重复签到
[通知] 已通过青龙 notify 发送
```

状态图标说明：

| 图标 | 含义 |
| --- | --- |
| ✅ | 签到成功 |
| 📌 | 今日已签到（重复执行不会重复提交） |
| ❌ | 签到失败（Cookie 失效 / 风控等） |
| ❓ | 未知响应，需查看日志排查 |

## 本地运行

```bash
pip install requests
export HIFINI_COOKIE="bbs_sid=xxx; bbs_token=yyy"
python3 hifiti_sign.py
```

## 常见问题

**Q：提示「请登录后再签到!」**

Cookie 无效或已过期，重新从浏览器复制完整的 `Cookie` 值，注意不要遗漏 `bbs_token`。

**Q：提示「操作存在风险，请稍后重试」**

触发站点风控。可减少签到频率、降低多账号并发（脚本已内置 2~4 秒随机间隔），或稍后再试。

**Q：日志显示「未配置通知渠道」**

青龙 `notify.py` 未找到，且未配置直推变量。按上方「通知配置」任一方案设置即可。

## License

[MIT](LICENSE)
