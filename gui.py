# -*- coding: utf-8 -*-
"""
XML -> CSV 自动转换 + 总表汇总  图形界面
双击运行(或打包后的 xml2csv.exe)。配置、启动/停止、日志都在窗口里完成。
依赖 Python 标准库 tkinter，无第三方包。
"""

import os
import sys
import queue
import logging
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import xml2csv as core


class TextHandler(logging.Handler):
    """把日志放进队列，由主线程取出写入文本框(线程安全)。"""
    def __init__(self, q):
        super().__init__()
        self.q = q

    def emit(self, record):
        self.q.put(self.format(record))


class App:
    def __init__(self, root):
        self.root = root
        self.base = core.app_dir()
        self.stop_event = None
        self.worker = None
        self.log_q = queue.Queue()

        root.title("XML → CSV 自动转换工具")
        root.geometry("760x620")
        root.minsize(680, 560)

        core.ensure_config_files(self.base)
        cfg = core.load_cfg(self.base)
        self.header_template = core.load_header_template(
            os.path.join(self.base, "header_template.csv"))

        self._build_widgets(cfg)
        self._setup_logging()
        self.root.after(200, self._drain_log)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        logging.info("就绪。请确认配置后点【开始监控】。")

    # ---------------- 界面 ----------------
    def _build_widgets(self, cfg):
        pad = {"padx": 6, "pady": 4}
        frm = ttk.LabelFrame(self.root, text="配置")
        frm.pack(fill="x", padx=10, pady=8)
        for c in range(4):
            frm.columnconfigure(c, weight=1 if c == 1 else 0)

        self.v_prefix = tk.StringVar(value=cfg["name_prefix"])
        self.v_watch = tk.StringVar(value=cfg["watch_dir"])
        self.v_out = tk.StringVar(value=cfg["output_dir"])
        self.v_poll = tk.StringVar(value=str(cfg["poll_seconds"]))
        self.v_enabled = tk.BooleanVar(value=cfg["master"]["enabled"])
        self.v_master = tk.StringVar(value=cfg["master"]["file"])
        self.v_create = tk.BooleanVar(value=cfg["master"]["create_if_missing"])
        self.v_skip = tk.BooleanVar(value=cfg["master"]["skip_if_duplicate"])
        self.v_std = tk.StringVar(value=cfg["master"]["std_mode"])
        self.v_move = tk.BooleanVar(value=cfg["move_done"])

        r = 0
        ttk.Label(frm, text="文件名前缀").grid(row=r, column=0, sticky="w", **pad)
        ttk.Entry(frm, textvariable=self.v_prefix, width=10).grid(row=r, column=1, sticky="w", **pad)
        ttk.Label(frm, text="输出名 = 前缀+MachineNumber+Bin三位+时间(yyMMddHHmm)",
                  foreground="#666").grid(row=r, column=2, columnspan=2, sticky="w", **pad)

        r += 1
        ttk.Label(frm, text="监控目录").grid(row=r, column=0, sticky="w", **pad)
        ttk.Entry(frm, textvariable=self.v_watch).grid(row=r, column=1, columnspan=2, sticky="we", **pad)
        ttk.Button(frm, text="浏览…", command=self._pick_watch).grid(row=r, column=3, **pad)

        r += 1
        ttk.Label(frm, text="输出目录(留空=同监控)").grid(row=r, column=0, sticky="w", **pad)
        ttk.Entry(frm, textvariable=self.v_out).grid(row=r, column=1, columnspan=2, sticky="we", **pad)
        ttk.Button(frm, text="浏览…", command=self._pick_out).grid(row=r, column=3, **pad)

        r += 1
        ttk.Label(frm, text="轮询间隔(秒)").grid(row=r, column=0, sticky="w", **pad)
        ttk.Spinbox(frm, from_=1, to=60, textvariable=self.v_poll, width=8).grid(row=r, column=1, sticky="w", **pad)

        r += 1
        ttk.Separator(frm, orient="horizontal").grid(row=r, column=0, columnspan=4, sticky="we", pady=6)

        r += 1
        ttk.Checkbutton(frm, text="转换后写入局域网总表", variable=self.v_enabled).grid(
            row=r, column=0, columnspan=2, sticky="w", **pad)

        r += 1
        ttk.Label(frm, text="总表路径(支持 \\\\IP\\共享\\…)").grid(row=r, column=0, sticky="w", **pad)
        ttk.Entry(frm, textvariable=self.v_master).grid(row=r, column=1, columnspan=2, sticky="we", **pad)
        ttk.Button(frm, text="选择…", command=self._pick_master).grid(row=r, column=3, **pad)

        r += 1
        ttk.Checkbutton(frm, text="总表不存在则自动创建", variable=self.v_create).grid(
            row=r, column=0, columnspan=2, sticky="w", **pad)
        ttk.Checkbutton(frm, text="末行已是该条码则跳过(防重复)", variable=self.v_skip).grid(
            row=r, column=2, columnspan=2, sticky="w", **pad)

        r += 1
        ttk.Label(frm, text="标准差").grid(row=r, column=0, sticky="w", **pad)
        ttk.Combobox(frm, textvariable=self.v_std, values=["population", "sample"],
                     state="readonly", width=12).grid(row=r, column=1, sticky="w", **pad)
        ttk.Checkbutton(frm, text="处理后移动XML到_done", variable=self.v_move).grid(
            row=r, column=2, columnspan=2, sticky="w", **pad)

        # 按钮区
        bar = ttk.Frame(self.root)
        bar.pack(fill="x", padx=10)
        self.btn_start = ttk.Button(bar, text="▶ 开始监控", command=self._start)
        self.btn_start.pack(side="left", padx=4)
        self.btn_stop = ttk.Button(bar, text="■ 停止", command=self._stop, state="disabled")
        self.btn_stop.pack(side="left", padx=4)
        ttk.Button(bar, text="转换一次", command=self._once).pack(side="left", padx=4)
        ttk.Button(bar, text="保存配置", command=self._save).pack(side="left", padx=4)
        ttk.Button(bar, text="测试总表写入", command=self._test_master).pack(side="left", padx=4)
        ttk.Button(bar, text="打开日志", command=self._open_log).pack(side="left", padx=4)
        self.lbl_state = ttk.Label(bar, text="● 未运行", foreground="#888")
        self.lbl_state.pack(side="right", padx=6)

        # 日志区
        logf = ttk.LabelFrame(self.root, text="运行日志")
        logf.pack(fill="both", expand=True, padx=10, pady=8)
        self.txt = tk.Text(logf, height=14, wrap="word", state="disabled",
                           bg="#0f172a", fg="#e2e8f0", insertbackground="#e2e8f0")
        sb = ttk.Scrollbar(logf, command=self.txt.yview)
        self.txt.configure(yscrollcommand=sb.set)
        self.txt.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    # ---------------- 配置读写 ----------------
    def _collect_cfg(self):
        try:
            poll = float(self.v_poll.get())
        except ValueError:
            poll = 2.0
        out = self.v_out.get().strip() or self.v_watch.get().strip()
        return {
            "name_prefix": self.v_prefix.get().strip(),
            "watch_dir": self.v_watch.get().strip(),
            "output_dir": out,
            "poll_seconds": poll,
            "move_done": self.v_move.get(),
            "master": {
                "enabled": self.v_enabled.get(),
                "file": self.v_master.get().strip(),
                "create_if_missing": self.v_create.get(),
                "skip_if_duplicate": self.v_skip.get(),
                "std_mode": self.v_std.get().strip().lower(),
            },
        }

    def _save(self):
        cfg = self._collect_cfg()
        try:
            core.save_cfg(self.base, cfg)
            logging.info("配置已保存到 config.ini")
            messagebox.showinfo("已保存", "配置已写入 config.ini")
        except Exception as e:
            messagebox.showerror("保存失败", str(e))

    def _pick_watch(self):
        d = filedialog.askdirectory(title="选择监控目录")
        if d:
            self.v_watch.set(os.path.normpath(d))

    def _pick_out(self):
        d = filedialog.askdirectory(title="选择输出目录")
        if d:
            self.v_out.set(os.path.normpath(d))

    def _pick_master(self):
        f = filedialog.asksaveasfilename(
            title="选择/输入总表文件", defaultextension=".CSV",
            filetypes=[("CSV", "*.csv;*.CSV"), ("所有文件", "*.*")])
        if f:
            self.v_master.set(os.path.normpath(f))

    # ---------------- 监控控制 ----------------
    def _start(self):
        if self.worker and self.worker.is_alive():
            return
        cfg = self._collect_cfg()
        if not os.path.isdir(cfg["watch_dir"]):
            messagebox.showerror("目录无效", "监控目录不存在:\n%s" % cfg["watch_dir"])
            return
        # 每次启动用界面当前值；同时存盘，避免忘记保存
        try:
            core.save_cfg(self.base, cfg)
        except Exception:
            pass
        self.stop_event = threading.Event()
        self.worker = threading.Thread(
            target=core.run_watch, args=(cfg, self.header_template, self.stop_event),
            daemon=True)
        self.worker.start()
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.lbl_state.config(text="● 监控中", foreground="#16a34a")

    def _stop(self):
        if self.stop_event:
            self.stop_event.set()
        self.btn_stop.config(state="disabled")
        self.lbl_state.config(text="● 正在停止…", foreground="#d97706")
        self.root.after(300, self._check_stopped)

    def _check_stopped(self):
        if self.worker and self.worker.is_alive():
            self.root.after(300, self._check_stopped)
        else:
            self.btn_start.config(state="normal")
            self.lbl_state.config(text="● 未运行", foreground="#888")

    def _once(self):
        cfg = self._collect_cfg()
        if not os.path.isdir(cfg["watch_dir"]):
            messagebox.showerror("目录无效", "监控目录不存在:\n%s" % cfg["watch_dir"])
            return
        threading.Thread(
            target=core.run_watch, args=(cfg, self.header_template),
            kwargs={"once": True}, daemon=True).start()

    def _test_master(self):
        ok, msg = core.test_master_write(self.v_master.get())
        logging.info("总表写入测试: %s — %s", "通过" if ok else "失败", msg.replace("\n", " "))
        (messagebox.showinfo if ok else messagebox.showerror)(
            "总表写入测试" + ("（通过）" if ok else "（失败）"), msg)

    def _open_log(self):
        p = os.path.join(self.base, "xml2csv.log")
        try:
            if sys.platform.startswith("win"):
                os.startfile(p)  # type: ignore[attr-defined]
            else:
                logging.info("日志文件: %s", p)
        except Exception as e:
            messagebox.showinfo("日志位置", "%s\n(%s)" % (p, e))

    # ---------------- 日志桥接 ----------------
    def _setup_logging(self):
        root = logging.getLogger()
        root.setLevel(logging.INFO)
        for h in list(root.handlers):
            root.removeHandler(h)
        fmt = logging.Formatter("%(asctime)s  %(levelname)s  %(message)s", "%H:%M:%S")
        th = TextHandler(self.log_q)
        th.setFormatter(fmt)
        root.addHandler(th)
        try:
            fh = logging.FileHandler(os.path.join(self.base, "xml2csv.log"), encoding="utf-8")
            fh.setFormatter(logging.Formatter("%(asctime)s  %(levelname)s  %(message)s"))
            root.addHandler(fh)
        except Exception:
            pass

    def _drain_log(self):
        try:
            while True:
                line = self.log_q.get_nowait()
                self.txt.configure(state="normal")
                self.txt.insert("end", line + "\n")
                self.txt.see("end")
                self.txt.configure(state="disabled")
        except queue.Empty:
            pass
        self.root.after(200, self._drain_log)

    def _on_close(self):
        if self.stop_event:
            self.stop_event.set()
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except Exception:
        pass
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
