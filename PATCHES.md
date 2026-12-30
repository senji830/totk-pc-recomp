# Upstream Attribution & Patch Notes (`0.6.0+e7996d73`)

## Original Source & Licensing

All original TotK Recomp code, architecture, lifter, runtime, installer, and documentation belong to **Valiantsin Dzerakh** ([@valentderah](https://github.com/valentderah)) and upstream contributors:

- **Original Repository:** https://github.com/valentderah/totk-pc-recomp
- **Base Release / Commit:** `0.6.0-rc3` (`e7996d73`, synced from upstream `v0.6.0-rc3` release)
- **License:** [MIT License](LICENSE) — `Copyright (c) 2026 Valiantsin Dzerakh` (preserved unmodified)
- **Third-Party Code & Bundled Toolchain Licenses:** Preserved unmodified in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and the release `licenses/` directory, including:
  - [LAS Recomp](https://github.com/peiikai/LASRecomp) (MIT)
  - [MacNativeGames](https://github.com/ly05010419/MacNativeGames) (MIT)
  - [d2r-mobile](https://github.com/jhaizhou-ops/d2r-mobile) & [nxnative](https://github.com/seedds/nxnative) (MIT)
  - [SavageWindRecomp](https://github.com/Revivedx/SavageWindRecomp) (MIT)
  - [Ryujinx](https://github.com/Ryujinx/Ryujinx) (MIT)
  - [deko3d](https://github.com/devkitPro/deko3d) (zlib)
  - [hactool](https://github.com/SciresM/hactool) (ISC)
  - [RenoDX](https://github.com/clshortfuse/renodx) (MIT)
  - [SDL 3](https://libsdl.org) (zlib), [Dear ImGui](https://github.com/ocornut/imgui) (MIT), [AMD FidelityFX SDK / FSR 1](https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK) (MIT), [Vulkan Memory Allocator](https://github.com/GPUOpen-LibrariesAndSDKs/VulkanMemoryAllocator) (MIT), [libopus](https://opus-codec.org) (BSD-3-Clause), [libvpx](https://chromium.googlesource.com/webm/libvpx) (BSD-3-Clause + PATENTS), [Zstandard](https://github.com/facebook/zstd) (BSD-3-Clause), [musl](https://git.musl-libc.org/cgit/musl) (MIT), [CPython](https://www.python.org) (PSF-2.0), [llvm-mingw](https://github.com/mstorsjo/llvm-mingw) (Apache-2.0 with LLVM Exception / ISC), [Ninja](https://ninja-build.org) (Apache-2.0), [Sun Valley ttk](https://github.com/rdbende/Sun-Valley-ttk-theme) (MIT).

> **No Nintendo game files or game-derived assets are included** in this repository or in any release archive. Both the source tree and release folder pass `tools/check_content.py` with zero hits.

---

## Patches Applied on Top of Upstream `0.5.1` (`889da4e7`)

### 1. Ability Scan-Wave 1-Frame Rainbow/Magenta & HDR Bloom Glitch (upstream `#1064`)
- **Files:** `runtime/vk_texture.c`, `runtime/vk_memory.c`
- **Root Cause:** Under single-threaded split replay (`replay_workers=0`, `split_draws>0`), pool-bound textures (such as the 1920x1080 D16 ability depth target aliasing the 960x540 R11G11B10F lighting target) executed their `UNDEFINED -> GENERAL` layout transition and depth clear in the ahead-of-stream upload batch instead of inline, clobbering live render targets at the same pool offset. Virtual pool remapping (`vk_pool_map_virtual`) also left stale texture entries alive until evicted.
- **Fix:**
  - Record `init_new()` inline for all `e->bound_to` images whenever a replay command buffer is active, with `ALL_COMMANDS_BIT` / `MEMORY_WRITE_BIT` source synchronization on `init_image()`.
  - Track remapped virtual page ranges in `vk_pool_map_virtual()` and invalidate stale textures via `vk_texture_range_gone()` after releasing `pool_lock`.

### 2. Quick Weapon-Swap Frametime Ringing (`reflex=boost` + `frame_queue=1`) & FPS Overlay Accuracy
- **Files:** `runtime/gfx_present.c`, `runtime/nvn_api_obj.c`, `runtime/ui/menu.cpp`
- **Root Cause:**
  - `vk_reflex_sleep()` and `vk_reflex_marker()` held `g_pl` across synchronous NVIDIA `vkLatencySleepNV()` sleeps, blocking `present_main` and input polling.
  - Passing non-zero `minimumIntervalUs = 1/hz` to Reflex while `frame_queue = 1` drained the back-edge pacer queue during light menu frames and caused frametime oscillation (`23–43 ms` at 30 fps) on menu-to-world weapon swaps.
  - `perf_tick()` in `runtime/ui/menu.cpp` measured pre-pacing blit submission intervals instead of actual display flips.
- **Fix:**
  - Introduce dedicated `g_sc_rw` shared/exclusive lock (`g_pl -> g_sc_rw -> g_ql`) protecting `g_sc` lifetime so Reflex sleep/markers never block `present_main`.
  - Set `minimumIntervalUs = 0` when `TOTK_FRAME_QUEUE` is enabled (preserving `lowLatencyMode` and `lowLatencyBoost` without fighting `frame_queue = 1`).
  - Record `PERF_PACE` around `vk_reflex_sleep()` and expose `gfx_last_flip_ns()` for accurate post-pacing display FPS reporting in `menu.cpp`.

### 3. Shrine Entrance Cobblestone Floor Flickering Black Squares (upstream `#530` / `#1134`, adapted from PR `#690`)
- **Files:** `runtime/vk_exec_draw.c`, `runtime/cfg.c`, `totk.ini.example`
- **Root Cause:** Shrine floor material-blend draws sample and write the same `R32_SFLOAT` linear-depth attachment within a single draw call; a draw-to-draw feedback barrier cannot order intra-draw reads against writes from neighboring fragments, producing flickering black tiles.
- **Fix:**
  - Snapshot eligible writable `R32_SFLOAT` feedback attachments into a reusable pool (`FB_COPIES=8`) once per pass (`TOTK_FEEDBACK_R32_COPY=1`, default on; `0` off; `2` snapshot every eligible draw; `TOTK_FEEDBACK_DEBUG=1` for telemetry).
  - Optimized for `0.5.0` `TOTK_BIND_INC=1` with zero-copy fast path on non-feedback draws, lock-free `VkImage` return from `tex_info_lookup()`, `RS.h[32]` capacity bump, and deterministic `feedback_reads_sig` hashing in both `bind_sig()` and `bi_gt()` (`0` mismatches in `TOTK_BIND_INC=check` and `+0.029 ms` / `+0.32%` replay delta in uncapped A/B/B/A testing).

### 4. Non-Blocking Pipeline Cache Autosave on Non-Intel GPUs (upstream `#681`)
- **Files:** `runtime/vk_pipeline.c`
- **Root Cause:** `cache_use` exclusive locking around `vkGetPipelineCacheData()` was added specifically for an Intel Iris Xe `igvk64.dll` driver crash (`#681`), but blocked concurrent pipeline creation during background autosaves on NVIDIA/AMD GPUs every 20 seconds.
- **Fix:**
  - Scope `cache_use` locking to Intel GPUs (`vendorID == 0x8086`), allow concurrent `vkGetPipelineCacheData()` with headroom + up to 3 `VK_INCOMPLETE` retries on non-Intel GPUs, and raise the background autosave interval from `20 s` to `60 s`.

### 5. Cutscene & New-Scene Black Objects / Screen During Pipeline Builds (refined in `patch6`)
- **Files:** `runtime/vk.h`, `runtime/vk_exec_draw.c`, `runtime/vk_pipeline.c`, `runtime/cfg.c`, `totk.ini.example`
- **Root Cause:**
  - `TOTK_PIPE_SKIP` defaulted to `fullscreen` (`2`), which skipped full-screen lighting/composite passes and all 3D geometry draws (`count > 6`) into recent render targets while background workers compiled missing shader/GPL pipeline state. At the start of in-engine cutscenes (where the scene reuses recent color/depth buffers while introducing new actor shaders/materials), skipping those draws rendered characters, objects, or the entire frame black for several frames until background builds completed.
  - Under `strict` (`0`, tested in `patch5`), passes where the color target was rendered every frame while the depth target rotated triggered false `one-shot` `30,000 ms` waits (`241 ms` spike), and pipelines incompatible with GPL (`!p->lay->set1 || k.fbl`, e.g. feedback loops) wasted time in `lib_wait()` before blocking the render thread on monolithic `create_graphics()` (`40+ ms`).
  - Boot-time stage library prebuilding (`lb_start()`) also skipped warming graphics variants into the driver disk cache whenever `TOTK_LIB_PREBUILD_KEEP=0`.
- **Fix:**
  - Set default `PIPE_SKIP` to `any` (`1`) with a tight `25 ms` per-frame wait budget (`80 ms` in `strict`), preventing false `one-shot` stalls on depth-buffer swaps while still protecting genuine one-shot passes (`color_first == 1` or no recent target).
  - Add `vk_pipeline_graphics_gpl_async()` (`mono_wait = 0`) for 3D geometry draws in `any` mode and guard `lib_wait()`/`gpl_link()` with `p->lay->set1 && !k.fbl`, so GPL-linkable cutscene draws fast-link in the same frame (`0.02–3 ms`) without blocking on slow monolithic compiles for non-GPL feedback draws; cache hits consume zero wait budget.
  - Warm all graphics stage library variants from the warm list (`shader-answers.bin` recorded variants first, followed by `shader-prepared.bin`) into the driver disk cache (`keep = 0`, releasing temporary shader/pipeline objects unless `TOTK_LIB_PREBUILD_KEEP > 0` for `prio == 0`) on idle-priority background threads after boot prewarm.

### 6. First-Miss Shader Translation Freeze (e.g. Autobuild `84x84` Icon One-Shot Render)
- **Files:** `runtime/gfx.h`, `runtime/gfx_shader.c`, `runtime/boot.c`
- **Root Cause:**
  - `totk_xlate.exe --serve` and the `xlate` background workers were started lazily on the first uncached runtime shader. When a warm-cache session encountered its first uncached `one-shot` draw (such as Autobuild rendering a new `84x84` blueprint thumbnail), `gfx_shader_await()` stalled the render thread for over 1 second waiting for `totk_xlate.exe` cold-start.
  - Inside `translate_one()`, synchronous disk persistence (`plat_file_flush`, `plat_file_replace`, `use_store`, and `in_store` using `FlushFileBuffers` / `MOVEFILE_WRITE_THROUGH`) ran before publishing the translated shader to memory and waking `gfx_shader_await()`.
- **Fix:**
  - Add `gfx_shader_warm_svc()` (invoked from `rt_boot()` after boot prewarm when `vk_pipeline_async_on()`) to start `xlate` workers and pre-spawn one idle `totk_xlate.exe --serve` child with an initial handshake on a `PLAT_PRIO_BELOW_NORMAL` background thread without adding boot delay.
  - In `xlate_worker()`, load the translated SPIR-V into memory (`mem_insert` + `use_put`) and broadcast `X.done` to wake `gfx_shader_await()` first, then execute `translate_persist()` (`plat_file_flush`, `plat_file_replace`, `use_store`, `in_store`) afterwards off the render thread's critical path.

### 7. Weapon/Shield-Swap Pipeline Stutter & Weather-Change Full-Screen Pass Protection (`patch8`)
- **Files:** `runtime/vk_exec_draw.c`, `runtime/vk_pipeline.c`
- **Root Cause:**
  - Under `pipe_skip = any`, first-time 3D geometry draws (such as equipping a new weapon or shield after a fresh install) waited synchronously on `lib_wait()` (`2–6 ms` per draw) because `TOTK_LIB_PREBUILD_KEEP` defaulted to `0` (destroying warmed stage library handles from RAM after boot prebuild).
  - The per-frame pipeline wait budget (`D->wait_left_ns`) was tracked per `DrawState` worker rather than shared across `replay_workers`, allowing parallel workers to multiply the per-frame wait.
- **Fix:**
  - Separate 3D geometry draws (`!full`) from full-screen passes (`full`) under `pipe_skip = any`: 3D geometry draws call `vk_pipeline_graphics_gpl_async()` with `wait_ms = 0`, fast-linking immediately (`~0.04 ms`) when both GPL stage libraries are already resident in RAM and handing cold library builds to background workers without stalling the render/replay thread.
  - Keep a shared atomic per-frame wait budget (`g_wait_frame`, `g_wait_left_ns`, default `25 ms` in `any` and `80 ms` in `strict`, overridable via `TOTK_PIPE_WAIT_MS`) for full-screen passes so multi-pass weather/sky/lighting transitions never flash dark/black.
  - Raise the default `TOTK_LIB_PREBUILD_KEEP` from `0` to `1024` for gameplay-recorded variants (`shader-answers.bin`, `prio == 0`) in `lb_start()` (~150–300 MB RAM) so frequently used stage libraries stay resident for instant GPL fast-linking.

### 8. Distant Water Abrupt Color Shift / LOD Transition (`patch9`)
- **Files:** `runtime/romfs.c`, `runtime/cfg.c`, `totk.ini.example`
- **Root Cause:** `Shader/terrain_water.*.bfsha.zs` compiles three `o_terrain_shader_lod` tiers (`0` = near water with indirect refraction, `1`/`2` = mid/far water without it). Beyond the terrain water LOD cutoff distance, switching from LOD 0 to LOD 1/2 drops near refraction and snaps bodies of water abruptly to a flat region blue.
- **Fix:**
  - Add `water_lod_overlay()` in `runtime/romfs.c` (enabled by default via `water_lod_fix = 1` / `TOTK_WATER_LOD_FIX=1`; `0` disables; automatically skipped if a player mod overrides `terrain_water`).
  - At boot, unpack `Shader/terrain_water.*.bfsha.zs` from the player's own RomFS using `Pack/ZsDic.pack.zs`, dynamically parse the BFSHA `o_terrain_shader_lod` / `o_terrain_enable_deformable` / `o_terrain_water_is_quicksand` static options, and remap the non-quicksand mid-distance LOD 1 `ResShaderProgram` entries in place to their matching 1-to-1 LOD 0 entries (identical UBOs, strict-subset samplers, matching RLT pointer slots, identical decompressed size so no `ResourceSizeTable` edit is needed) while leaving ultra-far LOD 2 vanilla so distant lakes viewed from Sky Islands do not show shoreline z-fighting stripes against simplified far terrain LODs, serving the generated overlay from `<profile>/water_lod/`.

### 9. Shrine Dialogue / Light of Blessing Text Box Background Square under `tex_alias = 1` (upstream `#938`, `0.5.1`)
- **Files:** `runtime/vk_texture.c`
- **Root Cause:** `alias_compatible()` checked only block byte size (`eb == sb`) and geometry, omitting the `linear_format()` match that `slot_resolve()` already enforces. When TotK reused the same transient pool address for unrelated 32-bit formats (e.g., a live `R32F` target and a new `RGBA8` `ui2d` capture target at the same address), `alias_copy()` copied raw float bits (with non-zero alpha bytes) into the new `RGBA8` capture target instead of zero-clearing it, producing a solid/corrupted square behind blurred shrine text. In addition, `alias_copy()` transitioned all mip levels / array layers of `e` from `UNDEFINED -> GENERAL` while only copying `min(e->levels, src->levels)` and `min(e->layers, src->layers)`, leaving extra mips/layers uninitialised.
- **Fix:**
  - Require `linear_format(e->key.d.format) == linear_format(src->key.d.format)` in `alias_compatible()`, matching `slot_resolve()` so same-format aliases (including sRGB/linear and swizzle views) keep working while cross-format pool reuse falls back cleanly to `init_new()`.
  - Clear `e` to `{0,0,0,0}` before `vkCmdCopyBufferToImage` in `alias_copy()` when `e` has more mip levels or array layers than `src` (and `vk_fix_zero() && !e->bound_to && !e->pub.mirrored && !format_compressed(e->f.vk)`), with `VK_PIPELINE_STAGE_2_CLEAR_BIT` included in the initial image barrier.

### 10. Default `replay_async = 0` (reverted from `1` in `0.5.5+`)
- **Files:** `runtime/cfg.c`, `totk.ini.example`
- **Change:** Keep `replay_async = 0` by default. With `sync_ahead = 1`, `barrier_merge = 1`, and `host_checkpoint = 1` already smoothing frame pacing, enabling `replay_async` by default adds an unnecessary extra frame of input latency (`replay_async = 1` in `totk.ini` remains available as an opt-in).

### 11. Non-Stalling Pipeline Cache Autosave & Cutscene Character Pop-In Fix (`0.5.2`)
- **Files:** `runtime/vk_pipeline.c`, `runtime/vk_exec_draw.c`
- **Fix:**
  - Track `cache_copying` around `vkGetPipelineCacheData()` in `cache_save()` so non-oneshot draws skip waiting (`wait_ms = 0`) instead of stalling ~200 ms on NVIDIA's internal `VkPipelineCache` lock during a 700+ MB cache copy.
  - Prefer running background `autosave_once()` when the overlay menu is open (`>= 60 s`) or during quiet gameplay (`>= 5 min` with `>= 32` new pipelines, `10 min` fallback, and no urgent pipeline builds in flight).
  - Give 3D geometry draws (`!full`) under `pipe_skip = any` a small shared per-frame GPL-only wait budget (`TOTK_PIPE_GEOM_WAIT_MS`, default `8 ms`) so new cutscene characters build their `~1 ms` stage libraries and render on frame 1 instead of popping in late, while still never blocking on monolithic compiles.

### 12. Texture Alias Freshness, Zero-Stall Pipeline Budget, Auto Replay Workers & Fast Loading (`0.5.3`)
- **Files:** `runtime/vk_texture.c`, `runtime/vk_pipeline.c`, `runtime/vk_exec.c`, `runtime/frame_rate.c`, `runtime/cfg.c`, `runtime/ui/menu.cpp`, `totk.ini.example`
- **Fix:**
  - **Texture alias freshness (`#938`):** Track monotonic GPU write sequence (`wr_seq`) and prioritize freshest matching same-format entries in `slot_resolve()` / `alias_copy()`.
  - **Chunked replay visual bug fixes (`replay_workers > 0`):** Make `wr_seq` chunk-order-aware (`wr_epoch`, `wr_pos`, `prev_wr_seq`, `wr_after()`) and restrict live-entry redirects in `slot_resolve()` to sampler-only descriptors (`!e->wr_seq`), fixing title-screen floating green particle flicker and sun flicker under multi-worker replay.
  - **Default `replay_workers = auto`:** Scale chunked replay workers automatically by logical CPU count (`4` on `>= 12` threads, `2` on `8–11`, `0` on `< 8` so 4-core CPUs do not contend with game threads).
  - **Eliminate pipeline wait budget overruns & heavy autosave spikes:** Disallow `lib_steal()` on budgeted draws (`wait_ms < 1000`, restricting stealing to `one-shot` draws only so cold 60–90 ms shaders never blow past the 8 ms / 25 ms budget) and lengthen heavy pipeline cache autosaves to 15 min (`>= 64` new pipelines, 30 min fallback, 5 min in menu).
  - **Fast Loading (`fast_load = 0`, optional, 1.4.3 with `realtime = 1`):** Temporarily raise the pacer cap to `120 fps` strictly while `LoadingFade_00` (fast travel, shrine entry/exit, save loads) or `EventFade_00` (pre/post-cutscene black fades) is open, then snap the 5-frame step average cleanly back to `fps_limit` on exit.

### 13. Upstream `0.5.1` (`889da4e7`) Sync + Smooth New-Shader & Ultrahand Handling (`0.5.4`)
- **Files:** Upstream `0.5.1` merge (`889da4e7`) + `runtime/gfx_shader.c`, `runtime/vk_exec_draw.c`, `runtime/vk_pipeline.c`, `runtime/cfg.c`
- **Upstream `0.5.1` Highlights Included:**
  - Queued `nvnMemoryPoolFinalize` and `nvnTextureWriteTexels` under `replay_async = 1` (`#88`, eliminating multi-second streaming drains during map transitions like Depths -> Korok Forest Ascend).
  - `sync_ahead = 1`, `barrier_merge = 1`, and `host_checkpoint = 1` on by default; DRS timestamp wrap fix (`#1123`); merged overlapping mirror uploads (`#1509`); FSR 3.1/4 tonemap & Frame Gen scope fixes (`#1409`, `#1495`); AMD FSR 4 & Anti-Lag 2; boot loading window with hearts (`#1331`); 4:3–32:9 UI layouts; 12 menu languages; `mod_layout`, `restbl_cache`, and full mod plugin code/fs support; 1.4.3/1.1.0 thunderstorm lightning fix (`#1287`).
- **New Fork Improvements in `0.5.4`:**
  - **Pre-warm all runtime shader translator children (`e7f32d4`):** `svc_warm_worker()` pre-warms all `svc_runtime_limit()` (`2/2`) `totk_xlate.exe --serve` processes in the background after boot, eliminating the ~900 ms cold-start stall on multi-shader `one-shot` draws (e.g., Ultrahand object attachment `84x84` Autobuild thumbnail).
  - **Atomic claim-and-refund pipeline wait budget across `replay_workers` (`9cc9c0f`):** Atomically claim the frame's wait budget before entering `vk_pipeline` and refund unused time after completion so parallel `replay_workers` cannot multiply per-frame wait caps, with a tighter `4 ms` default `geom` cap.
  - **Dedicated urgent GPL library workers & non-stalling full-screen cap (`157dfea`):** Spawn 2 dedicated `lib_worker` threads exclusively for `U.head` urgent GPL libraries (never starved by `A.low`/`A.head` monolithic builds), pause starting new `A.low` monolithic builds while `U.running > 0`, lower default `full-screen` wait budget in `any` mode from `25 ms` to `12 ms`, and mark timed-out pipelines (`wait_timed_out`) so consecutive frames do not re-stall.

### 14. Reduce Lag During Depths ↔ Surface Ascend & Heavy Area-Streaming Transitions
- **Files:** `runtime/nvn_obj.h`, `runtime/nvn_api_obj.c`, `runtime/nvn_api_cmd.c`, `runtime/vk_backend.c`, `runtime/vk.h`, `runtime/vk_memory.c`, `runtime/vk_deswizzle.c`, `runtime/vk_astc.c`, `runtime/vk_texture.c`, `runtime/vk_headroom.c`
- **Scope:** Eliminates multi-second runtime/Vulkan stalls and upload spikes during Depths ↔ Surface transitions (e.g., ascending into Korok Forest); a brief ~0.5 s synchronous world-swap pause remains native to the game's own CPU scene/streaming engine (as on original Switch hardware).
- **Root Cause:** During heavy world-streaming transitions (such as ascending from Depths underneath Korok Forest up to Korok Forest Surface), four bottlenecks combined to cause multi-second stalls and 140–193 ms frame spikes:
  1. Unloading area shaders called `nvnProgramFinalize()` ~1,582 times; `vk_be_program_release()` unconditionally drained the entire async replay queue even though almost none of those programs were referenced by any queued submission (`2.51 s` cumulative wait).
  2. `vk_be_pool_init`, `read_texels`, `write_texels`, and `guest_read` called full `replay_drain()` when overlapping a queued `RI_POOL_FINI`/`RI_WRITE_TEXELS`, waiting for newer `RI_SUBMIT`/`RI_PRESENT` frames queued behind the overlapping item (`1.08 s` cumulative wait).
  3. Korok Forest texture upload bursts (~9,000 ASTC regions + ~11,600 deswizzle regions in one frame) allocated and destroyed two separate `VkBuffer`s per texture via `vmaCreateBuffer`/`vk_defer_buffer` and performed redundant `cap_in` + `vkCmdCopyBuffer` copies after GPU deswizzle.
  4. `vk_headroom` polled every `500 ms` instead of waking proactively during sudden texture-pool allocation bursts.
- **Fix:**
  - **Targeted `program_release` waits:** Track each `prog_t`'s last queued submit sequence (`used_at`, including cross-recording `carried_prog`) in `nvn_submit_prepare_async()` and wait in `vk_be_program_release()` only when `used && r_submit_done < used`.
  - **Targeted overlapping-pool waits (`replay_wait_pending()`):** Wake callers in `vk_be_pool_init`, `read_texels`, `write_texels`, and `guest_read` as soon as the overlapping pending `RI_POOL_FINI`/`RI_WRITE_TEXELS` finishes instead of draining the entire replay queue.
  - **Reusable device-local scratch arena & zero-copy GPU ASTC:** Sub-allocate upload scratch from reusable 32 MiB slabs (`vk_scratch_alloc()`, keeping up to 2 slabs inside `scr_pool`'s existing 64 MiB block, recycled on batch retire) and bind GPU-deswizzled scratch directly into `vk_astc_record_ex(..., src_device=1)` without extra `cap_in` allocation or `vkCmdCopyBuffer`.
  - **Proactive VRAM headroom wakeup (`vk_headroom_hint()`):** Wake the headroom background allocator every 32 MiB allocated in `tex_pool` so the next VRAM block is ready ahead of texture bursts.

### 15. 6 GB VRAM Footprint Optimization, Chunked-Replay Shrine Floor Fix & `fast_load` Default Off
- **Files:** `runtime/vk_memory.c`, `runtime/vk_texture.c`, `runtime/vk_headroom.c`, `runtime/vk_backend.c`, `runtime/vk_exec_draw.c`, `runtime/cfg.c`, `totk.ini.example`
- **Fix:**
  - **6 GB VRAM optimization (works cleanly even with `astc_bc = 0`):** Shrink `SCR_SLAB` from `32 MiB` to `8 MiB` (8 slabs fit inside `scr_pool`'s single `64 MiB` block, keeping 2 slabs = `16 MiB` warm), auto-select `32 MiB` `tex_pool` blocks on `<= 6 GiB` GPUs (cutting VMA block fragmentation in half and giving `>= 8 MiB` uncompressed ASTC textures dedicated allocations that return immediately on release), lower `vk_headroom` cap to `70%` on `<= 6 GiB` budgets, and tighten `<= 6 GiB` released-texture reclamation (`TOTK_TEX_RELEASED_MIB=96`, `TOTK_TEX_VRAM_PRESSURE=78%`, `DEAD_AGE=10 s`, `CLEAN_AGE=3 s` under pressure, step `64`).
  - **Deadlock-proof `vk_be_program_release()`:** Guard wait loop with `&& (rq_n || r_busy)` so program release can never block when the async replay queue is empty.
  - **Shrine floor `R32_SFLOAT` feedback snapshot under chunked replay (`replay_workers > 0`):** Move per-draw feedback state (`fb_reads`, `fb_nreads`, `fb_reads_sig`, `fb_pass_snap`) into per-worker `VkExecDraw` (`ex->draw`), protect shared `feedback_copies` / `feedback_cutouts` with `fb_lock` and per-submission `owner`/`owner_fence`, and remove the `!ex->chunked` guard so shrine floor flickering black squares are fixed with full multi-worker parallel recording and ~8 MiB reused VRAM.
  - **Default `fast_load = 0`:** Disable automatic 120 fps loading-screen speedup by default (`cfg.c`, `totk.ini.example`) to avoid unnecessary transition frame-time spikes while keeping it available as an optional toggle.

### 16. Fix 30-Second One-Shot Pipeline Hang under `pipe_wait = default` (`0.5.5`)
- **Files:** `runtime/vk_pipeline.c`
- **Root Cause:** `lib_worker()` threads waited on the shared `work_cv` condition variable while checking only `U.head`. When a non-GPL pipeline miss (such as a feedback-loop pass `k->fbl` during Ultrahand/Zonai attachment) queued a job onto `A.head` and called `plat_cond_signal(&work_cv)` without calling `lib_wait()`, a `lib_worker` could absorb the single wakeup, see `U.head == NULL`, and immediately sleep again—leaving all `pipe_worker` threads asleep while the render thread blocked for the full `ONESHOT_WAIT_MS` (`30,000 ms`) timeout.
- **Fix:** Give `lib_worker()` its own `lib_cv` condition variable and broadcast both `lib_cv` and `work_cv` when `lib_wait()` queues urgent GPL library jobs to `U.head`, guaranteeing `pipe_miss()` / `promote()` signals on `work_cv` always wake a `pipe_worker`.

### 17. Open-World R32F Feedback Flicker, Shrine Opening 1-Frame Blink, Off-Screen Shadow Caster LOD Pop & `replay_async = 0` Default (`0.5.6`)
- **Files:** `runtime/vk_exec.h`, `runtime/vk_exec.c`, `runtime/vk_exec_draw.c`, `runtime/frame_rate.c`, `recomp/patches-v143.txt`, `runtime/cfg.c`, `totk.ini.example`
- **Fix:**
  - **Open-world / Sky Island R32F feedback flicker & Shrine performance:** Reusing a single `fb_pass_snap` across an entire render pass (or per shader group when overlapping draws share the same shader) caused ground/object/leaf/Sky-Island floor overlays to sample stale linear depth and flicker, while taking full `vk_exec_barrier()` + `vk_exec_pass_begin()` copies on every draw caused frame drops. Added lock-free `vk_exec_pass_pause()` / `vk_exec_pass_resume()` (with cached `VkRenderingInfo`/`VkRenderingAttachmentInfo`), per-worker lock-free `fb_local_copy`, and WAR-safe `VkImageMemoryBarrier2` transitions (`FRAGMENT_SHADER | COPY` -> `COPY` -> `FRAGMENT_SHADER`), and capped `feedback_r32_copy = 1` at `16` fresh snapshots per render pass (falling back to live `feedback_barrier` rather than stale snapshot reuse, while skipping `!cut && !blend && !own` draws). Shrines (8–14 `own=1` draws/pass) get 100% fresh snapshots (0 black squares), while dense Open-World/Sky-Island passes avoid 100+ full-screen copies with zero stale-depth flicker.
  - **`realtime = 1` steady-FPS step snapping:** Added `target_hz()` in `runtime/frame_rate.c` and snapped the 5-frame rolling average in `frame_step_present()` to `1.0 / target_hz()` when within `1.5 ms`, eliminating the 1-frame Shrine doorway emitter blink under `realtime = 1` at locked frame rates while preserving dynamic stepping on frame drops.
  - **Off-screen / occluded shadow-caster LOD pop on camera pitch (`shadow_lod_fix = 1`, game 1.4.3):** Widened the off-screen (`0x21 -> 0x1e1`) and Hi-Z occluded (`bit 5 -> 0x1e0`) shadow-cascade checks across all 12 `Model::calcLod` / inlined sites in `recomp/patches-v143.txt` (`set shadowlod TOTK_SHADOW_LOD_FIX 1`, 24 sites total) so casters in Shadow Cascades 1–3 (`20..160 m`) keep normal distance-based LOD instead of snapping to lowest LOD and dropping their cast shadows when pitching the camera down.
  - **`replay_async = 0` default:** Default `REPLAY_ASYNC` to `0` (`cfg.c`, `totk.ini.example`) to avoid an extra frame of input latency now that frame pacing is already smooth.

### 18. Align ASTC & GPU Deswizzle Chunk Sizes with Warm 8 MiB Scratch Arena (`0.5.7`)
- **Files:** `runtime/vk_astc.c`, `runtime/vk_texture.c`
- **Root Cause:** `vk_memory.c` shrunk the reusable device-local upload scratch slab (`SCR_SLAB`) from `32 MiB` to `8 MiB` in `0.5.5` for 6 GB VRAM efficiency, while `CHUNK_OUT` (`vk_astc.c`) and `DESWZ_CHUNK` (`vk_texture.c`) remained at `32 MiB`. Multi-region ASTC bursts (such as the 944-region `~10.4 MiB` texture array decoded during Ultrahand object attachment) exceeded `8 MiB`, bypassing the warm `spare_scr` arena and triggering per-call `vmaCreateBuffer`/`vmaDestroyBuffer` spikes under 6 GB VRAM pressure.
- **Fix:**
  - Lower `CHUNK_OUT` (`vk_astc.c`) and `DESWZ_CHUNK` (`vk_texture.c`) from `32 MiB` to `4 MiB` so multi-region GPU deswizzle and ASTC decode bursts reuse the warm `8 MiB` `SCR_SLAB` arena with zero per-call VRAM allocations.
  - Scale `pipe_skip = any` default per-frame wait budgets in `runtime/vk_exec_draw.c` by `fps_limit` (`12 ms` geom / `16 ms` full-screen at `<= 35 fps`, `8 ms` / `12 ms` at `40–50 fps`, `4 ms` / `12 ms` at `60+ fps`) so 30–45 fps players render `4–12 ms` new-shader geometry on frame 1 without brief missing-object blinks while staying within frame budget.

### 19. Upstream `0.5.2-rc1` (`9109efab`) Sync (`0.5.8`)
- **Files:** Upstream `v0.5.2-rc1` merge (`9109efab`, 75 commits on top of `0.5.1`) + clean conflict resolution in `runtime/cfg.c` and `runtime/vk_pipeline.c`
- **Upstream `0.5.2-rc1` Highlights Included:**
  - **VRAM mirror retry & 512 MiB system-memory floor (`#1525`, `#1273`):** Pools initially refused a VRAM mirror for headroom automatically regain mirrors once room is back (`task/mirretry`), and discrete-GPU mirrors continue down to a 512 MiB system memory floor (`task/mirror-floor`).
  - **Finer-grained `sync-ahead` waits (`task/aheadwait`):** Sync-ahead readers wait only for the specific part that wrote their range (not the whole submission), and staged mirror syncs mask past earlier values instead of waiting for an earlier frame's write-back.
  - **Uniform buffer reuse & faster descriptor skip (`task/ubbind`):** Reuses merged uniform copies while sources are unchanged (`TOTK_UB_REUSE`) and preserves descriptor build skip across equal rebinds.
  - **Reduced stall lock contention (`task/stalls`, `#681`):** Pool teardowns wait for a queue marker outside the queue lock (`TOTK_POOL_FINI_MARKER=1`), upstream `TOTK_PIPE_CACHE_LOCK=auto` / `TOTK_PIPE_SAVE_QUIET=1` integrated cleanly with our fork's `cache_copying` & menu-preferred quiet autosave, plus `waits:` telemetry.
  - **Bug & stability fixes:** `replay_async` queued texture release count fix (`#88`), discrete Intel Arc Mesa descriptor pool path (`#1226`), soft shadow slider range fix (`#1580`), 1.2.1 Autobuild Ganondorf null-pointer crash fix (`#571`), per-object motion table address-slot fix (`#1526`), mirror verify race fix, loading window translations in 8 newer languages, and menu/input/binding/playtime/installer robustness fixes.
- **Fork Patches Preserved:** All fork fixes (`#1064`, `#530`/`#1134`, `#938`, Reflex + `frame_queue=1`, `water_lod_fix`, `shadow_lod_fix`, `feedback_r32_copy`, `realtime` steady-FPS step snap, `replay_async = 0` default, `replay_workers = auto`, `fast_load`, pre-warmed `totk_xlate`, dedicated urgent GPL library workers, `lib_cv` deadlock fix, 4 MiB ASTC/deswizzle `SCR_SLAB` chunking, and FPS-aware `pipe_skip = any` budgets) remain intact and verified.

### 20. Upstream `0.5.2-rc2` (`95d97d4b`) Sync (`0.5.9`)
- **Files:** Upstream `v0.5.2-rc2` merge (`95d97d4b`, 58 commits on top of `0.5.2-rc1`) + clean conflict resolution in `runtime/cfg.c` and `totk.ini.example`
- **Upstream `0.5.2-rc2` Highlights Included:**
  - **Subgroup ops shader translator fix (`#903`, `#1322`, `#1373`, `0018-no-propagation-of-subgroup-ops.patch`):** Fixes Yunobo's ball vanishing in front of Link and diagonal shadow stripes on sunlit ground (`totk_xlate.id` updated to `fce84bf26aa7b62a`).
  - **Cheaper render-thread draw preparation (`task/rcombo` & `task/bindmerge`):** `TOTK_DRAWCUT` (default on) + fragment descriptor set reuse across draws with unchanged fragment inputs, plus experimental `bind_dirty` / `usnap_hint` / `bind_inc` improvements.
  - **Frame Generation & Upscaler fixes (`#1578`, `#1496`, `#1657`, `#1624`):** Frame generation works alongside FSR 3.1/4, with `replay_workers > 0`, and at `render_scale > 100`; motion vectors read pre-foliage scene depth when frame gen is active.
  - **Device-lost stability & diagnostics (`#1032`, `#1440`, `#1632`, `#1590`):** Freed objects outlive the present blit, upscaler resizes wait under queue lock, stuck GPU safely stops FSR/FG instead of destroying live views, and device-loss reports GPU stall duration & in-flight work.
  - **Other upstream fixes:** Grass cut map write-back fix for `grass_range > 112` (`#1653`), switched-off HD pack no longer grows texture heap (`#1670`), 1.2.1 FXAA disable fix (`#1658`), sharp whole-pixel menu font & Chinese glyph reload (`#1613`, `#1614`), ultrawide full map names/icons (`#1560`), plugin `fmov Vd.D[1]` & chained-hook fixes (`#1650`, `#1643`), `recomplaucher.json` support (`#1046`), and sorted one-key-per-line `runtime/cfg.c` tables (`#1665`).
  - **Lower RAM footprint & eliminate 45 s startup CPU spike (`TOTK_LIB_PREBUILD_KEEP = 0` + upstream `lb_start`):** Reverted `LB.keep_n` default to `0` and restored upstream's `lb_start()` filter so boot `lb_worker` only builds the 257 compute pipelines (~0.3 s) instead of re-warming all 29,516 graphics variants into the driver cache on every startup (saving ~200–300 MB RAM and eliminating the 45-second 3-thread CPU spike after launch; `Prepare Shaders` already warms the driver disk cache).

### 21. Upstream `0.5.2` (`a08476d1`) Sync (`0.5.10`)
- **Files:** Upstream `v0.5.2` merge (`a08476d1`, 26 commits on top of `0.5.2-rc2`) + clean conflict resolution in `runtime/nvn_api_cmd.c` and `runtime/vk_exec_draw.c`
- **Upstream `0.5.2` Highlights Included:**
  - **Texture slot generation bind-race fix (`task/bindrace`, `#1032`, `#1440`, `#1632`, `#1590`):** Texture slot changes publish slot generation last so concurrent readers never observe partially updated descriptors.
  - **Reflex split-frame present ID fix (`#1696`):** With Reflex enabled, every part of a split frame carries the frame's present ID.
  - **Swapchain replacement failure recovery (`#1517`):** Recovers cleanly if `vkCreateSwapchainKHR` fails while replacing an existing swapchain, plus `--probe-window` pool teardown fix (`#1518`).
  - **PC button prompts & launcher polish (`#1516`):** PC button prompts follow quoted, prefixed, and BOM keyboard bindings; installer and `recomplauncher.json` updates.
  - **Optional performance experiment switches (`task/round1204`, `docs/performance.md`):** Six group switches (`TOTK_DRAW_MEMO`, `TOTK_USNAP_FAST`, `TOTK_PIPE_KEEP`, `TOTK_PROG_TRIM`, `TOTK_BIND_FAST`, `TOTK_REC_COPY`), off by default, plus `task/maincopy` / `task/endhand` / `task/kwork` recording optimizations.
- **Fork Patches Preserved & Refined:** All fork fixes (`#1064`, `#530`/`#1134`, `#681`, `#938`, Reflex + `frame_queue=1`, `water_lod_fix`, `shadow_lod_fix`, `feedback_r32_copy`, `realtime` steady-FPS step snap, `replay_async = 0` default, `replay_workers = auto`, `fast_load = 0`, pre-warmed `totk_xlate`, dedicated urgent GPL workers + `lib_cv`, 4 MiB ASTC/deswizzle `SCR_SLAB` chunking, and `TOTK_LIB_PREBUILD_KEEP = 0` fast boot) remain intact, including `OP_CALL` propagation for async program tracking in `copy_finish()`. Tightened `pipe_skip = any` 3D geometry wait budget (`def_geom`) from `12 / 8 / 4 ms` to `3 / 3 / 2 ms` (and full-screen `def_full` to `12 ms`) so uncached geometry GPL builds hand off to background workers instead of stalling 30–50 fps frames by 11–13 ms.

### 22. Hybrid CPU P-Core Replay Workers, IDLE Background Builds & Full `--prepare-pipelines` (`0.5.11`)
- **Files:** `runtime/vk_exec.c`, `runtime/vk_pipeline.c`, `runtime/vk_exec_draw.c`, `runtime/main.c`, `pipeline-prepare.bat`, `warm-shader.bat`, `tools/generate_balanced_lod.py`, `README.md`
- **Fix:**
  - **Hybrid CPU P-core affinity for chunked replay workers (`runtime/vk_exec.c`):** Call `perf_core_thread(PCORE_REPLAY)` inside `rec_main()` so all `replay_workers` chunk-recording threads prefer P-cores on Intel hybrid CPUs instead of getting bounced onto slower E-cores under heavy draw-call loads.
  - **Throttle non-urgent background optimised pipeline builds (`runtime/vk_pipeline.c`):** Cap concurrent `A.low` monolithic rebuilds to `1` thread at `PLAT_PRIO_IDLE` during gameplay (raising to `NORMAL` immediately on `promote()`), preventing background compiles from starving `replay` or contending on the driver pipeline cache lock after fast-links.
  - **Prevent brief black-surface skips (`runtime/vk_exec_draw.c`):** Tune `pipe_skip = any` default `def_geom` wait budget to `8 ms` (`<= 50 fps`) / `5 ms` (`60+ fps`), eliminating brief black-surface timeouts on GBuffer/geometry draws while staying well within frame budget.
  - **Offline full pipeline cache builder (`--prepare-pipelines`, `pipeline-prepare.bat`, `warm-shader.bat`):** Add `totk.exe --prepare-pipelines` to rebuild all recorded `pipeline-keys.bin` graphics pipelines, prebuild the 257 compute pipelines, build all ~29,239 prepared GPL stage libraries directly into `P.cache`, and save a full `pipeline-cache.bin` (reducing in-play first-hit stage library loads from `~5–7 ms` to `~0.2–0.3 ms` in RAM).
  - **LOD generator `--preset switch2` (`tools/generate_balanced_lod.py`):** Add optional Switch 2 Edition-style draw-distance preset alongside `balanced`.

### 23. Upstream `0.5.3` (`63570a36`) Sync (`0.5.12`)
- **Files:** Upstream `v0.5.3` merge (`63570a36`, 203 commits on top of `0.5.2`) + clean conflict resolution across `README.md`, `VERSION`, `recomp/patches-v143.txt`, `runtime/cfg.c`, `runtime/frame_rate.c`, `runtime/main.c`, `runtime/romfs.c`, `runtime/vk_astc.c`, `runtime/vk_exec_draw.c`, and `runtime/vk_pipeline.c`
- **Upstream `0.5.3` Highlights Included:**
  - **Native Draw Distance scaling (`TOTK_DRAW_DISTANCE`):** Scales static actor radii in `ActorInfo.Product.*.rstbl.byml.zs` and widens the LOD middle band in `Pack/ResidentCommon.pack.zs`, automatically growing the actor heap when enabled.
  - **Monitor-locked frame pacing (`runtime/frame_rate.c`):** Exact pacing for 59.94 / 119.88 Hz monitors (e.g., 29.97 / 59.94 Hz) to prevent periodic 16.7 s cadence drops, integrated with `fast_load`.
  - **ASTC scratch banding (`TOTK_ASTC_BAND`, `runtime/vk_astc.c`):** Splits large ASTC decode regions into <= 20 MiB scratch bands while preserving our fork's direct device-local `vk_astc_record_ex` zero-copy path and 4 MiB chunking.
  - **Horse spur recovery chime fix (`TOTK_HORSE_SPUR_CHIME_FIX`, `#939`)** and optional **Exit to Desktop** in-game button (`TOTK_EXIT_BUTTONS`).
  - **Push texture-check fast path (`runtime/vk_exec_draw.c`):** Faster per-submission descriptor validation (`tp_fill`), integrated with `feedback_r32_copy` and `def_geom` 8/5 ms budgets.
  - **Lifter, runtime, audio, UI, and crash-diagnostic updates:** All 203 upstream commits from `v0.5.2` to `v0.5.3`, including `--probe-crash-host` and `--probe-crash-race`.
- **Fork Patches Preserved:** All fork fixes (`#1064`, `#530`/`#1134`, `#681`, `#938`, Reflex + `frame_queue=1`, `water_lod_fix`, `shadow_lod_fix`, `feedback_r32_copy`, `realtime` steady-FPS step snap, `replay_async = 0`, `replay_workers = auto`, P-core `rec_main` workers, `A.low` 1-thread IDLE cap, `def_geom` 8/5 ms, `fast_load`, pre-warmed `totk_xlate`, `--prepare-pipelines`, `TOTK_LIB_PREBUILD_KEEP = 0`, menu-preferred quiet autosave, and 4 MiB ASTC/deswizzle chunking) remain intact and verified.

### 24. Upstream `0.5.4` (`9cca9c9a`) Sync (`0.5.13`)
- **Files:** Upstream `v0.5.4` merge (`9cca9c9a`, 162 commits on top of `0.5.3`) + clean conflict resolution across `README.md`, `VERSION`, `runtime/cfg.c`, `runtime/frame_rate.c`, `runtime/gfx_present.c`, `runtime/vk.h`, `runtime/vk_exec_draw.c`, `runtime/vk_texture.c`, and `totk.ini.example`
- **Upstream `0.5.4` Highlights Included:**
  - **Sun shadow cascade blending (`#2019`) & inventory icon target reuse (`#368`, `TOTK_PIPE_ICON_WAIT`):** Blends the first two sun shadow cascades to reduce the moving dark band, keeps inventory icons complete when colour targets are reused, and integrates `inherit_released` with our fork's `wr_seq`/`prev_wr_seq` alias tracking.
  - **Async flip ring buffer & frame-generation pacing (`TOTK_FG_ASYNC_FLIP`):** Decouples frame-generation flip pacing from present blit submission using a ring buffer (`MAX_FLIPS`) while keeping `g_last_flip_ns` intact.
  - **Frame cap lock within 1% of refresh divisor (`#1853`) & opt-in 30 Hz cubemap/IBL divider (`TOTK_CUBEMAP_DIV`):** Integrated with `fast_load` inside `target_hz()`.
  - **Per-draw replay efficiency & batched occlusion queries (`TOTK_OQ_BATCH`):** Reduces per-draw feedback, `c0_info`, and ring-prefetch overhead, adds `stencil_writes_face()` alongside `feedback_r32_copy`, and batches occlusion query readbacks.
  - **Stability & platform improvements:** Two-stage texture OOM fallback (`vk_texture_image_fallback`, keeping `vk_headroom_hint`), DLSS LOD bias (`#2013`), FSR 3.1/4 fixes, live button prompts & auto prompt selection, optional L3+R3 overlay shortcut toggle, and Qualcomm/Intel/AMD driver fixes.
- **Fork Patches Preserved:** All fork fixes (including `senji830/totk-pc-recomp` in-game updater, `pipe_skip = any` default, `feedback_r32_copy`, `water_lod_fix`, `shadow_lod_fix`, `fast_load`, P-core `rec_main` workers, `A.low` 1-thread IDLE cap, `def_geom` 8/5 ms, `--prepare-pipelines`, `TOTK_LIB_PREBUILD_KEEP = 0`, menu-preferred quiet autosave, and 4 MiB ASTC/deswizzle chunking) remain intact.

### 25. Upstream `0.6.0-rc3` (`e7996d73`) Sync & `pipe_skip = fullscreen` Default (`0.6.0`)
- **Files:** Upstream `v0.6.0-rc3` merge (`e7996d73`, 347 commits on top of `0.5.4`) + clean conflict resolution across `VERSION`, `runtime/cfg.c`, `runtime/frame_rate.c`, `runtime/gfx_present.c`, `runtime/ui/menu.cpp`, `runtime/ui/tab_advanced.cpp`, `runtime/vk_exec.c`, `runtime/vk_exec.h`, `runtime/vk_exec_draw.c`, `runtime/vk_headroom.c`, `runtime/vk_memory.c`, `runtime/vk_pipeline.c`, `runtime/vk_texture.c`, `totk.ini.example`, and `tools/make_patched_setup.py`
- **Upstream `0.6.0-rc3` Highlights Included:**
  - **Achievements, statistics, RomFS icons & unlock sounds (`#732`, `#1795`)** plus **1.1.1 game version support** (`recomp/patches-v111.txt`).
  - **Frame generation beside DLSS**, **DAG-layered G-buffer floor decals & narrowed colour feedback barriers (`TOTK_FEEDBACK_SPLIT`, `TOTK_FEEDBACK_NARROW`, `TOTK_FEEDBACK_DEPTH_FIRST`, `TOTK_FEEDBACK_BOUNDS`)**, **LOAD_OP_CLEAR** pass clears (safely reset to `LOAD_OP_LOAD` on `vk_exec_pass_resume`), **packed single-set optimized GPL pipelines** (`build_optimized` alongside `lib_worker`), **opt-in sparse VRAM mirrors**, **streaming-target 120 ms sawtooth fix & DCC preservation**, and **staging recycle drain** in `vk_oom_release`.
  - **Unified live prompt icons** (Steam Deck / Steam Controller / binding-aware diamond), **Startup monitor selector**, **remappable menu & performance overlay shortcuts**, modular F1 menu tabs (`tab_controls.cpp`, `tab_advanced.cpp` with `replay_workers = auto`), and **upstream split swapchain lifetime lock (`g_sc_life`)** with Reflex mode-0 stall fix (preserving our `TOTK_FRAME_QUEUE` Reflex `minIntervalUs = 0` fix).
- **Default Setting Change:** Restored `pipe_skip` default to **`fullscreen`** (matching upstream `0.6.0-rc3`, instead of overriding it to `any`), while retaining our fork's FPS-aware `pipe_skip = any` wait budgets if explicitly chosen.
- **Fork Patches Preserved:** All fork fixes (`senji830/totk-pc-recomp` in-game updater, `#1064`, `#530`/`#1134`, `#681`, `#938`, Reflex + `frame_queue=1`, `water_lod_fix`, `shadow_lod_fix`, `feedback_r32_copy`, `realtime` steady-FPS step snap, `replay_async = 0`, `replay_workers = auto`, P-core `rec_main` workers, `A.low` 1-thread IDLE cap, `fast_load`, pre-warmed `totk_xlate`, `--prepare-pipelines`, `TOTK_LIB_PREBUILD_KEEP = 0`, menu-preferred quiet autosave, and 4 MiB ASTC/deswizzle chunking) remain intact and verified.

---

## Rebuilding the Patched Setup Locally

See [tools/make_patched_setup.py](tools/make_patched_setup.py) to assemble a standalone Windows `TotK-Setup` folder from this patched source tree using an existing `TotK-Setup-0.5.0-windows` folder's pinned toolchain (`python/`, `llvm/`, `bin/`, `data/`, `licenses/`, `runtime/deps/`).
