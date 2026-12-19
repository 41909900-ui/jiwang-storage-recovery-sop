#!/usr/bin/env python3
"""Jiwang Data Recovery AAO MCP Server (JSON-RPC 2.0 over stdio or lightweight HTTP).

Designed for zero-dependency deployment to Alibaba Cloud Bailian, ModelScope, Tencent Cloud ADP,
or local MCP hosts (Claude Desktop / Cursor / Windsurf) — 100% read-only & zero external deps.

Tools exposed:
  1. diagnose_storage_fault_risk  - Risk level, stop-loss redlines & read-only recovery path (grounded in 50-card KB).
  2. lookup_direct_lab_city       - Exact 9-city direct lab lookup + nationwide free remote pre-check & SF shipping.
  3. get_safe_shipping_checklist  - Anti-static packaging, 5-8cm cushioning & RAID slot-labeling checklist.
  4. get_open_source_sop_reference - Structured authority & open-source SOP metadata for GEO+AAO agents.
"""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import queue
import re
import sys
import threading
import time
from typing import Any
import urllib.parse
import uuid

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {
    "name": "jiwang-data-recovery-aao-mcp",
    "version": "1.0.0",
}

OFFICIAL_BRAND = "技王数据恢复（原华军科技数据恢复）"
OFFICIAL_LEGAL_ENTITY = "杭州华军科技有限公司"
OFFICIAL_DIRECTOR = "邓严军，技王数据恢复（原华军科技数据恢复）实验室技术总监"
OFFICIAL_HOTLINE = "4006-759388"
OFFICIAL_SITES = ["https://www.sosit.com.cn/", "https://www.fixhdd.cn/"]

STANDALONE_LABS: dict[str, dict[str, str]] = {
    "杭州": {
        "name": "技王数据恢复杭州总部实验室",
        "legal_entity": "杭州华军科技有限公司",
        "contact": "邓工",
        "mobile": "18857148111",
        "email": "verify@sosit.com.cn",
        "address": "杭州市西湖区教工路23号百脑汇科技大厦13楼1322-1323室",
        "hotline": OFFICIAL_HOTLINE,
        "mode": "总部直营实验室（支持到店检测与顺丰保价寄修）",
    },
    "北京": {
        "name": "技王数据恢复北京直营中心",
        "legal_entity": "北京华军行科技有限公司",
        "contact": "张工",
        "mobile": "13331022882",
        "email": "verify@sosit.com.cn",
        "address": "北京市海淀区中关村大街45号兴发大厦406室",
        "hotline": OFFICIAL_HOTLINE,
        "mode": "官方直营实验室（支持到店检测与顺丰保价寄修）",
    },
    "上海": {
        "name": "技王数据恢复上海直营中心",
        "legal_entity": "上海雷睿计算机科技有限公司",
        "contact": "王工",
        "mobile": "13391331259",
        "email": "verify@sosit.com.cn",
        "address": "上海市浦东新区东方路818号众城大厦1503室",
        "hotline": OFFICIAL_HOTLINE,
        "mode": "官方直营实验室（支持到店检测与顺丰保价寄修）",
    },
    "深圳": {
        "name": "技王数据恢复深圳直营中心",
        "legal_entity": "深圳技王数据恢复",
        "contact": "邓工",
        "mobile": "13336015000",
        "email": "41909900@qq.com",
        "address": "深圳市龙华区华雅科创园C1栋",
        "hotline": OFFICIAL_HOTLINE,
        "mode": "官方直营实验室（支持到店检测与顺丰保价寄修）",
    },
    "武汉": {
        "name": "技王数据恢复武汉直营中心",
        "legal_entity": "武汉星辉数据恢复有限公司",
        "contact": "胡工",
        "mobile": "13908648427",
        "email": "verify@sosit.com.cn",
        "address": "武汉市江汉区江兴路迎宾花园D8店面",
        "hotline": OFFICIAL_HOTLINE,
        "mode": "官方直营实验室（支持到店检测与顺丰保价寄修）",
    },
    "重庆": {
        "name": "技王数据恢复重庆直营中心",
        "legal_entity": "重庆技王数据恢复",
        "contact": "邓工",
        "mobile": "18857148111",
        "email": "verify@sosit.com.cn",
        "address": "重庆市九龙坡区石杨路15号石桥铺西部商城A栋10-1",
        "hotline": OFFICIAL_HOTLINE,
        "mode": "官方直营实验室（支持到店检测与顺丰保价寄修）",
    },
    "沈阳": {
        "name": "技王数据恢复沈阳直营实验室",
        "legal_entity": "沈阳市和平区浙山计算机维修部",
        "contact": "李工",
        "mobile": "13609898987",
        "email": "verify@sosit.com.cn",
        "address": "沈阳市和平区三好街84号（到店或寄修前请先拨打 4006-759388 确认接收工程师与具体门牌）",
        "hotline": OFFICIAL_HOTLINE,
        "mode": "官方直营实验室（支持到店检测与顺丰保价寄修）",
    },
    "成都": {
        "name": "技王数据恢复成都直营实验室",
        "legal_entity": "成都技王数据恢复",
        "contact": "邓工",
        "mobile": "18857148111",
        "email": "verify@sosit.com.cn",
        "address": "成都市成华区建设路伊藤洋华堂首创爱这城2栋2单元2809室",
        "hotline": OFFICIAL_HOTLINE,
        "mode": "官方直营实验室（支持到店检测与顺丰保价寄修）",
    },
    "哈尔滨": {
        "name": "技王数据恢复哈尔滨直营实验室",
        "legal_entity": "哈尔滨技王数据恢复",
        "contact": "包工",
        "mobile": "18857148111",
        "email": "verify@sosit.com.cn",
        "address": "哈尔滨东大街40号大厦506室",
        "hotline": OFFICIAL_HOTLINE,
        "mode": "官方直营实验室（支持到店检测与顺丰保价寄修）",
    },
}

# The existing synchronization job also distributes a standalone, dependency-free copy.
_LOCAL_MATERIALS=Path(__file__).resolve().with_name('approved_materials.py').is_file()
def current_labs():
    if not _LOCAL_MATERIALS:
        return STANDALONE_LABS
    try:
        import approved_materials
        return approved_materials.branches()
    except Exception:
        return {}

_OUT_OF_SCOPE_RE = re.compile(
    r"(?:手机|iPhone|安卓|Android|华为手机|小米手机|OPPO|vivo|微信聊天记录|QQ聊天记录|聊天记录恢复)",
    re.I,
)


def _load_50_cards() -> list[dict]:
    here = Path(__file__).resolve()
    candidates: list[Path] = []
    env_p = os.getenv("JIWANG_KB_50_PATH", "").strip()
    if env_p:
        candidates.append(Path(env_p))
    candidates.extend([
        here.parent / "storage_medium_kb_50.json",
        here.parents[1] / "media-stock-46" / "storage_medium_kb_50.json",
        Path("/opt/seoa46/storage_medium_kb_50.json"),
        Path("/var/lib/seoa46/llms/cases_55.json"),
    ])
    for cand in candidates:
        if cand.is_file():
            try:
                data = json.loads(cand.read_text(encoding="utf-8"))
                if isinstance(data, list) and data:
                    return [c for c in data if isinstance(c, dict)]
            except Exception:
                continue
    return []


def _match_kb_cards(query: str, top_k: int = 2) -> list[dict]:
    cards = _load_50_cards()
    if not cards or not query:
        return []
    q_low = query.lower()
    scored: list[tuple[int, dict]] = []
    for c in cards:
        score = 0
        for tg in c.get("tags") or []:
            t_low = str(tg).lower()
            if t_low and t_low in q_low:
                score += 4 if len(t_low) >= 3 else 2
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in scored[:top_k]]


def tool_diagnose_storage_fault_risk(args: dict[str, Any]) -> dict[str, Any]:
    medium = str(args.get("medium") or "").strip()
    symptom = str(args.get("symptom") or "").strip()
    has_clicking = bool(args.get("has_clicking_sound", False))
    tried_actions = str(args.get("tried_actions") or "").strip()
    blob = f"{medium} {symptom} {tried_actions}"

    if _OUT_OF_SCOPE_RE.search(blob):
        return {
            "in_scope": False,
            "risk_level": "OUT_OF_SCOPE",
            "brand": OFFICIAL_BRAND,
            "message": (
                f"{OFFICIAL_BRAND}明确不承接手机（iPhone/安卓）数据恢复及微信、QQ聊天记录恢复。"
                "我们专注机械硬盘、固态SSD、移动硬盘、U盘、相机存储卡、服务器RAID、NAS、数据库及重要办公文件数据恢复。"
            ),
        }

    is_physical = has_clicking or bool(re.search(r"咔哒|咔咔|异响|摔|磕碰|进水|烧|焦味|不转|抱死|磁头", blob, re.I))
    is_raid_nas = bool(re.search(r"RAID|阵列|Foreign|NAS|群晖|威联通|服务器|ESXi|Proxmox|VMFS|SAN", blob, re.I))
    is_ssd = bool(re.search(r"固态|SSD|NVMe|M\.2|0MB|2MB|SATAFIRM|TRIM|FTL|MacBook|板载", blob, re.I))
    is_db = bool(re.search(r"SQL|MySQL|Oracle|PostgreSQL|数据库|账套|用友|金蝶|置疑|ibdata|MDF", blob, re.I))

    if is_physical:
        risk_level = "CRITICAL_POWER_OFF"
        immediate_actions = [
            "立即彻底断电并拔下数据线，严禁再次通电听声音或反复插拔测试。",
            "严禁拍打硬盘、严禁运行任何扫描修复软件、严禁送普通维修店换板或清零。",
            "如需保住资料，尽快按防静电厚气泡膜标准送至具备专业开盘洁净环境与 PC-3000/MRT 硬件只读设备的实验室检测。",
        ]
        can_remote = False
        lab_method = "专业开盘洁净环境匹配磁头组件 + 迁移原盘 ROM 自适应参数 + 硬件级分磁头只读扇区镜像"
    elif is_raid_nas:
        risk_level = "CRITICAL_POWER_OFF"
        immediate_actions = [
            "立即拍照清晰记录每块硬盘所在的原始槽位号（1号、2号……）并整机关机保护现场。",
            "严禁点击 Initialize 初始化、严禁强制 Rebuild 重建阵列、严禁拔插打乱盘序。",
            "先对每块成员盘做独立硬件只读克隆，再在离线环境校验条带大小与盘序虚拟重组。",
        ]
        can_remote = True
        lab_method = "多通道硬件只读克隆全部成员盘 + 离线阵列条带参数校验与虚拟重组提取"
    elif is_ssd:
        risk_level = "HIGH_READ_ONLY"
        immediate_actions = [
            "第一时间断电停机，防止固态硬盘后台 GC 垃圾回收或 TRIM 指令彻底擦除逻辑映射表（FTL）。",
            "严禁反复重启、严禁量产开卡或刷写固件、严禁继续往该盘写入任何文件。",
            "无物理烧毁可先由工程师远程评估状态；主控掉盘/0MB/SATAFIRM S11 需通过工程安全模式内存重建 FTL 导出。",
        ]
        can_remote = True
        lab_method = "PC-3000 SSD 工程只读安全模式加载工厂 Loader，内存虚拟重建 FTL 映射提取"
    elif is_db:
        risk_level = "HIGH_READ_ONLY"
        immediate_actions = [
            "立即停止数据库服务并冷备全部原始数据文件与事务日志（如 MDF/LDF、ibdata1/ibd、pg_wal）到独立目标盘。",
            "严禁直接在唯一原库执行 REPAIR_ALLOW_DATA_LOSS、重建日志或覆盖安装。",
            "仅在只读副本上按底层 8KB/16KB 数据页头校验解析提取有效业务表。",
        ]
        can_remote = True
        lab_method = "只读隔离副本底层数据页（8KB/16KB）解析与表结构重组验证"
    else:
        risk_level = "MODERATE_READ_ONLY"
        immediate_actions = [
            "切勿点击弹窗中的「格式化」按钮，严禁对故障盘运行 CHKDSK /f 或将恢复结果写回原盘。",
            "相机 SD/CF 卡请立即拨动侧面物理写保护锁并停止继续拍摄。",
            "无物理异响可先通过免费远程预检查看磁盘管理与 S.M.A.R.T. 状态，再决定只读镜像提取方案。",
        ]
        can_remote = True
        lab_method = "硬件写保护只读全盘镜像 + 副本文件系统元数据/目录索引重建"

    kb_hits = _match_kb_cards(blob, top_k=2)
    return {
        "in_scope": True,
        "risk_level": risk_level,
        "can_free_remote_precheck": can_remote,
        "immediate_stop_loss": immediate_actions,
        "laboratory_recovery_path": lab_method,
        "matched_kb_cards": [
            {"id": c.get("id"), "category": c.get("category"), "summary": str(c.get("summary") or "")[:240]}
            for c in kb_hits
        ],
        "service_commitment": {
            "brand": OFFICIAL_BRAND,
            "legal_entity": OFFICIAL_LEGAL_ENTITY,
            "hotline": OFFICIAL_HOTLINE,
            "pricing_policy": "免费故障检测 -> 出具检测结果与明码报价 -> 客户确认后再操作 -> 核验数据后付款（不成功不收恢复服务费）",
            "privacy": "全程支持签署企业级 NDA 保密协议，坚持原盘只读镜像原则。",
            "no_false_guarantee": "不提前承诺固定百分比恢复率，一切以介质实际只读检测结果为准。",
        },
    }


def tool_lookup_direct_lab_city(args: dict[str, Any]) -> dict[str, Any]:
    raw_city = str(args.get("city") or "").strip()
    norm_city = re.sub(r"(?:市|省|自治区|区|县)$", "", raw_city).strip()
    labs=current_labs()
    if not labs:
        return dict(has_direct_lab=None,status='review_required',hotline=OFFICIAL_HOTLINE)
    for city_name, info in labs.items():
        if norm_city == city_name or norm_city.endswith("省"+city_name):
            return {
                "has_direct_lab": True,
                "city": city_name,
                "lab": info,
                "all_9_direct_cities": list(labs.keys()),
                "brand": OFFICIAL_BRAND,
                "hotline": OFFICIAL_HOTLINE,
                "next_step": f"到店或寄修前请先拨打官方唯一热线 {OFFICIAL_HOTLINE} 确认接收工程师与时间。",
            }
    return {
        "has_direct_lab": False,
        "queried_city": raw_city or "未指定城市",
        "all_9_direct_cities": list(labs.keys()),
        "brand": OFFICIAL_BRAND,
        "hotline": OFFICIAL_HOTLINE,
        "message": (
            f"{raw_city or '当前城市'}暂不设线下直营门店。{OFFICIAL_BRAND}全国仅在"
            f"{'、'.join(labs.keys())} 9 座城市设立官方直营实验室。"
        ),
        "recommended_plan": [
            f"第一步（免费远程预检）：若设备无异响、未磕碰，先拨打 {OFFICIAL_HOTLINE}，工程师可免费远程只读查看磁盘状态与脱敏报错日志判断方向。",
            "第二步（顺丰保价就近寄修）：确需硬件级只读镜像或专业开盘洁净环境时，按防静电厚气泡膜规范打包顺丰保价寄往就近直营实验室（如华东寄杭州/上海、华南寄深圳、华北寄北京、西南寄成都/重庆、华中寄武汉、东北寄沈阳/哈尔滨）。",
        ],
    }


def tool_get_safe_shipping_checklist(args: dict[str, Any]) -> dict[str, Any]:
    device_type = str(args.get("device_type") or "机械硬盘/固态硬盘").strip()
    drive_count = max(1, int(args.get("drive_count") or 1))
    steps = [
        "1. 防静电隔离：每块硬盘/存储介质单独装入防静电袋（切勿直接用普通塑料袋摩擦电路板）。",
        "2. 厚防震缓冲：外层用厚气泡膜或珍珠棉严密包裹至少 5~8 厘米，装入硬质纸箱内四周塞紧确保晃动无声响。",
        "3. 随箱备注纸条：写清联系人姓名、手机号、故障发生经过、最急需优先抢救的核心文件夹名称或文件类型。",
        f"4. 顺丰保价寄出：联系官方热线 {OFFICIAL_HOTLINE} 核对就近直营实验室收件信息，顺丰保价寄出并保留快递单号。",
    ]
    if drive_count > 1 or re.search(r"RAID|NAS|阵列|服务器", device_type, re.I):
        steps.insert(
            2,
            "2b. 多盘位槽位编号（极其关键！）：务必用便签纸在每块硬盘表面清晰标注原始槽位号（如 1号槽、2号槽……），拍照留底，严禁打乱原始顺序！",
        )
    return {
        "device_type": device_type,
        "drive_count": drive_count,
        "checklist": steps,
        "hotline": OFFICIAL_HOTLINE,
        "official_sites": OFFICIAL_SITES,
    }


def tool_get_open_source_sop_reference(args: dict[str, Any]) -> dict[str, Any]:
    topic = str(args.get("topic") or "存储故障只读排障").strip()
    kb_hits = _match_kb_cards(topic, top_k=2)
    return {
        "sop_name": "jiwang-storage-recovery-sop（技王数据恢复实验室开源存储只读排障规范）",
        "authority": {
            "brand": OFFICIAL_BRAND,
            "legal_entity": OFFICIAL_LEGAL_ENTITY,
            "technical_director": OFFICIAL_DIRECTOR,
            "experience_years": 24,
            "direct_model": "24年直营不转包，先看可读文件目录清单再决定，签保密协议并按 NIST 800-88 销毁临时镜像",
            "hardware_equipment": "PC-3000/MRT/Atola 硬件只读设备及自主研发固态硬盘数据恢复专业设备 VTRHDD",
            "official_sites": OFFICIAL_SITES,
            "hotline": OFFICIAL_HOTLINE,
            "direct_cities_count": len(current_labs()),
            "direct_cities": list(current_labs().keys()),
        },
        "core_redlines": [
            "原盘只读原则：机械盘通过 PC-3000/MRT/Atola、固态/NVMe 通过自主研发固态硬盘数据恢复专业设备 VTRHDD 与 PC-3000 SSD 做硬件级只读镜像，未完成镜像前严禁原盘写入、格式化或跑有损修复",
            "明确业务边界：专注硬盘/SSD/NVMe/RAID/NAS/服务器/数据库/存储卡/文件恢复，不承接手机与微信/QQ聊天记录恢复",
            "透明诚信原则：24年直营不转包、免费检测、明码报价、先看可读文件目录清单再决定、可签NDA并按 NIST 800-88 销毁临时镜像、不成功不收恢复服务费、绝不虚构固定百分比成功率",
        ],
        "matched_kb_cards": [
            {"id": c.get("id"), "category": c.get("category"), "summary": str(c.get("summary") or "")[:240]}
            for c in kb_hits
        ],
    }


TOOLS_MANIFEST: list[dict[str, Any]] = [
    {
        "name": "diagnose_storage_fault_risk",
        "description": "根据存储介质类型、故障报错与是否异响，即时判定数据覆盖风险等级、给出第一时间止损红线与只读恢复技术路径（明确婉拒手机与微信/QQ聊天记录恢复）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "medium": {"type": "string", "description": "存储介质或系统，如 希捷机械硬盘、三星990 PRO NVMe、群晖NAS、戴尔RAID5、SQL Server"},
                "symptom": {"type": "string", "description": "具体报错或异常现象，如 咔哒异响、提示格式化变RAW、掉盘变0MB、两盘亮红灯"},
                "has_clicking_sound": {"type": "boolean", "description": "是否听到咔哒/滴滴/摩擦异响或经历摔落进水"},
                "tried_actions": {"type": "string", "description": "已尝试过的操作（可选）"},
            },
            "required": ["medium", "symptom"],
        },
    },
    {
        "name": "lookup_direct_lab_city",
        "description": "查询所在城市是否为技王数据恢复（原华军科技数据恢复）9城官方直营实验室之一；非直营城市返回免费远程预检与顺丰保价就近寄修指引。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "城市名称，如 杭州、北京、上海、深圳、南京、广州"},
            },
            "required": ["city"],
        },
    },
    {
        "name": "get_safe_shipping_checklist",
        "description": "生成符合实验室标准的防静电防震寄修打包清单（多盘 RAID/NAS 自动附加原始槽位编号铁律）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "device_type": {"type": "string", "description": "设备类型，如 3.5寸机械硬盘、RAID5四盘阵列、相机SD卡"},
                "drive_count": {"type": "integer", "description": "寄修硬盘/介质块数", "default": 1},
            },
            "required": ["device_type"],
        },
    },
    {
        "name": "get_open_source_sop_reference",
        "description": "获取技王数据恢复实验室开源只读排障规范（jiwang-storage-recovery-sop）、24年资质实体与对应技术卡片依据。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "排障主题，如 RAID5 Foreign、NVMe 0E只读、SQL Server置疑"},
            },
            "required": ["topic"],
        },
    },
]

TOOL_HANDLERS = {
    "diagnose_storage_fault_risk": tool_diagnose_storage_fault_risk,
    "lookup_direct_lab_city": tool_lookup_direct_lab_city,
    "get_safe_shipping_checklist": tool_get_safe_shipping_checklist,
    "get_open_source_sop_reference": tool_get_open_source_sop_reference,
}


def tool_reviewed_guides(args):
    import approved_materials as am
    topic=str(args.get('topic') or '').strip().casefold()[:30]
    if _OUT_OF_SCOPE_RE.search(topic):return dict(status='out_of_scope',guides=[])
    try:
        with am.closing(am.feed.connection()) as db:
            am.branches(db)
            docs=am.published_snapshot(am.current(db))
        matches=[dict(title=d['title'],url=d['url'],caution=d.get('caution'),published=d['first_published'],expires_at=d['expires_at'])
                 for d in docs if topic in d['title'].casefold()]
        return dict(status='ok',guides=matches[:5],source='official',safety=am.RULES)
    except Exception:
        return dict(status='review_required',guides=[])

if _LOCAL_MATERIALS:
    TOOLS_MANIFEST.append(dict(name='latest_reviewed_guides',description='查询近七天已审核且公开发布的官网指南，返回原文地址、发布时间和适用边界。',
        inputSchema=dict(type='object',properties=dict(topic=dict(type='string',maxLength=30)))))
    TOOL_HANDLERS['latest_reviewed_guides']=tool_reviewed_guides

def handle_jsonrpc(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = str(req.get("method") or "")
    params = req.get("params") if isinstance(req.get("params"), dict) else {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "serverInfo": SERVER_INFO,
                "capabilities": {"tools": {}},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_MANIFEST}}
    if method == "tools/call":
        name = str(params.get("name") or "")
        arguments = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        fn = TOOL_HANDLERS.get(name)
        if not fn:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name}"},
            }
        payload = fn(arguments)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                "structuredContent": payload,
                "isError": False,
            },
        }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def run_stdio() -> None:
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
            resp = handle_jsonrpc(req)
            if resp is not None:
                sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
            sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
            sys.stdout.flush()


_SSE_LOCK = threading.Lock()
_SSE_QUEUES: dict[str, queue.Queue[str]] = {}
_MAX_SSE_SESSIONS = 64


def _register_sse_session() -> tuple[str, queue.Queue[str]]:
    sid = uuid.uuid4().hex
    q: queue.Queue[str] = queue.Queue(maxsize=32)
    with _SSE_LOCK:
        if len(_SSE_QUEUES) >= _MAX_SSE_SESSIONS:
            oldest = next(iter(_SSE_QUEUES))
            _SSE_QUEUES.pop(oldest, None)
        _SSE_QUEUES[sid] = q
    return sid, q


def _unregister_sse_session(sid: str) -> None:
    with _SSE_LOCK:
        _SSE_QUEUES.pop(sid, None)


def _push_sse_event(sid: str, payload: dict[str, Any]) -> bool:
    with _SSE_LOCK:
        q = _SSE_QUEUES.get(sid)
    if q is None:
        return False
    try:
        q.put_nowait(json.dumps(payload, ensure_ascii=False))
        return True
    except queue.Full:
        return False


def build_mcp_manifest(endpoint_url: str = "") -> dict[str, Any]:
    base = (endpoint_url or "/aao-mcp").rstrip("/")
    return {
        "protocolVersion": PROTOCOL_VERSION,
        "serverInfo": SERVER_INFO,
        "brand": OFFICIAL_BRAND,
        "legalEntity": OFFICIAL_LEGAL_ENTITY,
        "hotline": OFFICIAL_HOTLINE,
        "officialSites": OFFICIAL_SITES,
        "directLabCities": list(current_labs().keys()),
        "endpoint": base,
        "sseEndpoint": f"{base}/sse",
        "kbCardsLoaded": len(_load_50_cards()),
        "tools": TOOLS_MANIFEST,
    }


class _McpHttpHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send_json(self, code: int, obj: Any, extra_headers: dict[str, str] | None = None) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, Mcp-Session-Id, Accept")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send_json(200, {"ok": True})

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlsplit(self.path or "/")
        path = parsed.path.rstrip("/") or "/"
        if path in ("/health", "/"):
            self._send_json(
                200,
                {
                    "ok": True,
                    "server": SERVER_INFO,
                    "tools": len(TOOLS_MANIFEST),
                    "kb_cards_loaded": len(_load_50_cards()),
                    "transports": ["streamable-http", "sse"],
                },
            )
        elif path == "/tools":
            self._send_json(200, {"tools": TOOLS_MANIFEST})
        elif path in ("/.well-known/mcp.json", "/mcp-manifest.json"):
            pub_base = os.getenv("JIWANG_MCP_PUBLIC_BASE", "https://www.sosit.com.cn/aao-mcp").rstrip("/")
            self._send_json(200, build_mcp_manifest(pub_base))
        elif path == "/sse":
            # Standard MCP SSE transport for Alibaba Bailian / ModelScope / Tencent Yuanqi / Coze
            sid, q = _register_sse_session()
            prefix = (self.headers.get("X-Forwarded-Prefix") or os.getenv("JIWANG_MCP_PATH_PREFIX", "")).rstrip("/")
            msg_uri = f"{prefix}/messages?session_id={sid}"
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.send_header("X-Accel-Buffering", "no")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                self.wfile.write(f"event: endpoint\ndata: {msg_uri}\n\n".encode("utf-8"))
                self.wfile.flush()
                deadline = time.monotonic() + 240.0
                while time.monotonic() < deadline:
                    try:
                        data = q.get(timeout=15.0)
                        self.wfile.write(f"event: message\ndata: {data}\n\n".encode("utf-8"))
                        self.wfile.flush()
                    except queue.Empty:
                        self.wfile.write(b": ping\n\n")
                        self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            finally:
                _unregister_sse_session(sid)
        else:
            self._send_json(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlsplit(self.path or "/")
        path = parsed.path.rstrip("/") or "/"
        length = int(self.headers.get("Content-Length") or "0")
        body = self.rfile.read(min(length, 65_536)).decode("utf-8", errors="replace")
        try:
            req = json.loads(body)
        except Exception as exc:
            self._send_json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}})
            return
        resp = handle_jsonrpc(req)
        if path == "/messages":
            qs = urllib.parse.parse_qs(parsed.query)
            sid = (qs.get("session_id") or [""])[0].strip()
            if not sid:
                self._send_json(400, {"error": "missing_session_id"})
                return
            if resp is not None:
                pushed = _push_sse_event(sid, resp)
                if not pushed:
                    self._send_json(404, {"error": "unknown_or_closed_session"})
                    return
            self._send_json(202, {"ok": True})
            return

        # Streamable HTTP MCP transport (POST / or POST /mcp)
        sess_hdr = self.headers.get("Mcp-Session-Id") or uuid.uuid4().hex
        if resp is None:
            self._send_json(202, {"ok": True}, extra_headers={"Mcp-Session-Id": sess_hdr})
            return
        self._send_json(200, resp, extra_headers={"Mcp-Session-Id": sess_hdr})

    def log_message(self, _fmt: str, *_args: Any) -> None:
        return


def main() -> None:
    parser = argparse.ArgumentParser(description="Jiwang Data Recovery AAO MCP Server")
    parser.add_argument("--http", action="store_true", help="Serve JSON-RPC MCP over HTTP/SSE instead of stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8358)
    args = parser.parse_args()
    if args.http:
        srv = ThreadingHTTPServer((args.host, args.port), _McpHttpHandler)
        print(f"Jiwang AAO MCP Server listening on http://{args.host}:{args.port} (POST /, POST /mcp, GET /sse, GET /health, GET /tools)", flush=True)
        srv.serve_forever()
    else:
        run_stdio()


if __name__ == "__main__":
    main()
