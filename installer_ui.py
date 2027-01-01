"""Windows double-click installer. All changes go through install.py."""
import os
from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, ttk

from install import AGENTS, ROOT


def main():
    window = tk.Tk()
    window.title("Blender 建模系统")
    window.minsize(690, 500)
    panel = ttk.Frame(window, padding=20)
    panel.pack(fill="both", expand=True)
    panel.columnconfigure(1, weight=1)
    panel.rowconfigure(8, weight=1)
    ttk.Label(panel, text="Blender 建模系统", font=("", 17, "bold")).grid(row=0, column=0, columnspan=3, sticky="w")
    ttk.Label(panel, text="全量安装 97 个技能和配套资料，按任务读取。更新时保留本地修改并报告冲突。").grid(
        row=1, column=0, columnspan=3, sticky="w", pady=(5, 15))
    labels = dict(zip(AGENTS, ["Codex", "Claude Code", "DeepSeek Harness (DSH)", "WorkBuddy"]))
    labels.update(auto="自动检测已有客户端", all="全部四个客户端")
    choice = tk.StringVar(value=labels["auto"])
    project, backup, blender = tk.StringVar(), tk.StringVar(), tk.StringVar()
    bridge = tk.BooleanVar()
    ttk.Label(panel, text="安装目标").grid(row=2, column=0, sticky="w")
    ttk.Combobox(panel, values=list(labels.values()), textvariable=choice, state="readonly").grid(
        row=2, column=1, sticky="ew", padx=10, pady=4)

    def pick(var, dialog):
        selected = dialog()
        if selected:
            var.set(selected)

    for row, label, var, dialog in [(3, "项目（可留空）", project, filedialog.askdirectory),
                                    (4, "Blender（可选）", blender, filedialog.askopenfilename),
                                    (5, "回滚备份编号", backup, None)]:
        ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w")
        ttk.Entry(panel, textvariable=var).grid(row=row, column=1, sticky="ew", padx=10, pady=4)
        if dialog:
            ttk.Button(panel, text="选择…", command=lambda v=var, d=dialog: pick(v, d)).grid(row=row, column=2)
    base = Path(os.environ.get("CODEX_HOME") or Path.home()/".codex")/"blender-local"
    if (base/"server.py").is_file():
        ttk.Checkbutton(panel, text="复用已信任的 Codex blender-local 桥接（只读查询）", variable=bridge).grid(
            row=6, column=0, columnspan=3, sticky="w", pady=6)
    actions = ttk.Frame(panel)
    actions.grid(row=7, column=0, columnspan=3, sticky="w", pady=10)
    log = tk.Text(panel, wrap="word", width=80, height=14, padx=10, pady=8)
    log.grid(row=8, column=0, columnspan=3, sticky="nsew")
    log.insert("end", "项目留空即可。Codex 用户级规则自动追加，项目规则请从 README 复制。\n"
               "自动检测依据客户端目录或命令。可先预览目标。回滚时使用原安装目标、项目和备份编号。")

    def execute(mode):
        agent = next(k for k, label in labels.items() if label == choice.get())
        cmd = [sys.executable, "-X", "utf8", str(ROOT/"install.py"), "--agent", agent]
        if project.get().strip():
            cmd += ["--project", project.get().strip()]
        if mode == "--rollback":
            cmd += [mode, backup.get().strip()]
        else:
            if mode:
                cmd.append(mode)
            if blender.get().strip():
                cmd += ["--blender", blender.get().strip()]
            if bridge.get():
                cmd.append("--use-codex-bridge")
        log.delete("1.0", "end")
        log.insert("end", "正在处理…")
        window.update_idletasks()
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                encoding="utf8", errors="replace")
        log.delete("1.0", "end")
        if result.returncode:
            status = "检查未通过或操作失败，请核对下方差异。"
        else:
            status = {"--dry-run": "预览完成，没有写入。", "--check": "安装文件一致。",
                      "--rollback": "已回滚。", "": "安装完成，请开启新会话。"}[mode]
        log.insert("end", status + "\n" + result.stdout)
        for line in result.stdout.splitlines():
            if line.startswith("Backup ID: ") and not result.returncode:
                backup.set(line.split()[-1])

    for label, flag in [("预览", "--dry-run"), ("安装 / 更新", ""), ("检查文件", "--check"), ("回滚", "--rollback")]:
        ttk.Button(actions, text=label, command=lambda f=flag: execute(f)).pack(side="left", padx=(0, 8))
    window.mainloop()


if __name__ == "__main__":
    main()
