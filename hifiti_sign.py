#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cron: 0 9 * * *
new Env('HiFiTi 音乐磁场签到')

HiFiTi(hifiti.com) 音乐磁场每日自动签到 — 青龙面板脚本
签到接口: POST https://hifiti.com/sg_sign.htm

【变量配置】
  HIFINI_COOKIE  必填。浏览器登录 hifiti.com 后, F12 -> Network -> 任意请求
                 -> Request Headers -> 复制整行 Cookie 值。多账号用换行分隔。
  QYWX_KEY       可选。企业微信群机器人 webhook 的 key(直接推送,不依赖青龙通知配置)
  DINGTALK_TOKEN 可选。钉钉群机器人 token(直接推送)
  SERVERCHAN_KEY 可选。Server酱 SendKey(直接推送)

【通知】
  优先使用青龙面板自带 notify.py(青龙「配置 -> 通知配置」里启用的渠道);
  若未配置,则读取上面的 webhook 环境变量直推;两者都没有时仅输出到日志。
"""

import json
import os
import random
import sys
import time

import requests

requests.packages.urllib3.disable_warnings()

SIGN_URL = "https://hifiti.com/sg_sign.htm"
HOME_URL = "https://hifiti.com/"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/plain, */*; q=0.01",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Origin": "https://hifiti.com",
    "Referer": HOME_URL,
    "X-Requested-With": "XMLHttpRequest",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Dest": "empty",
}


def parse_cookie(cookie_str):
    """把浏览器复制的 Cookie 字符串解析成 dict。"""
    cookies = {}
    for part in cookie_str.split(";"):
        part = part.strip()
        if "=" in part:
            key, value = part.split("=", 1)
            if key:
                cookies[key] = value
    return cookies


def get_cookies():
    """从环境变量读取 Cookie,支持多行多账号。"""
    raw = os.getenv("HIFINI_COOKIE", "").strip()
    if not raw:
        return []
    accounts = [line.strip() for line in raw.splitlines() if line.strip()]
    return accounts


def do_sign(cookie_str):
    """执行单次签到,返回 (状态类型, 说明文本)。"""
    cookies = parse_cookie(cookie_str)
    if not cookies:
        return "fail", "Cookie 为空或格式错误"

    session = requests.Session()
    session.headers.update(HEADERS)
    session.cookies.update(cookies)

    try:
        resp = session.post(SIGN_URL, timeout=20, verify=False, allow_redirects=False)
        text = resp.text.strip()
    except Exception as exc:
        return "fail", "请求异常: {}".format(exc)

    if resp.status_code in (301, 302):
        return "fail", "Cookie 已失效(跳转到登录页),请重新获取 Cookie"

    if resp.status_code != 200:
        return "fail", "HTTP {}: {}".format(resp.status_code, text[:120])

    # 站点返回可能是纯文本,也可能是 JSON;统一用 message 判断,避免被 JSON 结构干扰
    message = text
    if text.startswith("{"):
        try:
            data = json.loads(text)
            message = str(data.get("message", data.get("msg", text)))
        except Exception:
            pass

    if ("今天已经签过" in message) or ("已经签到" in message) or ("已签到" in message):
        return "already", "今日已签到,无需重复签到"
    if "请登录" in message or "未登录" in message:
        return "fail", "Cookie 无效或未登录: {}".format(message)
    if "操作存在风险" in message or "稍后重试" in message or "频繁" in message:
        return "fail", "触发风控,请稍后重试: {}".format(message)
    if "成功" in message or "奖励" in message or "积分" in message:
        return "success", "签到成功: {}".format(message)

    return "unknown", "未知响应: {}".format(text[:160])


def notify_ql(title, content):
    """优先调用青龙自带 notify.py。"""
    candidates = [
        "/ql/data/config",
        "/ql/config",
        "/ql/scripts",
        os.path.dirname(os.path.abspath(__file__)),
    ]
    for path in candidates:
        if os.path.isfile(os.path.join(path, "notify.py")):
            if path not in sys.path:
                sys.path.insert(0, path)
            try:
                from notify import send

                send(title, content)
                return True
            except Exception as exc:
                print("[通知] 青龙 notify 调用失败: {}".format(exc))
                return False
    return False


def notify_webhook(title, content):
    """可选的直推渠道:企业微信 / 钉钉 / Server酱。"""
    text = "{}\n\n{}".format(title, content)
    sent = False

    qywx_key = os.getenv("QYWX_KEY", "").strip()
    if qywx_key:
        try:
            r = requests.post(
                "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key={}".format(qywx_key),
                json={"msgtype": "text", "text": {"content": text[:2048]}},
                timeout=10,
            )
            if r.status_code == 200 and r.json().get("errcode") == 0:
                sent = True
                print("[通知] 企业微信推送成功")
            else:
                print("[通知] 企业微信推送失败: {}".format(r.text[:200]))
        except Exception as exc:
            print("[通知] 企业微信异常: {}".format(exc))

    ding_token = os.getenv("DINGTALK_TOKEN", "").strip()
    if ding_token:
        try:
            r = requests.post(
                "https://oapi.dingtalk.com/robot/send?access_token={}".format(ding_token),
                json={"msgtype": "text", "text": {"content": text[:2048]}},
                timeout=10,
            )
            if r.status_code == 200 and r.json().get("errcode") == 0:
                sent = True
                print("[通知] 钉钉推送成功")
            else:
                print("[通知] 钉钉推送失败: {}".format(r.text[:200]))
        except Exception as exc:
            print("[通知] 钉钉异常: {}".format(exc))

    sckey = os.getenv("SERVERCHAN_KEY", "").strip()
    if sckey:
        try:
            r = requests.post(
                "https://sctapi.ftqq.com/{}.send".format(sckey),
                data={"title": title, "desp": content},
                timeout=10,
            )
            if r.status_code == 200 and r.json().get("code") == 0:
                sent = True
                print("[通知] Server酱推送成功")
            else:
                print("[通知] Server酱推送失败: {}".format(r.text[:200]))
        except Exception as exc:
            print("[通知] Server酱异常: {}".format(exc))

    return sent


def notify(title, content):
    if notify_ql(title, content):
        print("[通知] 已通过青龙 notify 发送")
        return
    if notify_webhook(title, content):
        return
    print("[通知] 未配置通知渠道,仅输出到日志:")
    print("【{}】\n{}".format(title, content))


def main():
    accounts = get_cookies()
    if not accounts:
        print("未找到环境变量 HIFINI_COOKIE,请在青龙面板添加该变量。")
        print("获取方式: 浏览器登录 hifiti.com -> F12 -> Network -> 复制 Cookie 整行值。")
        sys.exit(1)

    print("共检测到 {} 个账号".format(len(accounts)))
    results = []
    icons = {"success": "✅", "already": "📌", "fail": "❌", "unknown": "❓"}

    for idx, cookie in enumerate(accounts, 1):
        print("\n===== 账号 {} / {} =====".format(idx, len(accounts)))
        status, detail = do_sign(cookie)
        line = "{} {}".format(icons.get(status, "❓"), detail)
        results.append("【账号 {}】{}".format(idx, line))
        print(line)
        if idx < len(accounts):
            delay = random.uniform(2, 4)
            print("等待 {:.1f}s 后处理下一个账号...".format(delay))
            time.sleep(delay)

    success_cnt = sum(1 for r in results if "✅" in r or "📌" in r)
    title = "HiFiTi 签到结果"
    content = "\n".join(results)
    content += "\n\n合计: {}/{} 个账号签到成功或已完成".format(success_cnt, len(accounts))
    notify(title, content)


if __name__ == "__main__":
    main()
