# CD-i 原版四作简体中文汉化（实验版）

原始 Philips CD-i 游戏的简体中文研究合集，保留原声、尽量完整处理原生画面文字、过场与游戏内人声字幕，并尽可能保持原机 1× 光驱的读取节奏。与同账户的 PC 移植/复刻合集是独立项目。

**2026-12-30 实验发行。** 四作均通过实际 MAME CD-i 测试与原盘差分回解；不代表完整自然通关、物理 CD-i 实机兼容性认证或所有人声均经人工逐句听校。《塞尔达大冒险》仍有15条难辨外语（去重13段），部分仅有可信词义/其余标注待译，用户确认以实验版公开。后续贡献者可按研究资料继续校订，不以猜测填充译文。

## 游戏及发布版本

| 作品 | 最终版本 | 主要特点 |
|---|---|---|
| Hotel Mario | r9 | 已确认63个可达语义ID、1343/1347帧槽有字幕；3个瞬时短空隙如实保留 |
| Link: The Faces of Evil | r6clean | 149动画句及游戏帮助语音，实际1×触发检查 |
| Zelda: The Wand of Gamelon | r6clean | 165动画句及游戏帮助语音，实际1×触发检查 |
| Zelda's Adventure | edge38 | 430原生语音入口核查、885字幕事件实显、55教程及14序章动态字幕；另有15外语难句待校 |

## 下载与安装

从本仓库 [Releases](https://github.com/XEMPZ/cdi-original-games-zh-cn/releases/tag/v1-experimental-r9-r6clean-edge38) 下载需要的 ZIP。每作 ZIP 内含从**对应原盘直接应用**的 xdelta3 差分、CUE 模板、原盘/目标/补丁 SHA-256 和便携应用脚本；不要求任何历史中文中间版本，不包含完整原盘或 BIOS。

1. 自备与 `patch.json` 中 source SHA-256 完全匹配的合法原盘 BIN，必须是原始2352字节扇区的单轨镜像。
2. 解压补丁 ZIP，安装 Python 3.10+ 及 PATH 中的 xdelta3，运行 `python apply_patch.py "original.bin" "新目录"`。只校验可加 `--verify`，脚本不会覆盖已有目录。
3. 使用生成的 CUE 启动 MAME 等相应 CD-i 模拟器，另行提供合法 BIOS。原声保留；不要启用快速读盘以替代1×验收。
4. 对照 [`images.json`](images.json) 及发行资产中的 `SHA256SUMS.txt`。不要仅凭文件名确定游戏版本。

## 复核与研究

- [前三作技术路线、验收与局限](docs/TECHNICAL.md)：RL7固定槽、1×读取约束、音频原样保留。
- [前三作数据字典](docs/DATA.md)；[Hotel攻略](guides/hotel.html)、[FOE攻略](guides/link.html)、[WOG攻略](guides/wand.html)。
- [ZA实验版技术增补](za/README_ZA.md)、[完整攻略](za/guides/zeldas-adventure.html)，含原生时钟、DYUV/CLUT、语音入口与覆盖证据、复建工具和已知语义限制。
- `research/`、`tools/` 与有限技术示例 `evidence/` 为研究台账及公开核验工具，不含完整对白、原声或完整游戏。原声标记扇区四作合计279025，逐字节无变化；改动扇区 EDC/ECC 独立验证。

实验发行欢迎基于合法原盘和可复现证据继续校订。尤其希望有人能协助ZA剩余外语，而非用生成内容填补音频。原版四作视频由作者单独在本地保存用于发布，本仓库不附整段原游戏音视频。

## 许可

[MITNC-1.0](LICENSE) 仅适用于本项目自有研究代码、原创技术资料与可授权贡献。它不是 OSI 标准 MIT 许可证；不改变任何第三方游戏、BIOS、字体、工具或商标的权利和上游条款。参见 [许可范围](LICENSE-SCOPE.md) 和 [上游参考](third_party/NOTICE.md)。



