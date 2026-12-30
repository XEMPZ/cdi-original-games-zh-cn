# ZA edge39-repaint：商人动态字幕闪烁及清字修复

> 原开发报告，以下研究文件名是证据索引，并不表示原始捕获均随本包分发。正式公开 ZIP 为 `Zeldas-Adventure-zh-CN-edge39-repaint-patch.zip`（216008 字节，SHA256 `5ac14fed3e7de2d0168a016dc31921a2daf51bfa56fbe86383c9fcc6b8ff2245`），原盘直补 xdelta SHA 不变。


**候选**：za_repaint4b.cue / BIN SHA256 caed6469fd65c952804ea132fbb261eb9aac12aa609c9cbf5984477b8fe34bdb。基于冻结edge38原盘汉化候选，旧版、原始ROM均未修改。保留既有12×12字形、885字幕事件、文字与语音相对时序；未新增或擅改15难辨外语（13独立片段）及10低置信无字幕入口。待证的外语不冒称全翻。

## 故障和证据
- 真正冷启原生普通鼠标流程至NPC19与商人NPC10，记录屏幕每帧及两个384宽的RL7显示buffer。边界坐标经PNG与screen:pixels逐像素比对校准。
- edge38商人句1在155个活动帧中152帧有可见缺损（包括第一帧正常锁存），两buffer分别153、149帧被覆盖。原台词和字形本身正确。旧抽样入口只截事件首帧，未能捕捉到生命周期错误。
- 在活跃商店空间动态安装MAME写tap，实际PC 0x27709e/2（模块0x17640/0x177ec）把画出的颜色9恢复为背景色4。调用栈返回原文位于0x11208（sprite restore）及0x17142（动画回调），0x1709a先擦除旧精灵，重画新动画，再从0x171cc走向0x171e2显示切换。缺损因此不是字体，而是原生双buffer动态层的绘制先后错误。
- 第一/二代重绘在切换前补绘，不能消除扫描期间的擦除。第三代保护了原restore跨度中恰好落入活跃字幕矩形的字节，活动期无缺损，但极少数相位下清字后旧图形重新出现。原生音频通知可能在重绘期间切换/清字；未证明是所有缓存写入路径，监测的后台来源字地址在该期间没有新写入。独立复核了持续清除，未把第三代作为最终。
- 第四代b在真正翻屏前仅绘制即将显示的目标buffer，保留原时钟和双buffer普通入口/退出；重绘返回复查活动事件，如改变，按原清字逻辑擦除刚画的过期事件并重试真实当前事件，防止旧重绘跨信号返回。普通非字幕区域和普通不相交跨度保持原生96-long快速copy；仅在精确行矩形内保护像素。原始动画/背景缓存不改、不增加内存区或音频时槽。

## 代码和复建
- build_repaint4b.py：由合法自有edge38镜像与其原生解压模块重新构建，新增hook地址0x171cc（完成原动画绘制后）与0x1766a（原恢复跨度），row0x1eccc读取单buffer选择；尾部代码洞足够。原寄存器和CLR行为保留。
- 原OS9模块依旧原65个Form1扇区，压缩布局增长8字节使盘上内表偏移61774→61782，装载地址、事件/字图库/影片表全部不变。表SHA 7a7b01a10b19fb19c2e4ffac6435e9389e5029bfde3578c4ded2253717840e9c、内存模块SHA 7e1ba04a7711403a69cd7d30a1faed4b5289383b4e1863e162c6a19583e12b7a。
- 原盘直比219900原槽位、2005变更扇区、0头部变化、84128原声音频扇区逐字节相同、0 EDC/ECC异常，OS9 CRC24及885表事件验证通过。与旧汉化基线相比1871扇区，63 Form1/1808 Form2。v4b_original_audit.json、v4b_independent.json、v4b_table_audit.json。
- prepare_edge39_patch.py 以原版BIN为源直接生成xdelta，独立完整流解码并比对目标SHA与大小；发行包在PATCH_PREP_EDGE39_REPAINT。该补丁不是在旧汉化盘上二次打补丁。

## 验收
|项目|结果|本机证据|
|---|---|---|
|自然新档NPC19、10，1×|184秒100.00%，5字幕事件736活动帧；各1–2帧正常进入锁存后726稳定帧全部像素精确；每句清字后双buffer旧字幕前景残留0，未出现后续回闪|v4b_1x/runs/v4b_1x/lifecycle.json、npc_frame.csv、npc_band.raw、npc_buffers.raw|
|三次独立快跑相位|每次五句，持续区零错误；每次五清字均无旧白字buffer残留|v4b_fast_a/b/c|
|扩展自然路线|329秒多个场景，另真实进入W5,22并触发NPC9两句；7句1027活动帧、1013稳定帧中1012精确，唯一NPC9第5帧(tick0)17像素短瞬态、其后206帧稳定；每次清字后旧字残留0。原商人句和NPC19保持完全通过|v4b_extended3_fast/runs/v4b_extended3_fast/lifecycle.json|
|所有430个原生语音入口|430/430进入、终止、清除，885/885真实画面字模，实际模块和表哈希通过；750–761%快跑，非1×时间|../flicker_final_v4b/all430_audit.json、all430_audit_visual.csv|
|序章影片1×|14/14，零句中空洞，原生表/模块真实加载|../flicker_final_v4b/semantic_op|
|神殿2 1×|3/3，原读头与框外像素零差|../flicker_final_v4b/semantic_shr2_audit.json|
|完整教程1×|55/55，399秒100.00%，零句中空洞；教程序章23500读头、frame.csv、band.raw、captions.csv逐字节同edge38；影片定时器代码完全不变|../flicker_final_v4b/semantic_tut|

商人逐帧记录中，稳定期无文字缺损，进入1–2帧旧/空画面与屏幕锁存时差为正常过渡而非再次闪烁，清字后可见原游戏背景（背景原有亮色不等同字幕残留）。对比抽样场景的框外差异仅原生角色动画活动区域，静态环境可找到完全相同帧。所有模拟器运行 -video none -sound none -noreadconfig -noplugins / 独立cfg与nvram，无占用用户屏幕或改全局配置。未验证自然全通关或实体CD-i；物理/FPGA复验由主代理安排。未推送发布。NPC9第5帧17像素极短差明确披露，主代理接受该边界；不将所有活动期间的每次像素变化夸大为全零。


## 最终冻结
- 1×教程完整复验已结束，55/55，无空洞；序章14/14，23500读头观察逐行相同，两个影片的band.raw、frame.csv、captions.csv均字节等同edge38。实际解压模块与edge38仅304字节变更，局限于已证明的两个动画钩子、row分支、加载器及新代码洞，原电影定时器/表不变。证据 ../flicker_final_v4b/movie_compare_v4b.json。
- 正式版名 edge39-repaint；原盘直打包 PATCH_PREP_EDGE39_REPAINT/Zeldas-Adventure-zh-CN-edge39-repaint-patch.zip，216061B；SHA256 e8b48c113facd955fcab5cccaf900338dddf11626827fdb9123f20e715509447；xdelta SHA256 5c95e0597edcf78bf05e7cca0f110c77f1ebf6014683d7ec563f9f9f9437902f。完整流解码与目标BIN SHA一致。
- 此候选及报告冻结，不再改变。未公开发布；实体/FPGA实机验收由独立代理处理。
