# 数据字典

- images.json：原盘和候选 SHA256、扇区数、全头与原声散列、前一中文基线身份。
- disc_extents.json：原始文件名称与 LSN 起止（end exclusive）。仅索引，不含原文件内容。
- original_audio_records.csv：以原盘 XA 音频扇区标记和 EOR/声道分组所得记录、内容类别及覆盖依据。不是完整对白台词。
- source_dialogue_index.csv, subtitle_coverage.csv：源语义 ID、对应音频组与句段、实际可达性、覆盖状态。已删除原文、译文及完整识别文本。
- frame_slots.csv：媒体槽标识、LSN列表、槽容量、RL7高度、使用字节与原/目标载荷散列。payload 不在本目录中。只在合法原盘和补丁后的镜像读取。
- direct_original_audit.json：独立从原盘与候选比较，检查容量、24B头、音轨和所有改扇区完整性。
- frame_readback_reproducer.json：对最终候选逐槽哈希与 RL7 解码数量；由 public_cdi.py 测出。
- runtime_subtitle_qa.csv 与 debug_cutscene_trials.json：实际 MAME 批量原生入口字幕模板、可见时长、退回运行结果；非自然通关证明。
- natural_intro_qa.json / natural_npc_dialogue_qa.json 与 runtime_summary.json：自然开场或普通操控、1× 时序及采样结果。
- audio_event_summary.csv / audio_event_classification.json：音频事件机器分类与置信度摘要，仅供二次审查，不包含声音和识别出的原文。
- afx_exact_85banks.json 及 afx_*：Hotel AFX stage map、槽号、散列、大小、分类及运行时比对。
- native_help_table_metadata.json：FOE/WOG 原生帮助索引、位置、字形数量，未包含字体或文字内容。

数值无法替代真实画面及人耳：缺字幕、误译、意外隐藏路径均欢迎提供准确 LSN/场景/时间的报告。
