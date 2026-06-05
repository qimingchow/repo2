# XML → CSV 自动转换 + 局域网总表汇总（图形界面版）

机台输出的 `.XML` 自动转换为 `WEI MIN` 格式的 `.CSV`，并把该片晶圆的汇总统计
追加到局域网主机上的总表。带图形界面，纯 Python 标准库，无第三方依赖。

> 转换规律已用真实样本逐字节核对：单片 CSV 内容与总表汇总行均与原文件**完全一致**。

---

## 一、用 GitHub Actions 打包出 Windows exe（Mac 终端操作）

> 前提：Mac 已装 `git`。下面 `<你的用户名>`/`<仓库名>` 换成你自己的。

```bash
cd ~/Downloads/repo                 # 进入解压后的目录(按实际改)
git init
git add .
git commit -m "图形界面版：XML转CSV + 总表汇总"
git branch -M main
```

在 github.com 新建一个空仓库（**不要**勾 Add README），然后：
```bash
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git push -u origin main
```
> 推送要登录时，密码处填 Personal Access Token
> （Settings → Developer settings → Personal access tokens 生成）。

**出包（两种任选）**
- 手动：仓库网页 **Actions** → 选 `build-windows-exe` → **Run workflow**
  （可填 Python 版本）→ 跑完在底部 **Artifacts** 下载 `xml2csv-windows`。
- 发版：
  ```bash
  git tag v1.0
  git push origin v1.0
  ```
  完成后 **Releases** 页生成发布，附带 `xml2csv-windows.zip`
  （exe + 配置 + 说明 + 示例，全部打包）。

**以后更新再发版**
```bash
git add . && git commit -m "改了什么" && git push
git tag v1.1 && git push origin v1.1
```
> 也可在任意一台有 Python 的 Windows 上双击 `build.bat` 本地打包。

---

## 二、机台电脑上使用（双击即弹窗）

1. 把发布包里的 `xml2csv.exe`（带图标）放到某目录，**双击**打开图形界面。
2. 在窗口里填写/选择：
   - **文件名前缀**：默认 `DL`，可改。
   - **监控目录**：机台输出 XML 的文件夹（如 `D:\file`）。
   - **输出目录**：CSV 输出位置，留空＝同监控目录。
   - **总表路径**：局域网总表，支持
     `\\192.168.1.10\share\FullBinReport-2026-5-S020.CSV` 或映射盘 `Z:\...`。
3. 点 **测试总表写入** 先确认网络共享可写（强烈建议先点一次）。
4. 点 **▶ 开始监控**。之后丢进新 XML 会自动转换并写总表，日志实时显示在下方。
5. 点 **保存配置** 可把当前设置写入 `config.ini`（点“开始监控”时也会自动存）。

> 头部固定字段（ScanNum、TesterNumber、CommPort、MaximumBin 等）仍在
> `header_template.csv` 里改。`sample/` 附了一个示例 XML 可用于测试。

开机自启：把 `xml2csv.exe` 的快捷方式放进 `shell:startup` 即可。

---

## 三、输出文件名规则 + 文件内字段

**磁盘文件名** = `前缀 + MachineNumber + Bin三位 + 时间(yyMMddHHmm)`
例：`DL` + `S020` + `001` + `2605281314` → **`DLS0200012605281314.CSV`**
- `MachineNumber` 取自 XML
- `Bin三位` 取 XML 文件名中段（如 `..._001_...` 的 `001`），无则用 `<BinNumber>` 补0到3位
- 时间取 `<OutputTime>` 到分钟（yy MM dd HH mm）

**CSV 文件内部字段**（本版已按要求调整）：
- `FileName` 字段 = 转换后的 CSV 文件名（如 `DLS0200012605281314.CSV`）
- `SampleLevel` 字段 = 原始 FileName 值（`<BinBarcode>.csv`，如 `15CBL0520013.csv`）

> 若希望 FileName 用小写 `.csv` 或去掉扩展名，告诉我即可调整。

---

## 四、转换规律

**单片数据区**：XML 内每条 `序号=f0,…,f19` 映射为 CSV 一行（55 列）：
`TEST`=行序号，`BIN/POLAR`=f4，`VF1`=f7，`VF3`=f6，`IR`=f9，`LOP1`=f11，
`WLP1`=f13，`WLD1`=f12，`HW1`=f8，`PosX`=f0，`PosY`=f1，其余列留空。数值原样照搬。

**总表汇总行**：前 7 列取自 XML（Barcode/Machine/Bin/OP/Lot/Day/Qty），
其后每个测项（VF1…WLP1）输出该片所有 die 的 min/avg/max/std，
四舍五入 2 位小数并去尾零；未测项输出 `0,0,0,0`。

---

## 五、总表写不进去？排查

本版对总表写入做了**强化与自检**：
- 日志会打印 **实际绝对路径**（`实际绝对路径=...`），用于发现“写到了别处”（相对路径/映射盘/占位符没改）。
- 写入后强制 `flush + fsync` 刷到主机，并**读回末行核对**；只有确认写进去才显示
  `✔ 已写入并校验成功：…（文件 X→Y 字节，末行已确认）`。若读回不一致会报
  `✘ 写入未报错但读回校验失败`——说明写到了错误位置或被改动。
- 因此“显示成功但其实没写”的情况已不会再误报。

若界面显示 `✔ 已写入并校验成功` 但主机上仍看不到：多半是主机的 **Excel 开着该文件、看的是旧的缓存视图**——关掉再重开即可；日志里的绝对路径与“X→Y 字节”已证明数据写进去了。

仍失败时按顺序检查：
1. 点界面 **测试总表写入**，看弹窗里的“实际写入位置(绝对路径)”和具体错误。
2. 在机台资源管理器里能否直接打开/写入该共享路径？（权限/账号）
3. 路径写成 `\\IP\共享名\文件.csv` 形式；映射盘需对“双击运行的用户”可见。
4. 看 `xml2csv.log` 或界面日志的报错行。

并发：多台机台可写同一总表，程序用 `.lock` 互斥并对占用自动重试；
陈旧锁(上次异常退出残留)会自动清除；`skip_if_duplicate` 防止同一条码重复追加；
`create_if_missing` 会在总表不存在时建表。

---

## 六、文件清单

| 文件 | 说明 |
|---|---|
| `gui.py` | 图形界面入口（打包成 exe 的就是它） |
| `xml2csv.py` | 核心转换/监控逻辑（也可 `python xml2csv.py --once` 命令行用） |
| `.github/workflows/build.yml` | GitHub Actions 打包工作流 |
| `app.ico` | exe 图标 |
| `build.bat` | 本地一键打包（可选） |
| `config.ini` | 配置示例 |
| `header_template.csv` | CSV 头部模板 |
| `sample/` | 示例 XML |
| `使用说明.md` | 中文使用说明 |
