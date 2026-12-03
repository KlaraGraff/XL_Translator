# Translator

**简体中文** | [English](README.en.md)

用大模型翻译 Excel、Word、PPT、PDF 和 CAD 图纸的桌面应用，译文写回原文件格式，可输出双语对照或仅译文。支持 macOS 与 Windows。

[下载最新版本](https://github.com/KlaraGraff/XL_Translator/releases/latest)

![拖入一个文件夹，各类文件按类型列出，一次全部开始](docs/images/readme/app-batch.png)

## 支持的文件

| 文件 | 格式 | 翻译后 |
|---|---|---|
| Excel | `.xlsx` `.xls` | 双语对照或仅译文；保留单元格格式，可翻译工作表名和公式显示值 |
| Word | `.docx` `.doc` | 双语对照或仅译文；保留自动编号、表格、页眉页脚 |
| PPT | `.pptx` `.ppt` 等 | 仅译文或双语对照；译文放不下时加高文本框或缩小字号 |
| PDF 与图片 | `.pdf` `.png` `.jpg` 等 | 逐页选择方式：文字页重排或原位替换，扫描页由图像模型重绘，最后合成一份 PDF |
| CAD 图纸 | `.dxf` `.dwg` | 仅译文或双语对照；译文过长时自动缩小，不压图框和相邻文字 |
| 字幕、文本 | `.srt` `.vtt` `.ass` `.txt` `.md` | 在「扩展」中打开；字幕时间码不变 |

DWG 图纸需先在「扩展 → 组件」安装图纸转换工具；其他文件类型可通过[扩展](docs/EXTENSIONS.md)增加。

## 翻译效果

<p align="center">
  <img src="docs/images/readme/result-excel-bilingual.jpg" width="90%" alt="Excel 双语输出">
</p>
<p align="center"><sub>Excel 双语对照：每个单元格中文在上，法语在下</sub></p>

<p align="center">
  <img src="docs/images/readme/result-word-bilingual.jpg" width="55%" alt="Word 双语输出">
</p>
<p align="center"><sub>Word 双语对照：每段原文后附译文</sub></p>

<p align="center">
  <img src="docs/images/readme/result-pdf-original.jpg" width="49%" alt="PDF 原文（法语）">
  <img src="docs/images/readme/result-pdf-translated.jpg" width="49%" alt="PDF 译文（中文）">
</p>
<p align="center"><sub>PDF：左为原文（法语），右为译文（中文）</sub></p>

![CAD 平面图原图（中文）](docs/images/readme/result-cad-plan-original.jpg)

![CAD 平面图译图（法语）](docs/images/readme/result-cad-plan-bilingual.jpg)

<p align="center"><sub>CAD：上为原图（中文），下为在 AutoCAD 中打开的译图（原文在上，法语译文在下）</sub></p>

## 怎样保证译文质量

- **先读懂再翻译**：翻译前先通读文档，判断文档类型和所属专业，单独出现的短词按专业理解。
- **全文用词一致**：反复出现的词先定好译法，全文统一；手动维护的词条始终按指定译法。
- **记忆库复用**：翻译过的内容存入记忆库，下次遇到相同内容直接复用。
- **译后核对**：数字、编号、日期、人名与原文不一致的，标为需复核并写明原文；最后再通读一遍译文，改正前后不一致的地方。

## 界面

| | |
|---|---|
| ![Excel 翻译](docs/images/readme/app-excel.png) | ![PDF 与图片翻译](docs/images/readme/app-pdf.png) |
| Excel：读取后勾选文件，右侧选语言和输出方式 | PDF：逐页结果，单页可重新生成 |
| ![CAD 图纸翻译](docs/images/readme/app-cad.png) | ![任务](docs/images/readme/app-tasks.png) |
| CAD：译文写回方式在右侧设置 | 任务：多个任务同时运行，停止后可只翻剩下的部分 |

## 模型

在「设置 → 模型服务」填写服务商、模型名称和 API 密钥，测试通过即可使用。

| 类型 | 支持的服务 |
|---|---|
| 云端 | OpenAI、Claude、DeepSeek、智谱 GLM、阿里百炼、硅基流动，以及其他 OpenAI 兼容接口 |
| 本地 | Ollama、LM Studio 及其他 OpenAI 兼容的本地服务 |
| PDF 扫描页与图片 | 需要支持图像生成的模型 |

文件在本机读取和写入，只把待翻译的文字（扫描页和图片为页面图像）发给你配置的模型服务。使用本地模型时，文档不离开本机。

## 下载与安装

- macOS（Apple 芯片）：`Translator_macOS_arm64_<版本>.dmg`，要求 macOS 12.0 Monterey 及以上
- Windows（x64）：`Translator_Windows_x64_<版本>_Setup.exe`，要求 Windows 10 及以上

从[发布页](https://github.com/KlaraGraff/XL_Translator/releases/latest)下载。应用启动后会自动检查更新，可在「设置 → 更新与关于」中一键更新。

### macOS 安装与首次打开

打开 DMG，将 `Translator.app` 拖入「应用程序」。若提示「无法验证开发者」，在「系统设置 → 隐私与安全性」中选择「仍要打开」。

### Windows 安装与首次打开

运行 `Setup.exe`，安装到当前用户目录，无需管理员权限。若 SmartScreen 提示「Windows 已保护你的电脑」，选择「更多信息 → 仍要运行」。缺少 WebView2 运行时时，安装程序会自动联网安装。

<details>
<summary>校验安装包</summary>

每个安装包都附有同名的 `.sha256` 文件。

```bash
# macOS
shasum -a 256 -c Translator_macOS_arm64_<版本>.dmg.sha256
```

```powershell
# Windows：输出的哈希值应与 .sha256 文件中的一致
Get-FileHash "$env:USERPROFILE\Downloads\Translator_Windows_x64_<版本>_Setup.exe" -Algorithm SHA256
```

</details>

## 接入智能体

Translator 可作为 MCP 服务器，供 Claude Code、Cursor、Claude Desktop 等智能体调用，也可在终端用命令行翻译。在「扩展 → 智能体接入」点「复制接入说明」，发给智能体即可完成配置。手动配置和命令行用法见 [docs/MCP.md](docs/MCP.md)。

## 开发

桌面外壳用 Tauri 2（Rust），界面用 TypeScript，文档处理引擎用 Python。代码结构见[架构说明](docs/ARCHITECTURE.md)，新增文件类型见[新增翻译模块清单](docs/ADDING_A_TRANSLATION_PAGE.md)。

## 许可证

[MIT](LICENSE)
