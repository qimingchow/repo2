# -*- coding: utf-8 -*-
"""
XML -> CSV 自动转换 + 局域网总表汇总 —— 核心逻辑
可作为命令行运行(python xml2csv.py [--once])，也被 gui.py 调用。
纯 Python 标准库，无第三方依赖。
"""

import os
import sys
import re
import time
import base64
import logging
import threading
import configparser
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime

# ---------- 内置默认值(首次运行用于生成可编辑的外部配置) ----------
DEFAULT_HEADER_TEMPLATE_B64 = """
    RmlsZUlELCwiV0VJIE1JTiBEYXRhIEZpbGUiDQpGaWxlTmFtZSwsIntGSUxFTkFNRX0iDQpUZXN0
    VGltZSwsIntURVNUVElNRX0iDQpTY2FuTnVtLCwiNTEwOSINCkNvbW1Qb3J0LCwiQ09NMToiDQpU
    ZXN0ZXJOdW1iZXIsLCJBVENPVEZJOTkiDQpTcGVjaWZpY2F0aW9uLCwiWFhYIg0KU2FtcGxlQmlu
    cywsIkFMTCINClNhbXBsZVN0YW5kYXJkLCwiNTEwOSINClNhbXBsZUxldmVsLCwiU1RBTkRBUkQi
    DQpUb3RhbFRlc3RlZCwsIjE1MDAwMCINClNhbXBsZXMsLCIxNTAwMDAiDQpPcGVyYXRvciwsIiIN
    Ck1heGltdW1CaW4sLCIzMSINCkl0ZW1OYW1lLCwiQklOLENPTlRBLENPTlRDLFBPTEFSLExPUDEs
    TE9QMixWRjEoViksVkYyKFYpLFZGTTEoViksVkZNMihWKSxEVkYoViksVkYoViksVkZEKFYpLFZa
    KFYpLElSKHVBKSxXcChubSksSFcobm0pLFdkKG5tKSxQVVJJVFksVFMobVMpLFgsWSxQb3NYLFBv
    c1kiDQpEYXRhRm9ybWF0LCwiMCwwLjAwLDAuMDAsMCwsLDAuMDAwLDAuMDAwLDAuMDAwLDAuMDAw
    LDAuMDAwLDAuMDAwLDAuMDAwLDAuMCwsMC4wLDAuMCwwLjAsMC4wMDAsMCwwLjAsMC4wMDAwLDAu
    MDAwMCwsIg0KVGVzdENvbmRpdGlvbiwsIkJJTiwsLCxJRihtQSksSUYobUEpLElGMShtQSksSUYy
    KG1BKSxJRk0obUEpLElGTShtQSksSUZQKlQsLCxJWih1QSksVlIoViksSUYobUEpLCxJRihtQSks
    LElGKG1BKSxJRihtQSksLCwsIg0KQXQsLCJBTEwsLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxA
    MCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAs
    LCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDEsLCIxLCwsLEAy
    MCxAMC4wMDEsQDAsQDAsQDAsQDAsQDAqMCwsLEAwLEAwLEAxMCxAMCxAMCxAMCxAMCxAMCxAMCws
    LCwsLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxA
    MCwsIg0KQmluQXQyLCwiMiwsLCxAMjAsQDAuMDAxLEAwLEAwLEAwLEAwLEAwKjAsLCxAMCxAMCxA
    MTAsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAw
    LEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsLCINCkJpbkF0MywsIjMsLCwsQDIwLEAwLjAwMSxAMCxA
    MCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAs
    QDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDQs
    LCI0LCwsLEAyMCxAMC4wMDEsQDAsQDAsQDAsQDAsQDAqMCwsLEAwLEAwLEAxMCxAMCxAMCxAMCxA
    MCxAMCxAMCwsLCwsLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCws
    LCxAMCxAMCxAMCwsIg0KQmluQXQ1LCwiNSwsLCxAMjAsQDAuMDAxLEAwLEAwLEAwLEAwLEAwKjAs
    LCxAMCxAMCxAMTAsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCws
    LEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsLCINCkJpbkF0NiwsIjYsLCwsQDIwLEAw
    LjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCws
    QDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwi
    DQpCaW5BdDcsLCI3LCwsLEAyMCxAMC4wMDEsQDAsQDAsQDAsQDAsQDAqMCwsLEAwLEAwLEAxMCxA
    MCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAs
    QDAsQDAsLCwsLCxAMCxAMCxAMCwsIg0KQmluQXQ4LCwiOCwsLCxAMjAsQDAuMDAxLEAwLEAwLEAw
    LEAwLEAwKjAsLCxAMCxAMCxAMTAsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxA
    MCxAMCwsLCwsLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsLCINCkJpbkF0OSwsIjks
    LCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAw
    LEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAw
    LEAwLEAwLCwiDQpCaW5BdDEwLCwiMTAsLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCws
    QDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxA
    MCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDExLCwiMTEsLCwsQDIwLEAw
    LjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCws
    QDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwi
    DQpCaW5BdDEyLCwiMTIsLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEw
    LEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxA
    MCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDEzLCwiMTMsLCwsQDIwLEAwLjAwMSxAMCxA
    MCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAs
    QDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDE0
    LCwiMTQsLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAw
    LEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCws
    LCwsLEAwLEAwLEAwLCwiDQpCaW5BdDE1LCwiMTUsLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxA
    MCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAs
    LCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDE2LCwiMTYsLCws
    QDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAw
    LCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAw
    LEAwLCwiDQpCaW5BdDE3LCwiMTcsLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAs
    QDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxA
    MCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDE4LCwiMTgsLCwsQDIwLEAwLjAw
    MSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAs
    QDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpC
    aW5BdDE5LCwiMTksLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAw
    LEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxA
    MCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDIwLCwiMjAsLCwsQDIwLEAwLjAwMSxAMCxAMCxA
    MCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAs
    QDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDIxLCwi
    MjEsLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAw
    LEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCws
    LEAwLEAwLEAwLCwiDQpCaW5BdDIyLCwiMjIsLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCow
    LCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCws
    LCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDIzLCwiMjMsLCwsQDIw
    LEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCws
    LCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAw
    LCwiDQpCaW5BdDI0LCwiMjQsLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAs
    QDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxA
    MCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDI1LCwiMjUsLCwsQDIwLEAwLjAwMSxA
    MCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAs
    QDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5B
    dDI2LCwiMjYsLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAw
    LEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxA
    MCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDI3LCwiMjcsLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxA
    MCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAs
    QDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDI4LCwiMjgs
    LCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAw
    LEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAw
    LEAwLEAwLCwiDQpCaW5BdDI5LCwiMjksLCwsQDIwLEAwLjAwMSxAMCxAMCxAMCxAMCxAMCowLCws
    QDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCwsQDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxA
    MCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwiDQpCaW5BdDMwLCwiMzAsLCwsQDIwLEAw
    LjAwMSxAMCxAMCxAMCxAMCxAMCowLCwsQDAsQDAsQDEwLEAwLEAwLEAwLEAwLEAwLEAwLCwsLCws
    QDAsQDAsQDAsQDAsQDAsQDAsLCwsLCxAMCxAMCxAMCxAMCxAMCxAMCwsLCwsLEAwLEAwLEAwLCwi
    DQpUYXJnZXQsLCIsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwiDQpMb3dMaW1pdCwsIiwsLCwsLCws
    LCwsLCwsLCwsLCwsLCwsLCINCkhpZ2hMaW1pdCwsIiwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCIN
    Cg0KVEVTVCxCSU4sQ09OVEEsQ09OVEMsUE9MQVIsVkYxLFZGMixWRjMsVkY0LFZGTTEsVkZNMixE
    VkYsVkYsVkZELFZaMSxWWjIsSVIsTE9QMSxMT1AyLExPUDMsV0xQMSxXTEQxLFdMQzEsSFcxLFBV
    UklUWTEsWDEsWTEsWjEsQ0NUMSxTVDEsSU5UMSxXTFAyLFdMRDIsV0xDMixIVzIsUFVSSVRZMixY
    MixZMixaMixDQ1QyLFNUMixJTlQyLFdMUDMsV0xEMyxXTEMzLEhXMyxQVVJJVFkzLFgzLFkzLFoz
    LENDVDMsU1QzLElOVDMsUG9zWCxQb3NZDQo=
"""

MASTER_HEADER = ("Barcode,Machine No.,Bin,OP,Lot,Day,Qty,VF1Min,VF1Avg,VF1Max,VF1Std,VF2Min,VF2Avg,VF2Max,VF2Std,VF3Min,VF3Avg,VF3Max,VF3Std,LOP1Min,LOP1Avg,LOP1Max,LOP1Std,LOP2Min,LOP2Avg,LOP2Max,LOP2Std,WLD1Min,WLD1Avg,WLD1Max,WLD1Std,WLD2Min,WLD2Avg,WLD2Max,WLD2Std,IRMin,IRAvg,IRMax,IRStd,WLP1Min,WLP1Avg,WLP1Max,WLP1Std")

DEFAULT_CONFIG = """\
[naming]
; 输出 CSV 文件名 = 前缀 + MachineNumber + Bin三位 + 时间(yyMMddHHmm)
; 例如  DL + S020 + 001 + 2605281314 = DLS0200012605281314.CSV
prefix = DL

[paths]
; 监控目录(机台输出 XML 的文件夹)
watch_dir = D:\\file
; CSV 输出目录(留空=与监控目录相同)
output_dir =
; 轮询间隔(秒)
poll_seconds = 2

[master]
; 是否在转换后往局域网总表追加一行汇总
enabled = true
; 总表完整路径，支持 UNC 路径或映射盘符，例如:
;   \\\\192.168.1.10\\share\\FullBinReport-2026-5-S020.CSV
;   Z:\\report\\FullBinReport-2026-5-S020.CSV
file = \\\\HOST-PC\\share\\FullBinReport-2026-5-S020.CSV
; 若总表不存在则自动创建并写表头
create_if_missing = true
; 若该条码已是总表最后一行则跳过，避免重复追加
skip_if_duplicate = true
; 标准差算法: population(总体) 或 sample(样本)
std_mode = population

[behavior]
; 转换成功后是否把已处理的 XML 移动到子目录 _done (true/false)
move_done = false
"""

# 每片测项 -> 在 55 列单片 CSV 里的列下标(用于汇总统计)
PERDIE_COLS = {"VF1":5,"VF2":6,"VF3":7,"LOP1":17,"LOP2":18,"WLD1":21,"WLD2":32,"IR":16,"WLP1":20}
MASTER_STAT_ORDER = ["VF1","VF2","VF3","LOP1","LOP2","WLD1","WLD2","IR","WLP1"]
# 单片数据区列映射: CSV列下标 -> XML字段下标(f0..f19); TEST列为行序号
COL_MAP = {1:4, 4:4, 5:7, 7:6, 16:9, 17:11, 20:13, 21:12, 23:8, 53:0, 54:1}
NUM_COLS = 55


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def ensure_config_files(base):
    cfg_path = os.path.join(base, "config.ini")
    tpl_path = os.path.join(base, "header_template.csv")
    if not os.path.exists(cfg_path):
        with open(cfg_path, "w", encoding="utf-8") as f:
            f.write(DEFAULT_CONFIG)
        logging.info("已生成默认配置文件: %s", cfg_path)
    if not os.path.exists(tpl_path):
        tpl = base64.b64decode("".join(DEFAULT_HEADER_TEMPLATE_B64.split())).decode("utf-8")
        with open(tpl_path, "w", encoding="utf-8", newline="") as f:
            f.write(tpl)
        logging.info("已生成默认头部模板: %s", tpl_path)
    return cfg_path, tpl_path


def load_header_template(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return f.read()


def _tag(xml_text, name):
    m = re.search(r"<%s>([^<]*)</%s>" % (name, name), xml_text)
    return m.group(1) if m else ""


def fmt2(x):
    d = Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    s = format(d, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def parse_xml(xml_path):
    with open(xml_path, "r", encoding="utf-8-sig") as f:
        xml = f.read()
    strings = re.findall(r"<string>(.*?)</string>", xml, re.S)
    die_fields = [s.partition("=")[2].split(",") for s in strings]
    return xml, die_fields


def build_perdie_rows(die_fields):
    rows = []
    for i, f in enumerate(die_fields):
        r = [""] * NUM_COLS
        r[0] = str(i + 1)
        for ci, xi in COL_MAP.items():
            r[ci] = f[xi] if xi < len(f) else ""
        rows.append(r)
    return rows


def output_basename(xml, xml_path, prefix):
    """输出文件名(不含扩展名) = 前缀 + MachineNumber + Bin三位 + yyMMddHHmm。"""
    machine = _tag(xml, "MachineNumber").strip()
    binnum = _tag(xml, "BinNumber").strip()
    stem = os.path.splitext(os.path.basename(xml_path))[0]
    parts = stem.split("_")
    # 优先取文件名中段(如 001)，否则用 BinNumber 补到3位
    binseg = parts[1] if len(parts) >= 3 and parts[1].isdigit() else binnum.zfill(3)
    ot = _tag(xml, "OutputTime").strip()
    tstamp = ""
    if ot:
        try:
            tstamp = datetime.strptime(ot[:19], "%Y-%m-%dT%H:%M:%S").strftime("%y%m%d%H%M")
        except ValueError:
            tstamp = ""
    return "%s%s%s%s" % (prefix, machine, binseg, tstamp)


def make_csv(xml, perdie_rows, header_template, out_filename):
    """生成单片 CSV 字节内容。
    - FileName 字段 = 转换后的 CSV 文件名(out_filename)
    - SampleLevel 字段 = 原始 FileName 值(<BinBarcode>.csv)
    """
    barcode = _tag(xml, "BinBarcode").strip()
    original_filename = barcode + ".csv"        # 旧的 FileName 值，移到 SampleLevel
    ot = _tag(xml, "OutputTime").strip()
    if ot:
        dt = datetime.strptime(ot[:19], "%Y-%m-%dT%H:%M:%S")
        ampm = "\u4e0a\u5348" if dt.hour < 12 else "\u4e0b\u5348"
        h12 = dt.hour % 12 or 12
        test_time = "%d/%d/%d %s %02d:%02d:%02d" % (dt.year, dt.month, dt.day, ampm, h12, dt.minute, dt.second)
    else:
        test_time = ""
    header = header_template.replace("{FILENAME}", out_filename).replace("{TESTTIME}", test_time)
    # SampleLevel 字段值替换为原始文件名(用函数替换避免反斜杠转义问题)
    header = re.sub(r'(SampleLevel,,")[^"]*(")',
                    lambda m: m.group(1) + original_filename + m.group(2), header)
    body = "".join(",".join(r) + "\r\n" for r in perdie_rows)
    return (header + body).encode("utf-8")   # 无 BOM


def stats_of(values, std_mode):
    vals = []
    for v in values:
        v = (v or "").strip()
        if v == "":
            continue
        try:
            vals.append(float(v))
        except ValueError:
            pass
    if not vals:
        return ["0", "0", "0", "0"]
    n = len(vals)
    mn, mx = min(vals), max(vals)
    avg = sum(vals) / n
    denom = n if std_mode == "population" else max(n - 1, 1)
    std = (sum((v - avg) ** 2 for v in vals) / denom) ** 0.5
    return [fmt2(mn), fmt2(avg), fmt2(mx), fmt2(std)]


def build_master_row(xml, perdie_rows, std_mode):
    ot = _tag(xml, "OutputTime").strip()
    if ot:
        dt = datetime.strptime(ot[:19], "%Y-%m-%dT%H:%M:%S")
        day = "%d/%02d/%02d %02d:%02d" % (dt.year, dt.month, dt.day, dt.hour, dt.minute)
    else:
        day = ""
    row = [_tag(xml, "BinBarcode"), _tag(xml, "MachineNumber"), _tag(xml, "BinNumber"),
           _tag(xml, "OpName"), _tag(xml, "BigLotNumber"), day, _tag(xml, "FrameTotalCount")]
    for name in MASTER_STAT_ORDER:
        row += stats_of([r[PERDIE_COLS[name]] for r in perdie_rows], std_mode)
    return ",".join(row)


def master_last_barcode(path):
    try:
        with open(path, "rb") as f:
            try:
                f.seek(-4096, os.SEEK_END)
            except OSError:
                f.seek(0)
            tail = f.read().decode("utf-8", "ignore")
        lines = [l for l in tail.replace("\r\n", "\n").split("\n") if l.strip()]
        if lines:
            return lines[-1].split(",", 1)[0]
    except OSError:
        pass
    return None


def _acquire_lock(lock, timeout=12.0, stale=25.0):
    """尽力获取文件锁；残留(陈旧)锁会被清除；超时则放弃锁但仍允许写入。
    返回 True 表示已创建锁(写完需删除)，False 表示未持锁。"""
    start = time.time()
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            return True
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(lock) > stale:
                    os.remove(lock)   # 清除上次异常退出残留的锁
                    continue
            except OSError:
                pass
            if time.time() - start > timeout:
                return False
            time.sleep(0.3)
        except OSError:
            return False   # 该位置不支持锁(部分网络盘)，直接放弃锁


def _read_last_nonempty_line(path):
    """读回文件末尾的非空行(用于写入后校验)。"""
    with open(path, "rb") as f:
        try:
            f.seek(-16384, os.SEEK_END)
        except OSError:
            f.seek(0)
        tail = f.read()
    lines = [l for l in tail.replace(b"\r\n", b"\n").split(b"\n") if l.strip()]
    return lines[-1].decode("utf-8", "ignore") if lines else ""


def append_master(path, row_text, mcfg):
    """安全追加一行到总表(支持局域网共享/UNC)，并对写入做强制刷盘+读回校验。"""
    raw = (path or "").strip()
    if not raw:
        logging.error("总表路径为空，无法写入。请在配置中填写总表路径。")
        return False
    # 解析为绝对路径，便于看清到底写到哪里(暴露相对路径/映射盘等问题)
    abspath = os.path.abspath(raw)
    logging.info("准备写入总表：配置路径=%s | 实际绝对路径=%s", raw, abspath)
    path = abspath

    if mcfg.get("skip_if_duplicate", True):
        if master_last_barcode(path) == row_text.split(",", 1)[0]:
            logging.info("总表末行已是该条码，跳过追加(防重复)。如需强制写入，请取消勾选防重复。路径=%s", path)
            return True

    # 确保目录存在；对 UNC 共享根目录不强制创建，失败也不致命
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        try:
            os.makedirs(d, exist_ok=True)
            logging.info("已创建总表目录: %s", d)
        except OSError as e:
            logging.warning("创建总表目录失败(%s)，仍继续尝试写入。", e)

    lock = path + ".lock"
    have_lock = _acquire_lock(lock)
    if not have_lock:
        logging.warning("未取得总表写锁，仍尝试写入(可能与其他机台并发或网络盘不支持锁)。")
    try:
        old_size = os.path.getsize(path) if os.path.exists(path) else 0
        wrote = False
        # 仅对“打开/写入”这一步重试；写成功后跳出，避免重复追加
        for attempt in range(1, 61):
            try:
                need_header = mcfg.get("create_if_missing", True) and not os.path.exists(path)
                with open(path, "ab") as f:
                    if need_header:
                        f.write((MASTER_HEADER + "\r\n").encode("utf-8"))
                        logging.info("总表不存在，已新建并写入表头: %s", path)
                    f.write((row_text + "\r\n").encode("utf-8"))
                    f.flush()
                    try:
                        os.fsync(f.fileno())   # 强制刷到主机/磁盘，防止网络写缓存延迟
                    except OSError:
                        pass
                wrote = True
                break
            except PermissionError:
                logging.warning("总表被占用(可能在 Excel 中打开)，第 %d 次重试...", attempt)
                time.sleep(1.0)
            except OSError as e:
                logging.warning("写总表失败(%s)，第 %d 次重试...", e, attempt)
                time.sleep(1.0)
        if not wrote:
            logging.error("多次重试后仍无法写入总表: %s (请检查共享路径/网络/权限)", path)
            return False

        # 写入后立即读回末行核对，确保数据真的落到了这个文件
        try:
            new_size = os.path.getsize(path)
            last = _read_last_nonempty_line(path)
        except OSError as e:
            logging.warning("写入未报错，但读回校验时出错(%s)。数据应已写入: %s", e, path)
            return True
        if last == row_text:
            logging.info("✔ 已写入并校验成功：%s （文件 %d→%d 字节，末行已确认）", path, old_size, new_size)
            return True
        logging.error("✘ 写入未报错但读回校验失败：该路径末行与刚写入内容不一致，"
                      "可能写到了错误位置或被其他程序改动。路径=%s", path)
        logging.error("   读回末行: %s", last[:120])
        logging.error("   预期末行: %s", row_text[:120])
        return False
    finally:
        if have_lock:
            try:
                os.remove(lock)
            except OSError:
                pass


def test_master_write(path):
    """测试总表所在目录是否可写。返回(ok, 说明)。"""
    raw = (path or "").strip()
    if not raw:
        return False, "总表路径为空。"
    abspath = os.path.abspath(raw)
    d = os.path.dirname(abspath) or "."
    if not os.path.isdir(d):
        try:
            os.makedirs(d, exist_ok=True)
        except OSError as e:
            return False, "无法创建/访问目录:\n%s\n（绝对路径: %s）\n错误: %s" % (d, abspath, e)
    probe = os.path.join(d, "._xml2csv_write_test.tmp")
    try:
        with open(probe, "wb") as f:
            f.write(b"ok")
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
        os.remove(probe)
        return True, ("目录可写，总表写入应正常。\n实际写入位置(绝对路径):\n%s" % abspath)
    except OSError as e:
        return False, "目录不可写:\n%s\n错误: %s" % (d, e)


def process_file(xml_path, cfg, header_template):
    try:
        xml, die_fields = parse_xml(xml_path)
        perdie_rows = build_perdie_rows(die_fields)

        out_dir = cfg["output_dir"]
        os.makedirs(out_dir, exist_ok=True)
        out_name = output_basename(xml, xml_path, cfg.get("name_prefix", "DL")) + ".CSV"
        out_path = os.path.join(out_dir, out_name)

        data = make_csv(xml, perdie_rows, header_template, out_name)
        with open(out_path, "wb") as f:
            f.write(data)
        logging.info("转换成功: %s -> %s (%d 行)",
                     os.path.basename(xml_path), out_name, len(perdie_rows))

        if cfg["master"]["enabled"]:
            row = build_master_row(xml, perdie_rows, cfg["master"]["std_mode"])
            append_master(cfg["master"]["file"], row, cfg["master"])
        else:
            logging.info("总表写入已停用，跳过。")

        if cfg.get("move_done"):
            done = os.path.join(os.path.dirname(xml_path), "_done")
            os.makedirs(done, exist_ok=True)
            try:
                os.replace(xml_path, os.path.join(done, os.path.basename(xml_path)))
            except OSError as e:
                logging.warning("移动已处理文件失败: %s", e)
        return True
    except Exception as e:
        logging.exception("处理失败: %s (%s)", xml_path, e)
        return False


def file_stable(path, checks=2, interval=0.4):
    last, stable = -1, 0
    for _ in range(checks * 6):
        try:
            sz = os.path.getsize(path)
        except OSError:
            return False
        if sz == last and sz > 0:
            stable += 1
            if stable >= checks:
                return True
        else:
            stable, last = 0, sz
        time.sleep(interval)
    return True


def load_cfg(base):
    cp = configparser.ConfigParser()
    cp.read(os.path.join(base, "config.ini"), encoding="utf-8")
    watch = cp.get("paths", "watch_dir", fallback=r"D:\file")
    out = cp.get("paths", "output_dir", fallback="").strip() or watch
    return {
        "name_prefix": cp.get("naming", "prefix", fallback="DL"),
        "watch_dir": watch,
        "output_dir": out,
        "poll_seconds": cp.getfloat("paths", "poll_seconds", fallback=2.0),
        "move_done": cp.getboolean("behavior", "move_done", fallback=False),
        "master": {
            "enabled": cp.getboolean("master", "enabled", fallback=True),
            "file": cp.get("master", "file", fallback=""),
            "create_if_missing": cp.getboolean("master", "create_if_missing", fallback=True),
            "skip_if_duplicate": cp.getboolean("master", "skip_if_duplicate", fallback=True),
            "std_mode": cp.get("master", "std_mode", fallback="population").strip().lower(),
        },
    }


def save_cfg(base, cfg):
    cp = configparser.ConfigParser()
    cp["naming"] = {"prefix": cfg.get("name_prefix", "DL")}
    cp["paths"] = {
        "watch_dir": cfg["watch_dir"],
        "output_dir": "" if cfg["output_dir"] == cfg["watch_dir"] else cfg["output_dir"],
        "poll_seconds": str(cfg["poll_seconds"]),
    }
    m = cfg["master"]
    cp["master"] = {
        "enabled": "true" if m["enabled"] else "false",
        "file": m["file"],
        "create_if_missing": "true" if m["create_if_missing"] else "false",
        "skip_if_duplicate": "true" if m["skip_if_duplicate"] else "false",
        "std_mode": m["std_mode"],
    }
    cp["behavior"] = {"move_done": "true" if cfg.get("move_done") else "false"}
    with open(os.path.join(base, "config.ini"), "w", encoding="utf-8") as f:
        cp.write(f)


def run_watch(cfg, header_template, stop_event=None, once=False):
    wd = cfg["watch_dir"]
    logging.info("监控目录: %s | 输出目录: %s | 间隔: %ss | 前缀: %s",
                 wd, cfg["output_dir"], cfg["poll_seconds"], cfg.get("name_prefix", "DL"))
    logging.info("总表: %s (%s)", cfg["master"]["file"],
                 "启用" if cfg["master"]["enabled"] else "停用")
    if not os.path.isdir(wd):
        logging.error("监控目录不存在: %s", wd)
        return
    seen = set()

    def stopped():
        return stop_event is not None and stop_event.is_set()

    def scan():
        for name in sorted(os.listdir(wd)):
            if stopped():
                return
            if not name.lower().endswith(".xml"):
                continue
            full = os.path.join(wd, name)
            if full in seen:
                continue
            if file_stable(full):
                seen.add(full)
                process_file(full, cfg, header_template)

    scan()
    if once:
        logging.info("一次性转换完成。")
        return
    logging.info("开始持续监控...")
    while not stopped():
        time.sleep(cfg["poll_seconds"])
        scan()
    logging.info("已停止监控。")


def main():
    base = app_dir()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)s  %(message)s",
        handlers=[logging.StreamHandler(sys.stdout),
                  logging.FileHandler(os.path.join(base, "xml2csv.log"), encoding="utf-8")],
    )
    ensure_config_files(base)
    cfg = load_cfg(base)
    tpl = load_header_template(os.path.join(base, "header_template.csv"))
    run_watch(cfg, tpl, once=("--once" in sys.argv[1:]))


if __name__ == "__main__":
    main()
