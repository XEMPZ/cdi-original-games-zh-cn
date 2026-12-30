# Hotel Mario r12 fixed 12 px caption candidate

> Historical development report preserved with final 1× results. Subsequent MiSTer FPGA short test is documented in mister-short-test.md. The release package encodes a direct original-image delta independently; the development delta SHA may differ, with identical target BIN. Original screenshots/AV are not distributed.


## Candidate (not yet published)
- hotel_r12_uniform12_full.cue and .bin. BIN SHA-256 95c40854d74b68493201720ed31bb9e873ccba9713fc32f45f0a84cf9bdbaa19.
- Original-image xdelta: hotel_r12_uniform12_full_from_original.xdelta (302097 bytes), SHA-256 30e9414e45ab958928f885b90e2e50f7f1d51280cb101f0dd5c48513cae01173. Decode on E scratch passed exact candidate SHA.
- Build: build_uniform12_full.py; previous UNIFORM12_EXPERIMENTAL_HANDOFF.md documents geometry sweep and source. Reversible differential from r10 available in .from_r10.xor. Source disc and published r10 untouched.
- Identical 384x40 box y201..240, Fusion Pixel 12px font, single line centered, fixed baseline. No adaptive style. All 1,347/1,347 eligible video frames carry complete text, 74 cue splits from 63 reachable dialogue IDs, preserving prior translation and original English HUD.
- No audio altered, no physical track length/sector positions/header or stream/video slot count changes. All 81,703 original audio sectors byte-identical; 156100 sectors, all first 24 bytes identical to r10. 2019 Form2 sectors changed versus r10, no Form1; all EDC checks passed. uniform12_full_static.json records exact checks and donor mappings.

## Deliberately bounded temporal change
8 video frames from four animations use same-shot genuine original neighboring artwork with target subtitle composited. No palette quantization, synthetic image or across-shot cut. H1 donor advance 0.0933s then repeated; H3 prior/following neighbor 0.1067 and 0.0933s; H4 prior donor repeated twice (0.2s missing span); H8 prior donor repeated three times (0.3067s missing span). Every other picture is identical outside the caption box, except H42 described below. Differing pixels of each hold 1,970..3,809 / 92,160 outside box (2.14..4.13%); RGB average absolute difference 2.22..3.83 / 255. Existing original frame + repeated hold can thus total about 0.4s in H8. Real-time audio unchanged.
- The one especially tight H42 frame at 103056-103057 had a 332-byte deficit. A probe used an unused sector 103058, but MAME evidence showed subsequent stream misalignment (133 altered images), despite identical game states. Probe strictly rejected and never embedded.
- Instead used rows 21..29 from actual preceding same-clip time 102890 (2.2133s before), keeping every other pixel from exact current original. Only 386 pixels (0.419% of all outside-caption pixels) differ, RGB mean absolute difference 0.370/255. The row replacement touches the top edge of the wheel; it is a very short imperfection and does not cover actors. Exact 4648-byte budget passed. No original-header modification; full text not lost.
- H42_exact_local_rows_preview.png raw plane shows actual limited change. r12_runtime_h42_fast_compare.png actual MAME screen shows the original non-caption gap on left, repaired text at right; 4 NTSC fields (0.08s) affected, neighbors and subsequent image exact. Fast test 123 emulator seconds exit 0, 160 screenshots, only 4 differences; full CDIC read trace and game-state trace identical. Do not describe this fast test as 1x. See uniform12_full_runtime_verify.json.

## Runtime follow-up
Five affected animation entries H1/H3/H4/H5/H8 have independent r11-vs-r12 1x 123s MAME tests active when this report was first written. Each route cold boots and uses debug stage selection only for a targeted cutscene (not media/RAM data edits), then natural source playback. root coordinates MiSTer on actual candidate. No physical console result yet from this agent. Do not publish or record release video until root verifies.

Boundary: user accepts minor stutter, so exact time-preserving bounded source-frame holds are appropriate in lieu of unsafe buffer/sector additions. 40px full-width box is consistent, not narrower than prior variable r10. Actual 1x and MiSTer checks remain authoritative; do not claim hardware proof merely from static decode.

## Final 1x dynamic regression, completed
Ten independent MAME 0.289 processes, 123 simulated seconds each with throttle 1.0 and no autoframeskip, cold boot and debug stage selection only to reach each cutscene. All exit code 0, recorded speed 100.00%, game-state trace and complete CDIC reading trace bytes identical for every r11/r12 pair. No expanded or changed hardware sector schedule. The snapshots cover the affected video frame ranges at every emulated field:

| Stage | compared screenshots | actual differing fields | consecutive duration |
|---|---:|---:|---:|
| H1 | 150 | 4 | 0.08s |
| H3 | 157 | 10 | 0.20s |
| H4 | 167 | 10 | 0.20s |
| H5 | 160 | 4 | 0.08s |
| H8 | 163 | 16 | 0.32s |
| Total | 797 | 44 | max 0.32s |

753 other screenshot pairs are pixel-identical. All 44 differences occurred solely on intentionally repaired caption frames, not later decoder state. Actual screenshots and evidence: r12_runtime_h1_compare.png, r12_runtime_h3_compare.png, r12_runtime_h4_compare.png, r12_runtime_h5_compare.png, r12_runtime_h8_compare.png; uniform12_full_runtime_verify.json quantifies every modified field. r12_1x_test.py, verify_r12_runtime.py, each r12_1x_{h1,h3,h4,h5,h8}_{base,new}/ preserve reproducible command and per-frame trace. Note screenshots also contain independent MAME panel outside game picture, not part of subtitle. Booted physical hardware test remains independently with root, and this report does not claim full natural playthrough or physical-console proof.
