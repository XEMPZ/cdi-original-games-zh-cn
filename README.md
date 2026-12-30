# CD-i 原版四作简体中文汉化（实验版）

原始 Philips CD-i 游戏的简体中文研究合集，保留原声、尽量完整处理原生画面文字、过场与游戏内人声字幕，并尽可能保持原机 1× 光驱的读取节奏。与同账户的 PC 移植/复刻合集是独立项目。

**2026-12-30 v3 统一字幕实验发行（最新版）。** 四作均通过原盘直接差分回解与实测；三款修订版经 MiSTer FPGA 短测。仍不代表完整自然通关、原厂 Philips CD-i 实体光驱兼容性认证或全人声人工听校。ZA 15条难辨外语（去重13段）和10个低置信入口仍未可靠完整翻译。

## 游戏及发布版本

| 作品 | 最新版本 | 主要特点 |
|---|---|---|
| Hotel Mario | r12_uniform12_full | 12px Fusion Pixel 固定384×40字幕框，1347/1347帧完整，9紧槽有限原画补偿最大约0.32s，原音与读盘时序保持 |
| Link: The Faces of Evil | r9fixed | 同款固定384×30字幕框，双语地名；与 Wand 合计8798帧均符合原槽容量 |
| Zelda: The Wand of Gamelon | r9fixed | 同上，保留双语地图和两张时间卡 |
| Zelda's Adventure | edge39-repaint | 商人闪烁和清除修复，430入口、885字幕事件验证；保留已知语义局限 |

[本轮完整说明与技术报告](docs/v3/README-v3.md) · [四作当前镜像清单](images-v3.json) · [独立扇区与直补审核](docs/v3/independent-audit.json) · [MiSTer 短测](docs/v3/mister-short-test.md) · [当前补丁元数据](patches/v3/)

## 下载与安装

从本仓库 [Releases](https://github.com/XEMPZ/cdi-original-games-zh-cn/releases/tag/v3-experimental-uniform-r12-r9fixed-edge39) 下载需要的 ZIP。每作 ZIP 内含从**对应原盘直接应用**的 xdelta3 差分、CUE 模板、原盘/目标/补丁 SHA-256 和便携应用脚本；不要求任何历史中文中间版本，不包含完整原盘或 BIOS。

1. 自备与 `patch.json` 中 source SHA-256 完全匹配的合法原盘 BIN，必须是原始2352字节扇区的单轨镜像。
2. 解压补丁 ZIP，安装 Python 3.10+ 及 PATH 中的 xdelta3，运行 `python apply_patch.py "original.bin" "新目录"`。只校验可加 `--verify`，脚本不会覆盖已有目录。
3. 使用生成的 CUE 启动 MAME 等相应 CD-i 模拟器，另行提供合法 BIOS。原声保留；不要启用快速读盘以替代1×验收。
4. 对照 [`images-v3.json`](images-v3.json) 及发行资产中的 `SHA256SUMS.txt`。不要仅凭文件名确定游戏版本。

## 复核与研究

本轮的直接镜像与扇区复核可使用 `python tools/verify_v3.py --game hotel --original original.bin --patched patched.bin`（`--game` 可替换为 `link`、`wand`、`za`；需 NumPy）。`images.json`、原 `public_cdi.py` 帧槽校验以及旧技术台账保留为 v1 研究的可复现证据，不能把原历史帧槽表直接当作新版表。历史发布详见 [v1 一致性研究](https://github.com/XEMPZ/cdi-original-games-zh-cn/releases/tag/v1-experimental-r9-r6clean-edge38)。


- [前三作技术路线、验收与局限](docs/TECHNICAL.md)：RL7固定槽、1×读取约束、音频原样保留。
- [前三作数据字典](docs/DATA.md)；[Hotel攻略](guides/hotel.html)、[FOE攻略](guides/link.html)、[WOG攻略](guides/wand.html)。
- [ZA edge38历史研究及技术增补](za/README_ZA.md)、[完整攻略](za/guides/zeldas-adventure.html)，含原生时钟、DYUV/CLUT、语音入口与覆盖证据、复建工具和已知语义限制。
- `research/`、`tools/` 与有限技术示例 `evidence/` 为研究台账及公开核验工具，不含完整对白、原声或完整游戏。原声标记扇区四作合计279025，逐字节无变化；改动扇区 EDC/ECC 独立验证。

实验发行欢迎基于合法原盘和可复现证据继续校订。尤其希望有人能协助ZA剩余外语，而非用生成内容填补音频。原版四作视频由作者单独在本地保存用于发布，本仓库不附整段原游戏音视频。

## 结项追加归档

[最终工程中间产物及方法留档](research/final-archive-20261230/README.md)保留四作最后修订的构建与验收算法、有限数值证明、离线斯语识别方法和五分钟录制工具。2026-12-30作者实际MiSTer运行测试确认四作通过短测，未承诺隐藏路径或未解外语全覆盖。

## 许可

[MITNC-1.0](LICENSE) 仅适用于本项目自有研究代码、原创技术资料与可授权贡献。它不是 OSI 标准 MIT 许可证；不改变任何第三方游戏、BIOS、字体、工具或商标的权利和上游条款。参见 [许可范围](LICENSE-SCOPE.md) 和 [上游参考](third_party/NOTICE.md)。



