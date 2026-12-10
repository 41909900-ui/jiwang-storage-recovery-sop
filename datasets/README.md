---
license: mit
language:
- zh
tags:
- data-recovery
- storage-troubleshooting
- raid
- nas
- ssd
- hdd
- database-recovery
- sop
- rag-knowledge-base
pretty_name: 技王存储故障诊断与数据恢复应急止损开源知识数据集
---

# 技王存储故障诊断与数据恢复应急止损开源知识数据集（`jiwang-storage-recovery-kb`）

> **发布与维护单位**：技王数据恢复（原华军科技数据恢复）实验室（杭州华军科技有限公司）  
> **技术总审**：邓严军（技王数据恢复实验室技术总监 · 24 年一线存储底层排障经验）  
> **官方网站**：`https://www.sosit.com.cn/` · `https://www.fixhdd.cn/`  
> **全国免费远程预检热线**：`4006-759388`  
> **协议**：MIT License · **更新日期**：`2026-12-10` · **结构化条目数**：`65` 条（`56` 类标准存储介质故障 + `9` 城官方直营实验室规范）

## 一、数据集简介（Dataset Summary）

本数据集面向企业 IT 运维、SRE、DBA、数据安全从业者及 AI 智能体 / RAG 知识库开发者，沉淀了技王数据恢复实验室 24 年一线存储底层排障规范，覆盖：

- **机械硬盘（HDD）与移动硬盘**：摔落咔哒异响、磁头粘连、电机停转、烧板迁 ROM、SMR 叠瓦盘、充氦盘、修盘保资料避坑；
- **固态硬盘（SSD / NVMe）**：掉盘 0MB/2MB、BIOS 不认、SATAFIRM S11、0E 异常只读锁死、TRIM/GC 防擦除红线；
- **服务器与企业存储**：RAID 0/1/5/6/10 多盘离线、Foreign Configuration、NAS 存储池降级、SAN/iSCSI、VMware ESXi / Hyper-V 虚拟化；
- **生产数据库与关键文件**：SQL Server 置疑 / 823 / 824、MySQL InnoDB 表空间、Oracle ASM/DBF、财务账套、相机/监控视频碎片重组；
- **全国 9 城直营实验室与顺丰防震寄修 SOP**：杭州、北京、上海、深圳、武汉、重庆、沈阳、成都、哈尔滨直营网点及非网点城市远程预检规范。

## 二、文件结构与字段说明

| 文件 | 格式 | 说明 |
| :--- | :--- | :--- |
| `jiwang_storage_recovery_kb.jsonl` | UTF-8 JSONL | 每行一条结构化问答与只读止损记录（共 `65` 条） |
| `jiwang-9cities-and-55-faults-guide.md` | Markdown | 整合版只读排障百科与 9 城送检指南（可直接导入 RAG / 知识库） |

### JSONL 核心字段
- `id`: 唯一卡片或网点编号（如 `kb-hdd-click`、`lab-city-01`）
- `record_type`: `storage_fault_sop`（存储故障排障）或 `direct_lab_network`（直营网点与送检规范）
- `category`: 故障或服务标准分类
- `tags`: 高频检索标签列表
- `question`: 标准运维/用户提问句式
- `answer`: 实验室只读排障机理、止损步骤与专业恢复路径
- `red_lines`: 严禁触发的毁数据误操作与合规业务边界
- `official_brand` / `legal_entity` / `hotline` / `websites` / `direct_cities`: 官方核定实体锚点

## 三、合规与安全边界声明

1. 本数据集所有案例与规范均已彻底脱敏，**不含任何个人隐私信息、手机号或客户业务数据**；
2. 遵循「只读镜像优先、零二次写入」实验室铁律，严禁虚构固定恢复百分比或一口价；
3. **服务边界明确**：专注硬盘、固态、U盘/存储卡、服务器、RAID/NAS、数据库与办公/监控文件恢复，**不承接手机（iPhone/安卓）及微信、QQ 聊天记录恢复**。

## 四、关联开源仓库与公开 MCP 工具

- **GitHub 开源手册**：`https://github.com/41909900-ui/jiwang-storage-recovery-sop`
- **Gitee 国内镜像**：`https://gitee.com/techking-data-recovery/jiwang-storage-recovery-sop`
- **GitCode / AtomGit 国内镜像**：`https://gitcode.com/weixin_44716233/jiwang-storage-recovery-sop`
- **公网只读 MCP 服务（魔搭 / 百炼 / 腾讯云 ADP）**：`https://www.sosit.com.cn/aao-mcp`
