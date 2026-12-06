#!/usr/bin/env python3
"""快照端点响应校验（GitHub Actions 每日拉取用）。

从 stdin 读取官方站 /api/v1/public/snapshot 响应，校验通过后将 data 部分
最小化写至 stdout；任何字段异常以非零码退出——Actions 红、当日不落盘，
介绍页保留昨日数据（宁可旧、不可错）。
"""
import json
import sys

FG_MARKETS = ("US", "HK", "CN", "CRYPTO")
TEMP_MARKETS = ("US", "HK", "SG", "CN", "CRYPTO")


def fail(msg: str) -> None:
    print(f"snapshot 校验失败: {msg}", file=sys.stderr)
    sys.exit(1)


def main() -> None:
    try:
        resp = json.load(sys.stdin)
    except Exception as e:
        fail(f"JSON 解析失败: {e}")

    if resp.get("code") != 0:
        fail(f"业务码非 0: {resp.get('code')}")
    data = resp.get("data")
    if not isinstance(data, dict):
        fail("缺少 data 对象")

    updated = data.get("updated_at")
    if not isinstance(updated, str) or "T" not in updated:
        fail(f"updated_at 非法: {updated!r}")

    fg = data.get("fear_greed")
    if not isinstance(fg, dict) or not any(fg.get(m) for m in FG_MARKETS):
        fail("fear_greed 三市场全空")
    for m, items in fg.items():
        if m not in FG_MARKETS:
            fail(f"fear_greed 出现未声明市场: {m}")
        if not isinstance(items, list):
            fail(f"fear_greed.{m} 非数组")
        for it in items:
            if not isinstance(it, dict) or "symbol" not in it or "name_zh_cn" not in it:
                fail(f"fear_greed.{m} 条目缺字段: {it!r}")

    breadth = data.get("breadth")
    if not isinstance(breadth, dict) or not breadth:
        fail("breadth 为空")
    for m, b in breadth.items():
        if m not in ("CN", "HK", "US") or not isinstance(b, dict) or "up" not in b or "down" not in b:
            fail(f"breadth.{m} 非法: {b!r}")

    temp = data.get("temperature")
    if not isinstance(temp, dict) or not temp:
        fail("temperature 为空")
    for m in temp:
        if m not in TEMP_MARKETS or not isinstance(temp[m], int):
            fail(f"temperature.{m} 非法")

    # 校验通过：落盘 data 部分（去掉 code/msg 信封，介绍页只消费 data）
    json.dump(data, sys.stdout, ensure_ascii=False, separators=(",", ":"))
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
