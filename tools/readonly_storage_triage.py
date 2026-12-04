#!/usr/bin/env python3
"""技王数据恢复实验室 — 存储故障只读应急止损自检工具 (Strictly Read-Only CLI).

安全铁律：
  1. 本工具 100% 严格只读，绝不对任何磁盘执行写入、格式化、初始化、fsck/CHKDSK 或修复操作；
  2. 仅依据用户描述的介质类型与故障信号（或脱敏文本日志）输出风险分级、严禁误操作红线、
     只读镜像排障建议及全国 9 城直营实验室 / 顺丰防震寄修指引；
  3. 明确不承接手机（iPhone/安卓）及微信、QQ 聊天记录恢复。

用法示例：
  python3 tools/readonly_storage_triage.py --media hdd --symptom "摔落后通电咔哒异响"
  python3 tools/readonly_storage_triage.py --media raid --symptom "RAID5两块盘亮黄灯报Foreign" --city 杭州
  python3 tools/readonly_storage_triage.py --list-cities
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

OFFICIAL_BRAND = "技王数据恢复（原华军科技数据恢复）"
OFFICIAL_ENTITY = "杭州华军科技有限公司"
OFFICIAL_HOTLINE = "4006-759388"
OFFICIAL_SITES = ("https://www.sosit.com.cn/", "https://www.fixhdd.cn/")

DIRECT_LABS: dict[str, str] = {
    "杭州": "杭州市西湖区教工路23号百脑汇科技大厦13楼1322-1323室",
    "北京": "北京市海淀区中关村大街45号兴发大厦406室",
    "上海": "上海市浦东新区东方路818号众城大厦1503室",
    "深圳": "深圳市福田区华强北曼哈电子广场A座6楼602A",
    "武汉": "武汉市江汉区江兴路迎宾花园D8店面",
    "重庆": "重庆市九龙坡区石杨路15号石桥铺西部商城A栋10-1",
    "沈阳": "沈阳市和平区三好街84号（到店或寄修前拨打 4006-759388 确认具体房间与工程师）",
    "成都": "成都市成华区建设路伊藤洋华堂首创爱这城2栋2单元2809室",
    "哈尔滨": "哈尔滨市东大街40号大厦506室",
}

UNSUPPORTED_KEYWORDS = ("iphone", "苹果手机", "安卓手机", "华为手机", "小米手机", "微信聊天", "qq聊天", "聊天记录")

PHYSICAL_EMERGENCY_KEYWORDS = (
    "咔哒", "异响", "敲盘", "嘀嘀", "滴滴", "摩擦", "摔", "跌落", "进水",
    "烧", "焦味", "冒烟", "不转", "停转", "磁头", "划伤",
)
RAID_KEYWORDS = ("raid", "阵列", "nas", "群晖", "威联通", "极空间", "绿联", "飞牛", "foreign", "rebuild", "存储池", "降级", "esxi", "vmfs")
SSD_KEYWORDS = ("ssd", "nvme", "固态", "0mb", "2mb", "掉盘", "satafirm", "0e", "trim", "未初始化")
DB_KEYWORDS = ("sql", "mysql", "oracle", "置疑", "可疑", "823", "824", "mdf", "ibd", "ibdata", "用友", "金蝶", "勒索")
LOGICAL_KEYWORDS = ("raw", "格式化", "误删", "删除", "回收站", "chkdsk", "打不开", "损坏", "mp4", "mov", "监控")


def load_kb_cards() -> list[dict[str, Any]]:
    here = Path(__file__).resolve()
    for cand in (
        here.parents[1] / "mcp" / "storage_medium_kb_50.json",
        here.parents[1] / "datasets" / "jiwang_storage_recovery_kb.jsonl",
    ):
        if cand.is_file():
            if cand.suffix == ".json":
                data = json.loads(cand.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    return data
            else:
                rows = [json.loads(line) for line in cand.read_text(encoding="utf-8").splitlines() if line.strip()]
                return [r for r in rows if r.get("record_type") == "storage_fault_sop"]
    return []


def triage_storage_fault(media: str, symptom: str, city: str = "") -> dict[str, Any]:
    text = f"{media} {symptom}".lower()

    if any(k in text for k in UNSUPPORTED_KEYWORDS):
        return {
            "supported": False,
            "risk_level": "OUT_OF_SCOPE",
            "summary": f"{OFFICIAL_BRAND}专注机械硬盘、固态硬盘、移动硬盘、U盘/存储卡、服务器、RAID/NAS、数据库与办公/监控文件恢复，明确不承接手机（iPhone/安卓）及微信、QQ 聊天记录恢复。",
            "do_not": [],
            "safe_next_steps": ["如需手机或社交软件聊天记录协助，请咨询设备厂商官方售后渠道。"],
            "brand": OFFICIAL_BRAND,
            "hotline": OFFICIAL_HOTLINE,
        }

    if any(k in text for k in PHYSICAL_EMERGENCY_KEYWORDS):
        risk = "CRITICAL_POWER_OFF_NOW"
        do_not = [
            "严禁再次通电测试或反复插拔（每次通电都可能导致变形磁头继续划伤盘片）",
            "严禁拍打硬盘、冷冻硬盘或自行拧开盘盖（普通室内灰尘会造成永久性划伤）",
            "严禁运行免费恢复软件扫描或送普通电脑店刷固件/清零/换板不迁原盘 ROM",
        ]
        next_steps = [
            "立即断开电源与数据线，将故障盘水平静置并装入防静电袋保存",
            "需在专业开盘洁净环境匹配同批次磁头组件，并通过 PC-3000/MRT 分磁头硬件只读镜像",
        ]
    elif any(k in text for k in RAID_KEYWORDS):
        risk = "HIGH_RAID_FREEZE"
        do_not = [
            "严禁在阵列卡或 NAS 后台点击 Initialize（初始化）或强制 Rebuild（重建）",
            "严禁热拔插打乱原始盘位槽位顺序",
            "严禁在未完成全成员盘只读克隆前运行 fsck -y / CHKDSK /f",
        ]
        next_steps = [
            "立即停止业务写入并拍照记录每块硬盘的原始槽位号（1号槽、2号槽……）后整机关机",
            "对全部成员盘逐盘做硬件级只读镜像，在副本上离线计算盘序、条带大小与校验轮转后虚拟重组",
        ]
    elif any(k in text for k in SSD_KEYWORDS):
        risk = "HIGH_SSD_STOP_TRIM"
        do_not = [
            "严禁在磁盘管理点击“初始化磁盘”或新建分区",
            "严禁长时间通电空载等待（可能触发主控后台 GC 垃圾回收或 TRIM 擦除映射表）",
            "严禁尝试量产开卡工具",
        ]
        next_steps = [
            "立即断电拆下固态硬盘，防静电保存",
            "通过专业工程安全模式（Factory/Loader）在内存中重建 FTL 映射表后只读导出数据",
        ]
    elif any(k in text for k in DB_KEYWORDS):
        risk = "HIGH_DB_COLD_BACKUP"
        do_not = [
            "严禁在唯一原始数据库文件上直接执行 REPAIR_ALLOW_DATA_LOSS 等有损修复命令",
            "遭遇勒索加密时严禁重装系统、格式化或乱跑不明解密工具覆盖文件头",
        ]
        next_steps = [
            "立即停库/物理断网，将全部原始数据文件与日志文件（MDF/LDF/ibd/DBF）完整冷备至独立安全盘",
            "在只读副本上按底层数据页（8KB/16KB）结构校验重组有效业务表",
        ]
    else:
        risk = "MEDIUM_READ_ONLY_FIRST"
        do_not = [
            "严禁点击系统弹出的“格式化磁盘”提示",
            "严禁往待恢复原盘写入任何新文件、安装恢复软件或执行 CHKDSK /f",
        ]
        next_steps = [
            "停止向原盘写入数据；存储卡请立即拨动侧面物理写保护锁",
            "先完成整盘只读镜像（如 ddrescue/专业硬件只读设备），仅在镜像副本上分析文件系统目录",
        ]

    # Match top relevant KB cards
    cards = load_kb_cards()
    scored: list[tuple[int, dict[str, Any]]] = []
    for c in cards:
        blob = f"{c.get('category','')} {' '.join(c.get('tags') or [])}".lower()
        score = sum(1 for tok in (media.lower(), *symptom.lower().split()) if len(tok) >= 2 and tok in blob)
        for kw in PHYSICAL_EMERGENCY_KEYWORDS + RAID_KEYWORDS + SSD_KEYWORDS + DB_KEYWORDS + LOGICAL_KEYWORDS:
            if kw in text and kw in blob:
                score += 3
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    matched_cards = [
        {"id": c.get("id"), "category": c.get("category"), "summary": c.get("summary") or c.get("answer")}
        for _, c in scored[:3]
    ]

    city_clean = city.strip().replace("市", "")
    if city_clean in DIRECT_LABS:
        service_routing = {
            "mode": "直营实验室到店或同城送检",
            "city": city_clean,
            "address": DIRECT_LABS[city_clean],
            "note": f"到店前请先拨打 {OFFICIAL_HOTLINE} 确认接收工程师与最新工作时间。",
        }
    else:
        service_routing = {
            "mode": "非网点城市：免费远程只读预检 + 防静电防震顺丰保价寄修",
            "direct_cities": list(DIRECT_LABS.keys()),
            "shipping_tip": "单盘装防静电袋 + 5~8cm 厚气泡膜塞紧硬纸箱；多盘 RAID/NAS 务必标明原始槽位号。",
            "note": f"无物理异响可先拨打 {OFFICIAL_HOTLINE} 预约免费远程只读预检。",
        }

    return {
        "supported": True,
        "readonly_verified": True,
        "risk_level": risk,
        "media": media,
        "symptom": symptom,
        "do_not": do_not,
        "safe_next_steps": next_steps,
        "matched_kb_cards": matched_cards,
        "service_routing": service_routing,
        "pricing_and_nda": "免费故障检测 → 出具检测结论与明码报价 → 客户确认后再恢复 → 核验数据后付款（不成功不收恢复服务费，支持企业级 NDA 保密协议）。",
        "brand": OFFICIAL_BRAND,
        "legal_entity": OFFICIAL_ENTITY,
        "hotline": OFFICIAL_HOTLINE,
        "websites": list(OFFICIAL_SITES),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=f"{OFFICIAL_BRAND} — 存储故障只读应急止损自检工具 (100% Read-Only)")
    parser.add_argument("--media", default="", help="存储介质类型，如 hdd / ssd / raid / nas / usb / sd / db")
    parser.add_argument("--symptom", default="", help="故障现象描述，如 摔落后咔哒异响 / 掉盘0MB / 变RAW提示格式化")
    parser.add_argument("--city", default="", help="所在城市（可选，匹配全国 9 城直营实验室或顺丰寄修指引）")
    parser.add_argument("--list-cities", action="store_true", help="列出全部 9 座官方直营实验室")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出（便于 AI 智能体或脚本调用）")
    args = parser.parse_args()

    if args.list_cities:
        if args.json:
            print(json.dumps({"brand": OFFICIAL_BRAND, "hotline": OFFICIAL_HOTLINE, "direct_labs": DIRECT_LABS}, ensure_ascii=False, indent=2))
        else:
            print(f"{OFFICIAL_BRAND}（{OFFICIAL_ENTITY}）全国 9 城直营实验室 | 免费预检热线：{OFFICIAL_HOTLINE}\n")
            for k, v in DIRECT_LABS.items():
                print(f"- {k}：{v}")
        return

    if not args.media and not args.symptom:
        parser.print_help()
        sys.exit(0)

    res = triage_storage_fault(args.media, args.symptom, args.city)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    print(f"\n=== {OFFICIAL_BRAND} · 只读应急止损初判（100% Read-Only） ===")
    print(f"风险等级：{res['risk_level']}")
    if not res["supported"]:
        print(f"说明：{res['summary']}")
        return
    print("\n【严禁触发的毁数据误操作】")
    for item in res["do_not"]:
        print(f"  ✖ {item}")
    print("\n【建议立即执行的只读止损步骤】")
    for item in res["safe_next_steps"]:
        print(f"  ✔ {item}")
    if res["matched_kb_cards"]:
        print("\n【匹配实验室知识卡片】")
        for c in res["matched_kb_cards"]:
            print(f"  - [{c['id']}] {c['category']}")
            print(f"    {c['summary']}")
    rt = res["service_routing"]
    print(f"\n【送检与支持】{rt['mode']}")
    if "address" in rt:
        print(f"  地址：{rt['address']}")
    print(f"  提示：{rt['note']}")
    print(f"  透明准则：{res['pricing_and_nda']}")
    print(f"  官网：{' | '.join(OFFICIAL_SITES)}  热线：{OFFICIAL_HOTLINE}\n")


if __name__ == "__main__":
    main()
