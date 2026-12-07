# Handright Studio

**高性能中文手写模拟工作台** —— 基于 [Gsllchb/Handright](https://github.com/Gsllchb/Handright) 深度重构，内置 **Rust (`PyO3 + Rayon`) 原生像素内核**、国标 400 字作文稿纸与信纸、10 款高仿手写字体、双模式拟真涂改系统，以及开箱即用的 Web / macOS 桌面工作台。

[![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD--3--Clause-blue.svg)](LICENSE.txt)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Rust Kernel](https://img.shields.io/badge/Rust%20Kernel-PyO3%20%2B%20Rayon-orange.svg)](rust_kernel/)

---

## 核心特性

1. **Rust 原生像素内核（`handright_native`）**
   - 保留 Python 排版与 FreeType 字形光栅化灵活性，仅将像素级热点循环（4 连通笔画提取、中心旋转仿射扰动、位图写回）下沉至 Rust，通过 Pillow 1-bit `paste` 零损耗合成。
   - 支持 GIL 释放与 **Rayon 多核并发**，无原生扩展时自动降级回纯 Python 内核（支持 `HANDRIGHT_DISABLE_NATIVE=1` 切换对比）。
2. **国标作文纸 & 复古信纸**
   - 内置 **绿格 / 红格 400 字作文纸**（`20×20` 精准一字一格居中对齐，含 `100/200/300/400字` 刻度）、**复古米黄横线信笺**、**经典红星红线信纸**、**简约方格纸** 等 10 种底纸预设，切换纸张自动联动推荐字号、行距、字距与边距。
3. **10 款精挑免费可商用手写字体**
   - 内置悠哉自然手写体、寒蝉手拙体、霞鹜文楷 GB、小赖手写体、清松手写体 1 号、演示夏行楷、杨任东竹石体、沐瑶随心/软笔手写体、伯乐国槐手写体等（详见 [字体授权说明](assets/fonts/NOTICE.md)），并支持上传自定义 `.ttf` / `.otf`。
4. **双模式拟真手写涂改系统**
   - **自动随机错字**：可调频率（`0.5% ~ 10%`），在正确字前模拟“抢写后续字 / 250+ 形近同音错字 / 写歪重写”，正文不丢失。
   - **手动精准标记**：支持 `~~错字~~` 语法或编辑器一键标记，提供 `mixed`（自然混合）、`slash`（斜划）、`scribble`（乱线涂抹）、`strikethrough`（双横线）、`whiteout`（修正带/涂改液）5 种 2× 超采样抗锯齿样式。
5. **现代工作台与多格式导出**
   - FastAPI + 单文件前端工作台（`run_web.py` / `run_desktop.py`），支持实时预览、固定随机种子复现，以及 **PDF / PNG ZIP / Word (.docx)** 导出。

---

## 效果展示

| 绿格 400 字作文纸 + 自动/手动混合涂改 | 复古米黄信笺 + 手写微抖 | 10 款内置高仿手写字体 |
| :---: | :---: | :---: |
| ![绿格作文纸涂改效果](docs/images/demo_composition_smudge.png) | ![复古信笺效果](docs/images/demo_letter_vintage.png) | ![10款手写字体展示](docs/images/demo_fonts.png) |

---

## 性能实测（Apple Silicon M5）

测试条件：`composition_green`（`1654×2339` 高清底纸）+ 悠哉自然手写体 + 混合涂改开启。

| 测试规模 | 内核实现 | `_draft` 排版 | `_Renderer` 像素内核 | 端到端全管线 | 内核加速比 |
| --- | --- | --- | --- | --- | --- |
| **2 页 / 492 字** | 纯 Python | `32.62 ms` | `354.91 ms` | `440.29 ms` | 1× |
| **2 页 / 492 字** | **Rust (`handright_native`)** | `31.23 ms` | **`12.77 ms`** | **`55.72 ms`** | **27.8×** |
| **5 页 / 1,968 字** | 纯 Python | `117.29 ms` | `1407.56 ms` | `1630.25 ms` | 1× |
| **5 页 / 1,968 字** | **Rust (`handright_native` + Rayon)** | `114.54 ms` | **`28.88 ms`** | **`187.95 ms`** | **48.7×** |

---

## 快速开始

### 0. 直接下载预编译桌面版（Windows / macOS，推荐普通用户）

前往 [GitHub Releases](https://github.com/AttaTani/Handright-Studio/releases) 下载对应系统的安装包（均已内置 **Rust 原生像素内核** 与 10 款手写字体，开箱即用）：

- **Windows 10/11 (x64)**：
  - `Handright-Studio-Setup-x64.exe`（标准向导安装版，自动创建快捷方式与卸载项）
  - `Handright-Studio-Windows-x64-portable.zip`（免安装绿色便携版，解压后双击 `Handright Studio.exe` 即用）
  - *首次运行提示*：因未购买商业代码签名证书，若 Windows SmartScreen 弹出安全拦截，点击 **「更多信息」→「仍要运行」** 即可。
- **macOS (Apple Silicon / arm64)**：
  - `Handright-Studio-macOS-arm64.zip`（解压后把 `Handright Studio.app` 拖入「应用程序」）
  - *首次运行提示*：若提示“无法验证开发者”，右键点击应用选「打开」，或在终端执行 `xattr -dr com.apple.quarantine "/Applications/Handright Studio.app"`。

### 1. 从源码启动 Web / 桌面工作台

```bash
git clone https://github.com/AttaTani/Handright-Studio.git
cd Handright-Studio

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-web.txt

# 启动 Web 版工作台（默认 http://127.0.0.1:8000）
python run_web.py
```

桌面端（pywebview）安装 `pip install -r requirements-desktop.txt` 后运行 `python run_desktop.py`。

### 2. 编译 Rust 原生加速内核（可选，强烈推荐）

需本机已安装 Rust 工具链（`rustc` / `cargo`）：

```bash
pip install maturin
cd rust_kernel
maturin develop --release
```

编译完成后，`handright` 会自动探测并启用 `handright_native`；若未编译则无缝回退到纯 Python 内核。

### 3. 作为 Python 库调用

```python
from PIL import Image, ImageFont
from handright import Template, handwrite
from handright._core import handwrite_with_boxes, is_native_kernel_enabled

print("Native Rust kernel:", is_native_kernel_enabled())

template = Template(
    background=Image.new(mode="RGB", size=(1200, 1600), color="white"),
    font=ImageFont.truetype("assets/fonts/yozai_regular.ttf", size=48),
    line_spacing=72,
    fill=(28, 32, 42),
)
for page in handwrite("春风吹过江南古镇，青石板路上泛着微光。", template, seed=42):
    page.save("output.png")
```

### 4. 运行测试

```bash
# Rust 核心单元测试
cd rust_kernel && cargo test --release && cd ..

# Python 全量测试（44 项，含像素一致性、Rayon 并发、涂改与 API 端到端测试）
pytest tests/ handright/tests/ -v
```

---

## 致谢与协议

- 本项目核心算法与初始架构基于 [Gsllchb/Handright](https://github.com/Gsllchb/Handright)，遵循原仓库 **BSD-3-Clause** 开源协议（见 [LICENSE.txt](LICENSE.txt)）。
- 内置字体均来自开源或免费可商用发布，详细署名与协议见 [assets/fonts/NOTICE.md](assets/fonts/NOTICE.md)。
