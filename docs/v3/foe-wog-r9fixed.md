# FOE/WOG r9fixed — 固定一致字幕样式最终交接

> 开发交接记录，以下技术文件名为实验记录索引，未附完整原画或媒体。随后完成 MiSTer FPGA 短测，见 `mister-short-test.md`；不代表原厂 CD-i 全通关认证。正式包重新编码直接 xdelta，与开发差分文件 SHA 可不同，但目标 BIN 一致。

用户要求与ZA同款细像素字体，且无论长句短句黑框形式必须完全一致，不能按个别最紧容量帧放大。此前r8fusion是自适应黑框方案，**不作最终发布**。

## 固定形态
- 两作全部动画字幕使用fusion-pixel-12px-monospaced-zh_hans.ttf 原生12px、ZA同阈值>100、相同字形笔画。
- 每个有字幕的原动画帧固定黑色条带 x=0..383、y=202..231（384×30，距原生240行画面底8px）；字体居中，所有314条均单行，不缩字，不改变字幕语义或起止时间。没有字幕的原始画面不新加黑条。
- 全量8798帧（Link4543/Wand4255）固定同样矩形和底色，逐帧解码固定框内仅统一黑背景和新细字，框外原图逐像素不变；确实会比自适应24/18px小框覆盖更多原画，是用户明确要求一致性下的取舍。
- 先筛247个矩形试算，然后额外3834个精细组合（中心对称偶数宽344–384，逐1px高/位置，考虑仅原槽剩余空间）没有可行更薄、更窄的统一框。最终最薄通过候选384×30；最紧Link LSN168067 仅7字节余量、Wand LSN186773 仅16字节余量。所有8798帧只重编码对应固定条带的行，无个别帧扩大或缩字。fixed_rect_feasibility.json、fixed_rect_fine.json、*_build.json记录。
- 原版两卡和双语地图保持：114/114地图资源覆盖扇区、WOG308时间卡覆盖扇区全部与前版相同。原游戏内帮助语音字幕原本已采用fusion12、独立UI渲染路径，保持原样。

## 冻结候选及补丁
- link_r9fixed.cue / BIN SHA256 5ef6e35f50612caca290924fe464e035159c6ed82055d3075a8f86f1280b2cba，基线r7style。
- wand_r9fixed.cue / BIN SHA256 be4b4324fe145d3f6048a0ae0688f3567fdaebd6a0ceb86777413b1f5f7a9634，基线r7a。
- patches/{link,wand}/apply.xdelta 和 undo.xdelta 直接原盘正反全SHA回解均通过（不依赖前版）。
- Link apply SHA d5f243fa2ca1f86349bbb9421ad3849df39671e0ebfb856e651881d5eb385874；Wand apply SHA d1608d3d995480812de83ca6f38e59191487e897d1159d6fa73f73884469adbd。
- 独立原盘全变动扇区EDC/ECC无故障；113194原音频完整扇区、全部24B头、物理槽和扇区数原样。本次更改仅原动画Form1固定槽。

## 真实动态证明
- MAME0.289自然冷启Link165s / Wand175s，1×99.94%/100%，EXIT=0。两作完整开场字幕15/15、19/19。
- 真实原引擎调试入口Link cs57 12/12、Wand cs30 5/5，1×99.74/99.99%。51/51条实际CDIC原盘读取地址命中，全部11,520原生像素固定黑带与字形完整比对1.0，不 merely 比字。实际短句/长句黑框完全同形。同场图 selected_fixed_contact.png、全部代表 actual_fixed_band_contact.png。
- WOG两时间卡自然播放实际截屏f5840和f6860与r7a完全逐像素一致。timecard_regression.json。
- dynamic_full_band_qa.json 详细实际证据及qa_intro/qa_selected日志；未重新测试MiSTer/原CD-i真实硬件，也不宣称全关自然通关。
- 源码位于父目录 fixed_feasibility.py / fixed_rect_fine.py / build_fixed.py / audit_fixed.py / qa_fixed.py / qa_selected_fixed.py / measure_fixed.py, 依赖前版build_fusion/原盘台账和RL7 C解码、用户本地已有字体。未改正式发布文件，未推送或重录影片。
