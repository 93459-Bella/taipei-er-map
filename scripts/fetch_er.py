#!/usr/bin/env python3
"""抓健保署急診即時資料，寫入 data.json。

來源順序：
1. 健保署官方接口 POST https://info.nhi.gov.tw/api/inae4000/inae4001s01/SQL0002
   （分區 01 臺北、31 新北、32 桃園，涵蓋本儀表板 15 家醫院）
2. 公開彙整備援 https://er.nexayu.com/er/data.json（同一份健保署欄位）
3. 公開彙整備援 https://er.autoit.studio/（頁面內嵌資料）

全部失敗時保留舊 data.json、不寫假資料，並以 exit code 1 結束讓排程顯示失敗。
只用 Python 標準函式庫，GitHub Actions 上免安裝套件。
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

TAIPEI = timezone(timedelta(hours=8))
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data.json"

TARGETS = [
    "1301200010",  # 萬芳
    "1331040513",  # 雙和
    "1301170017",  # 北醫
    "1231050017",  # 耕莘
    "1131050515",  # 臺北慈濟
    "0101020017",  # 聯醫仁愛
    "0401180014",  # 臺大
    "1101100011",  # 臺北馬偕
    "0501110514",  # 三總
    "0601160016",  # 北榮
    "1101150011",  # 新光
    "1101020018",  # 臺北國泰
    "1131010011",  # 亞東
    "1131100010",  # 淡水馬偕
    "1132070011",  # 林口長庚
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json,text/html,*/*",
    "Accept-Language": "zh-TW,zh;q=0.9",
}


def http_get(url, timeout=25):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def http_post_json(url, payload, timeout=25):
    body = json.dumps(payload).encode("utf-8")
    headers = dict(HEADERS)
    headers["Content-Type"] = "application/json"
    headers["Referer"] = "https://info.nhi.gov.tw/INAE4000/INAE4001S01"
    headers["Origin"] = "https://info.nhi.gov.tw"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def to_int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


# ---------- 來源 1：健保署官方接口 ----------
def parse_nhi_payload(obj, found):
    """遞迴掃描官方回傳 JSON，找出含目標醫院代碼的列。

    官方欄位名稱若調整，這裡用多組可能的鍵名比對；找不到就讓備援接手，
    不猜數字。
    """
    if isinstance(obj, dict):
        code = None
        for k, v in obj.items():
            if isinstance(v, str) and v.strip() in TARGETS:
                code = v.strip()
                break
        if code:
            def pick(*names):
                for n in names:
                    for k, v in obj.items():
                        if n.lower() in k.lower():
                            iv = to_int(v)
                            if iv is not None:
                                return iv
                return None
            # 官方欄位：waiT_SEE_CNT 等候看診、waiT_BED_CNT 等候推床、
            # waiT_GENERAL_CNT 等候住院、waiT_ICU_CNT 等候加護、inform 滿床通報
            seen = pick("wait_see_cnt", "wait_see", "seen", "看診")
            stretcher = pick("wait_bed_cnt", "stretcher", "推床")
            admit = pick("wait_general_cnt", "wait_general", "admit", "住院")
            icu = pick("wait_icu_cnt", "icu", "加護")
            full_raw = None
            for k, v in obj.items():
                if "inform" in k.lower() or "滿床" in k or "full" in k.lower():
                    full_raw = v
            if None not in (seen, admit, icu):
                found[code] = {
                    "code": code,
                    "seen": seen,
                    "stretcher": stretcher if stretcher is not None else 0,
                    "admit": admit,
                    "icu": icu,
                    "full": str(full_raw).strip().upper() in ("Y", "1", "TRUE"),
                }
        for v in obj.values():
            parse_nhi_payload(v, found)
    elif isinstance(obj, list):
        # 列式陣列：[代碼, 名稱, 縣市, 滿床, 看診, 推床, 住院, 加護, ...]
        if len(obj) >= 8 and isinstance(obj[0], str) and obj[0].strip() in TARGETS:
            code = obj[0].strip()
            seen, stretcher, admit, icu = (to_int(obj[4]), to_int(obj[5]),
                                           to_int(obj[6]), to_int(obj[7]))
            if None not in (seen, admit, icu):
                found[code] = {
                    "code": code, "seen": seen,
                    "stretcher": stretcher if stretcher is not None else 0,
                    "admit": admit, "icu": icu,
                    "full": str(obj[3]).strip() in ("1", "Y", "true", "True"),
                }
        for v in obj:
            parse_nhi_payload(v, found)
    return found


def fetch_nhi():
    url = "https://info.nhi.gov.tw/api/inae4000/inae4001s01/SQL0002"
    found = {}
    data_time = None
    for area in ("01", "31", "32"):
        last_err = None
        for payload in ({"AREA": area}, {"area": area}):
            try:
                txt = http_post_json(url, payload)
                obj = json.loads(txt)
                before = len(found)
                parse_nhi_payload(obj, found)
                m = re.search(r"20\d\d[-/]\d\d[-/]\d\d[ T]\d\d:\d\d", txt)
                if m and not data_time:
                    data_time = m.group(0)
                if len(found) > before:
                    break
            except Exception as e:  # noqa: BLE001
                last_err = e
        if last_err and not found:
            print(f"[nhi] 分區 {area} 失敗：{last_err}", file=sys.stderr)
    if len(found) < len(TARGETS):
        raise RuntimeError(f"官方接口只取得 {len(found)}/{len(TARGETS)} 家")
    return found, data_time, "健保署官方接口"


# ---------- 來源 2/3：公開彙整備援 ----------
def rows_to_found(rows):
    found = {}
    for row in rows:
        if not isinstance(row, list) or len(row) < 8:
            continue
        code = str(row[0]).strip()
        if code not in TARGETS:
            continue
        seen, stretcher, admit, icu = (to_int(row[4]), to_int(row[5]),
                                       to_int(row[6]), to_int(row[7]))
        if None in (seen, admit, icu):
            continue
        found[code] = {
            "code": code, "seen": seen,
            "stretcher": stretcher if stretcher is not None else 0,
            "admit": admit, "icu": icu,
            "full": str(row[3]).strip() in ("1", "Y", "true", "True"),
        }
    return found


def fetch_nexayu():
    txt = http_get("https://er.nexayu.com/er/data.json")
    obj = json.loads(txt)
    found = rows_to_found(obj.get("rows", []))
    if len(found) < len(TARGETS):
        raise RuntimeError(f"nexayu 只取得 {len(found)}/{len(TARGETS)} 家")
    t = obj.get("t")
    data_time = None
    if isinstance(t, (int, float)):
        data_time = datetime.fromtimestamp(t / 1000, tz=TAIPEI).isoformat()
    return found, data_time, "公開彙整備援 er.nexayu.com（健保署欄位）"


def fetch_autoit():
    txt = http_get("https://er.autoit.studio/?setlang=1")
    # 頁面內嵌列式資料：["代碼","名稱","縣市",滿床,看診,推床,住院,加護,...]
    rows = []
    for m in re.finditer(
            r'\["(\d{10})","[^"]*","[^"]*",(\d+),(\d+|null),(\d+|null),(\d+|null),(\d+|null)',
            txt):
        rows.append([m.group(1), "", "", m.group(2), m.group(3),
                     m.group(4), m.group(5), m.group(6)])
    found = rows_to_found(rows)
    if len(found) < len(TARGETS):
        raise RuntimeError(f"autoit 只取得 {len(found)}/{len(TARGETS)} 家")
    return found, None, "公開彙整備援 er.autoit.studio（健保署欄位）"


def floor_quarter(dt):
    return dt.replace(minute=(dt.minute // 15) * 15, second=0, microsecond=0)


def main():
    errors = []
    for name, fn in (("健保署官方接口", fetch_nhi),
                     ("er.nexayu.com", fetch_nexayu),
                     ("er.autoit.studio", fetch_autoit)):
        try:
            found, data_time_raw, source = fn()
            now = datetime.now(TAIPEI)
            if data_time_raw:
                try:
                    dt = datetime.fromisoformat(
                        data_time_raw.replace("/", "-").replace(" ", "T"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=TAIPEI)
                    data_time = floor_quarter(dt.astimezone(TAIPEI))
                except ValueError:
                    data_time = floor_quarter(now)
            else:
                data_time = floor_quarter(now)
            payload = {
                "dataTime": data_time.isoformat(),
                "fetchedAt": now.isoformat(),
                "source": source,
                "sourceNote": "衛生福利部中央健康保險署「重度級急救責任醫院急診即時訊息」",
                "hospitals": [found[c] for c in TARGETS],
            }
            OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                           encoding="utf-8")
            wf = found["1301200010"]
            print(f"OK 來源={source} 資料時間={payload['dataTime']} "
                  f"萬芳 看診={wf['seen']} 住院={wf['admit']} "
                  f"加護={wf['icu']} 推床={wf['stretcher']} 滿床={wf['full']}")
            return 0
        except Exception as e:  # noqa: BLE001
            errors.append(f"{name}: {e}")
            print(f"[fetch] {name} 失敗：{e}", file=sys.stderr)
    print("全部來源失敗，保留舊 data.json：" + "；".join(errors), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
