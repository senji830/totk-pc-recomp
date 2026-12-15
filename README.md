# TotK Recomp

> [!NOTE]
> **Patched Community Fork of [valentderah/totk-pc-recomp](https://github.com/valentderah/totk-pc-recomp)**
>
> - **Original Author & Upstream Repository:** Valiantsin Dzerakh ([@valentderah](https://github.com/valentderah)) — https://github.com/valentderah/totk-pc-recomp
> - **Base Upstream Version & Commit:** `0.5.3` ([`63570a36`](https://github.com/valentderah/totk-pc-recomp/commit/63570a36))
> - **Original License & Credits:** Preserved intact under the original [MIT License](LICENSE) (`Copyright (c) 2026 Valiantsin Dzerakh`) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) (crediting LAS Recomp, MacNativeGames, d2r-mobile, nxnative, SavageWindRecomp, Ryujinx, deko3d, hactool, RenoDX, SDL 3, Dear ImGui, AMD FidelityFX, VMA, libopus, libvpx, Zstandard, and all other upstream contributors).
> - **Patches Included in This Fork:** See [PATCHES.md](PATCHES.md) for all runtime bug fixes and smoothness improvements layered on top of upstream `0.5.3` (including `#1064`, `#530`/`#1134`, `#681`, `#938`, Reflex + `frame_queue=1`, `water_lod_fix`, `shadow_lod_fix`, `replay_workers=auto`, P-core chunked-replay workers, `fast_load`, pre-warmed `totk_xlate` children, `--prepare-pipelines`, dedicated urgent GPL library workers, 4 MiB ASTC/deswizzle scratch chunking, and FPS-aware `pipe_skip=any` wait budgets).

<p>
  <a href="../../releases/latest">Download</a> ·
  <a href="#installing">Installation Guide</a> ·
  <a href="https://discord.gg/nrUt2wD8Qv">Discord</a> ·
  <a href="https://recomplauncher.com/game/totk-pc-recomp">Get in RecompLauncher</a> ·
  <a href="https://www.donationalerts.com/r/valentderah">Support Upstream</a>
</p>

**TotK Recomp** is a static recompilation of *The Legend of Zelda: Tears of the Kingdom* (Nintendo Switch, 2023) into a native x86-64 application for Windows and Linux ([docs/architecture.md](docs/architecture.md)).

> [!IMPORTANT]
> **No game files are included.** You need your own legally obtained copy of *Tears of the Kingdom*, dumped from your own console: the base game and the 1.1.0, 1.2.1 or 1.4.3 update. Instructions for obtaining those files will not be provided.
>
> The game is built from your files on your machine, so the result contains the game. It is for your own use. Do not share it.

## Status

Early development. The game is playable on Windows and Linux; visual bugs and crashes are still expected.

Report problems as issues, following [CONTRIBUTING.md](CONTRIBUTING.md).

## Features

- Native code, not emulation
- Game updates 1.1.0, 1.2.1 and 1.4.3; 1.2.1 and 1.4.3 saves carry over between them
- Takes NSP and XCI game files, and compressed NSZ and XCZ as they are: the setup unpacks them itself
- 60 fps by default; up to 144 fps or the monitor's refresh rate (experimental)
- Custom resolutions (1080p, 2k...), supersampling and AMD FSR 1 upscaling
- NVIDIA DLSS / DLAA on RTX GPUs: the setup downloads `nvngx_dlss.dll` from NVIDIA's DLSS SDK repository
  (github.com/NVIDIA/DLSS, NVIDIA RTX SDK license) when it finds an RTX GPU; untick it in the setup to skip it
- AMD FSR 3.1 on any GPU, and AMD FSR 4 on Windows on the Radeon GPUs AMD's FSR SDK libraries support, in the same
  modes as DLSS: for FSR 4 the setup downloads AMD's signed FSR SDK libraries
  (github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK, AMD FSR SDK license), ticked by default with an AMD GPU
- HDR10 output with peak, game and HUD brightness settings
- Ultrawide monitors, 21:9 and 32:9 (2560x1080, 3440x1440, 3840x1600, 5120x2160, 3840x1080, 5120x1440, 7680x2160):
  the camera sees the whole width, the map and the loading screen fill it without bars or stretching, and the HUD sits
  at the screen's edges or in the middle 21:9 or 16:9 (`hud_width`)
- Other screen shapes from 4:3 to 32:9, each with the camera and the interface in that shape: 16:10 (Steam Deck,
  handhelds), 3:2 (Surface, Framework), 4:3 (iPads, CRT monitors) and phones (19.5:9, 20:9) for streaming; on shapes
  narrower than 16:9 the view can keep the 16:9 width (`vert_plus`, off by default)
- Anisotropic texture filtering up to 16x, for sharp ground into the distance
- In-game settings menu (F1) and performance overlay (F10)
- Play time across runs on the Game tab of the settings menu, kept in `playtime.txt` next to the saves
- Discord Rich Presence ("Playing TotK Recomp" with the play time), off by default, own application id supported
- Setup in 12 languages, in-game menu in 12 ([Languages](#languages))
- Keyboard, mouse and gamepad with remapping, rumble and gyro
- Stereo or 5.1 surround sound output
- Xbox and PlayStation button prompts: Xbox's LB, RB, LT, RT, Menu, View and A, B, X, Y, or PlayStation's ○ × △ □, L1, R1, L2, R2, Options and Share, as labelled on the button to press, with either button layout
- Shaders prepared at install instead of during play
- Mods made for emulators: unpack a mod into the `mods` folder next to `totk.exe`; switch and order them in the menu. RomFS
  mods, TKMM's merged output and ExeFS code patches (`.ips`, `.pchtxt`) work; the game rebuilds itself for code patches
  ([docs/mods.md](docs/mods.md)). HD texture packs work: the port grows the texture heap a pack asks for by itself. Tested
  with the HDPacks.com 4K Texture Pack v1.0 on 1.4.3 and 1.2.1; other packs come with no guarantee
- Atmosphère cheats: put a cheat file into a mod and switch its cheats in the menu ([docs/cheats.md](docs/cheats.md))

## Languages

The game keeps the text and voices of every language it shipped with. The port's own setup and in-game menu (F1) come
in these; both follow the Windows display language, and you can change the menu language on the Game tab. A Traditional
Chinese Windows gets the Simplified Chinese setup and menu.

| Language | Setup | In-game menu |
|---|:---:|:---:|
| English | ✅ | ✅ |
| Русский | ✅ | ✅ |
| Português (Brasil) | ✅ | ✅ |
| 简体中文 | ✅ | ✅ |
| Deutsch | ✅ | ✅ |
| Français | ✅ | ✅ |
| Español | ✅ | ✅ |
| Italiano | ✅ | ✅ |
| Nederlands | ✅ | ✅ |
| 日本語 | ✅ | ✅ |
| 한국어 | ✅ | ✅ |
| Tiếng Việt | ✅ | ✅ |

Spotted a clumsy phrase, or want your language added? The setup texts are in `installer/text/<language>.json`, the
menu texts in `runtime/ui_text.c`; open an issue or a pull request ([CONTRIBUTING.md](CONTRIBUTING.md)). Fixes from
native speakers are welcome.

## Installing

### Windows

Requirements: Windows 10 or later, an x86-64 CPU with SSE4.2 (AVX2/FMA machines get a faster build), a GPU with Vulkan 1.3 (`VK_EXT_external_memory_host` recommended: without it the game copies its memory pools and runs slower), about 36 GiB free during setup (20 GiB after).

1. Download `TotK-Setup-<version>-windows.zip` from [Releases](../../releases/latest) and unpack it.
2. Start `TotK-Setup.exe`. If SmartScreen warns about an unsigned app, choose *More info*, then *Run anyway*.
3. Pick your game files, the language and an install folder, and press *Start*. The setup builds the game once. With
   an NVIDIA RTX GPU it also downloads NVIDIA DLSS, unless you untick *Download NVIDIA DLSS*; turn DLSS on in the
   menu (F1). With *Download AMD FSR 4* ticked (the default with an AMD GPU) it downloads AMD's FSR SDK libraries;
   in the menu, pick *AMD FSR 4* as the *3D scene upscaler*.
4. Play `totk.exe` from the install folder.

### Linux

Requirements: as on Windows, plus Linux 6.7 or later and glibc 2.34 or later (Ubuntu 22.04, Debian 12, Fedora 35, SteamOS 3).

1. Download `TotK-Setup-x86_64.AppImage` from [Releases](../../releases/latest), or build it ([docs/installer.md](docs/installer.md), "Linux release").
2. Make it executable (`chmod +x TotK-Setup-x86_64.AppImage`) and start it. On a Steam Deck, do this in Desktop Mode.
3. Pick your game files, the language and an install folder, and press *Start*.
4. Play `totk` from the install folder.

The installed game checks GitHub Releases at startup. Click the notification or open **Game → Updates** to see release notes and choose Stable or Preview. Save your game before selecting **Update**. The game closes after the download and Setup starts it again after a successful update. You can also run a newer setup on the same folder. Saves and settings are kept.

Settings are in the in-game menu and in `totk.ini` ([totk.ini.example](totk.ini.example) lists every key). Controls: [docs/controls.md](docs/controls.md).

### Optional: Balanced Extended LOD Mod (Zero Game Assets Generator)

To extend world/foliage/structure draw distance smoothly without distributing any game files, this fork provides a pure-RomFS generator script ([`tools/generate_balanced_lod.py`](tools/generate_balanced_lod.py)) and a ready-to-run Windows package (`Balanced-Extended-LOD-Generator.zip` on [Releases](../../releases/latest)):

1. Download `Balanced-Extended-LOD-Generator.zip` from [Releases](../../releases/latest) and extract it into your TotK Recomp install folder (next to `totk.exe` and `build-kit/`).
2. Double-click `Generate-Balanced-Extended-LOD.bat` (or run `build-kit\python\python.exe generate_balanced_lod.py`). It reads your local `romfs/romfs.bin`, patches `DisplayRadius`/`LoadRadius` in-place, and creates `mods/Balanced Extended LOD/`.
3. Launch `totk.exe`, press **F1 → Mods**, and enable **Balanced Extended LOD** (toggle on/off anytime).

### Optional: Pre-Build Full Pipeline Cache Before Playing (`pipeline-prepare.bat` / `warm-shader.bat`)

After updating your GPU driver, clearing `pipeline-cache.bin`, or updating/relinking `totk.exe`, you can build a **full** `pipeline-cache.bin` containing all recorded pipelines (`pipeline-keys.bin`) plus all ~29,239 prepared GPL stage libraries and compute pipelines before launching the game (~15–20 seconds, reducing first-hit library load from `~5–8 ms` to `~0.2–0.3 ms` in-memory):

1. Download [`pipeline-prepare.bat`](pipeline-prepare.bat) from this repository and place it in your TotK Recomp install folder (next to `totk.exe` and `shader-prepared.bin`).
2. Double-click `pipeline-prepare.bat` (or run `totk.exe --prepare-pipelines` from a terminal).
3. Wait until it finishes (`[DONE]`), then launch `totk.exe` normally. If you only want to warm the GPU driver disk cache without growing `pipeline-cache.bin`, use [`warm-shader.bat`](warm-shader.bat) (`totk.exe --warm-shaders`) instead.

## Credits

TotK Recomp builds on the projects below. What was taken from each, with its license, is listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

- [LAS Recomp](https://github.com/peiikai/LASRecomp)
- [MacNativeGames](https://github.com/ly05010419/MacNativeGames)
- [d2r-mobile](https://github.com/jhaizhou-ops/d2r-mobile) and [nxnative](https://github.com/seedds/nxnative)
- [SavageWindRecomp](https://github.com/Revivedx/SavageWindRecomp)
- [Ryujinx](https://github.com/Ryujinx/Ryujinx)
- [deko3d](https://github.com/devkitPro/deko3d)
- [hactool](https://github.com/SciresM/hactool)
- [SDL 3](https://libsdl.org), [Dear ImGui](https://github.com/ocornut/imgui), [AMD FSR 1](https://github.com/GPUOpen-Effects/FidelityFX-FSR), [Vulkan Memory Allocator](https://github.com/GPUOpen-LibrariesAndSDKs/VulkanMemoryAllocator), [libopus](https://opus-codec.org), [libvpx](https://chromium.googlesource.com/webm/libvpx), [Zstandard](https://github.com/facebook/zstd)
- [Switchbrew](https://switchbrew.org) and the Switch homebrew community

## License

The project's own code is under the [MIT License](LICENSE); third-party code keeps its own license ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)). The license grants nothing for Nintendo's game.

TotK Recomp is an independent, non-commercial fan project, not affiliated with or endorsed by Nintendo. *The Legend of Zelda*, *Tears of the Kingdom* and *Nintendo Switch* are trademarks of Nintendo.

## Building from source

[docs/building.md](docs/building.md) lists the toolchain and the steps. Everything the build writes stays under `build\` and `generated\`, which git ignores; run `tools/check_content.py` before a commit. Testers: [docs/tester-guide.md](docs/tester-guide.md).

Most of the code and documentation is written by AI coding agents (Claude Code) under the maintainer's direction; the maintainer plays every build and decides what is merged. [AGENTS.md](AGENTS.md) holds the rules they work under.
