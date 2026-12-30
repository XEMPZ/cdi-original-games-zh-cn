# 技术路线与验收

## 1. 原生 CD-i 约束

CD-i 原盘采用 2352 字节原始扇区，Mode2 Form1（2048字节数据、EDC/ECC）与 Form2（2324字节数据、EDC）混合。在 1× 驱动中扇区顺序、实时声道与数据交错是共同约束，并非只看影片平均码率。流程先索引原盘文件 extent、记录 EOR、XA coding information、声道/LSN，再从已有中文基线解析逐帧 RL7 与实时画面。保留所有原始音频扇区（整扇区逐字节），每个修改的画面槽仍在原来的扇区集合与原容量内。对发生变化的 Mode2 扇区重算并独立核验 EDC/ECC 。任何无法在槽内无损回填的修改不默默扩容。

```mermaid
flowchart TD
 A[合法原盘及SHA] --> B[文件extent和XA/EOR全量索引]
 B --> C[语义台账与音效/音乐/重复分类]
 B --> D[RL7帧槽几何及容量]
 C --> E[原生字幕或原生提示表]
 D --> E
 E --> F[逐槽重编码及扇区校验]
 F --> G[1倍速MAME自然及调试验证]
 G --> H[直接xdelta补丁与镜像哈希]
```

音频 EOR 是记录边界而非一句台词。应把原盘全集、语音句段、音频事件和实际可达性分开统计。完整歌词、原始对白、音频、ASR文本均不纳入公开研究资料。

## 2. Hotel Mario

r9 的最终策略为原画面 RL7 帧槽内字幕。通常把原色彩/像素尽可能完整保留，并仅替换必要扫描线，编码后必须回到原容量。特别紧张的 H8 开场片段采用小范围颜色近似，恢复 16px 字号和安全位置；三帧的简化区域在视觉限制内，未改变音频槽。1343/1347 个目标字幕帧回填完整（99.703%）；4帧有三个短间隙（约0.093、0.187、0.080秒）。宁可留下已披露的短间隙，亦不允许越扇区。

- 63/63 已确认可达语义 ID 安装（74 条拆分字幕含 71 条全覆盖、3 条部分覆盖）。
- EOR 136组，原始音频 81703 扇区未修改。85 个关卡/舞台 AFX bank，共 1360 个槽，42 个唯一非空载荷；96/96 运行时采样回读吻合。AFX 源头通过 OS-9 .map 模块的 stage 表定位：表项起始 0x50 + ((stage-1)*8+5)*12，channel 15；累计长度表 16×4 字节大端。短 AFX 的机器分类没有可稳定辨认的新增句子，不等于人工逐个听证。
- H1.6、H3.5 彩蛋调试入口使用原生游戏路径，1× 出现中文字幕，非普通自然路线。
- H1/H4/H5/H8 1× 运行回归；H8.15 完整 ending 证据来自 r2（沿用该段字幕的数据），317 秒模拟输出约97.76%实时，r9 本次实际 H56 显示验证，H8 CDIC 序列与前一稳定版一致。五条未布入的 L8 源话语在现有正常路径控制流未见触发；不得称已证明不存在全部隐藏路径。
- 直接原盘至最终镜像有2860改扇区、其中3个24B扇区头沿袭前期 UI 汉化基线；字幕阶段保持基线头不变。零音频修改、零 EDC/ECC 失败。

查看 HotelMario 的 `subtitle_coverage.csv`、`frame_slots.csv`、`afx_exact_85banks.json`、`afx_runtime_exact_compare_loaded.json`、`eegg_reachability.json`、`runtime_summary.json` 和 `direct_original_audit.json`。

## 3. Faces of Evil 与 Wand of Gamelon

同引擎处理：逐 cutscene 分析动画/声道，对 RL7 帧按 EOR 和原始帧时长匹配中文短句。每个字幕画面帧完全受原容量限制，所有读回样本精确匹配预期 SHA，尾段少数短槽通过缩窄区域与正确末帧数解决。帮助语音不是动画的一部分，使用游戏已有原生文字渲染和可用模块位置植入语音字幕，三套字体的数据同步，与屏幕实际 caption 匹配；无需模拟器 overlay。

- 原盘 EOR 共365组（181+184）；动画音频106组逐原生引擎触发审查，FOE149+WOG165=314条动画字幕。每条至少一张实际运行帧模板匹配。帧槽校验4543+4255条无失败。最短字幕可见约0.693秒；最低相对时间覆盖约0.906/0.931，最高字速约6.91/7.43字/秒。
- 每作27个帮助语音索引；后期 clip25/26 新增字幕以原生队列触发后正常继续。原始 voice3/4/5/6 等常规提示 1× 验证。帮助表包含159/162个唯一字形。
- FOE/WOG 自然开场各100秒，1× 约99.89%/99.74%，CDIC记录3851/4101条。FOE正常开场第54组15条字幕全出现；WOG第51组19条字幕全出现。FOE 600帧、WOG 750帧与对应已知正常参考窗口像素连续一致，非静帧合成。
- 正常操控走到 NPC / 商店的实际语音（FOE例 cs8；WOG例 cs3 金钱不足）各2条字幕，正常退出返回玩法。调试直接调用用于批量覆盖其他动画入口，明确不等于自然故事路线全部通关。
- 两个 CI04 无既有对白 EOR（FOE cs52、WOG cs60）本地语音识别无词；YAMNet 音乐事件置信度 .992/.988，语音最高 .004/.012；场景过渡截图支持音乐而非普通对白判断。短 SFX、音乐尾部及重复资源仍无逐条人工听证。不能因此宣称全部人声100%人工识别。
- FOE 8677、WOG 8267 改扇区，原始 24B 头全部原样，113194 音频扇区原样，EDC/ECC 无失败。

查看 Link-Faces-of-Evil / Wand-of-Gamelon 下的 `source_group_index.json`、`source_dialogue_index.csv`、`audio_event_* `、`runtime_subtitle_qa.csv`、`natural_intro_qa.json`、`natural_npc_dialogue_qa.json`、`native_help_table_metadata.json` 和 `debug_cutscene_trials.json`。

## 4. 后续测试建议

MAME 0.289，合法 BIOS 与正确 CUE。不要开启 Fast CD Seek/CPU Turbo；正常冷启动从 Philips 主界面开游戏，先对照完整开场，再走到实际 NPC、触发帮助字幕，读回正常操控与音画节奏。多人继续贡献时将模拟器 cfg/nvram/state 放在各自隔离目录，不使用别人的保存状态。MAME 可尝试：

```sh
mame cdimono1 -cdrom output.cue -rompath USER_BIOS_DIR -nothrottle -seconds_to_run 100 -video none -sound none -cfg_directory qa/cfg -nvram_directory qa/nvram -state_directory qa/state
```

这只是无头快速冷启动冒烟测试，不是 1× 声画验收。真正1×用 `-throttle -speed 1 -sound auto` 并实测。MAME 通过并不能替代 Philips CD-i 实际光驱、MiSTer 或其他 FPGA 核心的兼容性检查。当前记录不宣称真机运行、全程自然通关或全部音频人耳听证。补查时以原盘全集为基准，不以 PC 重制版列表作为全集。
