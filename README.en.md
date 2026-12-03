# Translator

[简体中文](README.md) | **English**

A desktop app that translates Excel, Word, PowerPoint, PDF and CAD drawings with large language models. Translations are written back into the original file format, either bilingual or translation only. Available for macOS and Windows.

[Download the latest release](https://github.com/KlaraGraff/XL_Translator/releases/latest)

![Drop a folder: files are listed by type and started together](docs/images/readme/app-batch.png)

## Supported files

| File | Formats | After translation |
|---|---|---|
| Excel | `.xlsx` `.xls` | Bilingual or translation only; cell formatting kept; sheet names and formula values can be translated |
| Word | `.docx` `.doc` | Bilingual or translation only; automatic numbering, tables, headers and footers kept |
| PowerPoint | `.pptx` `.ppt` and more | Translation only or bilingual; text boxes grow or the font shrinks when text does not fit |
| PDF and images | `.pdf` `.png` `.jpg` and more | Method chosen per page: text pages reflowed or replaced in place, scanned pages redrawn by an image model, then merged into one PDF |
| CAD drawings | `.dxf` `.dwg` | Translation only or bilingual; long text shrinks to stay inside frames and clear of nearby text |
| Subtitles, text | `.srt` `.vtt` `.ass` `.txt` `.md` | Turned on under Extensions; subtitle timecodes unchanged |

DWG drawings need the drawing converter, installed under Extensions → Components. Other file types can be added through [extensions](docs/EXTENSIONS.md).

## Results

<p align="center">
  <img src="docs/images/readme/result-excel-bilingual.jpg" width="90%" alt="Excel bilingual output">
</p>
<p align="center"><sub>Excel, bilingual: Chinese above, French below in each cell</sub></p>

<p align="center">
  <img src="docs/images/readme/result-word-bilingual.jpg" width="55%" alt="Word bilingual output">
</p>
<p align="center"><sub>Word, bilingual: each paragraph followed by its translation</sub></p>

<p align="center">
  <img src="docs/images/readme/result-pdf-original.jpg" width="49%" alt="PDF original (French)">
  <img src="docs/images/readme/result-pdf-translated.jpg" width="49%" alt="PDF translation (Chinese)">
</p>
<p align="center"><sub>PDF: original (French) on the left, translation (Chinese) on the right</sub></p>

![CAD floor plan, original (Chinese)](docs/images/readme/result-cad-plan-original.jpg)

![CAD floor plan, translated (French)](docs/images/readme/result-cad-plan-bilingual.jpg)

<p align="center"><sub>CAD: original (Chinese) above; below, the translated drawing opened in AutoCAD (original above, French below)</sub></p>

## Translation quality

- **Read first**: before translating, the model reads the document to tell its type and field, so short terms are understood in that field.
- **Consistent terms**: recurring terms get one translation for the whole document; entries you maintain always use your translation.
- **Translation memory**: translated content is stored and reused the next time it appears.
- **Checks after translation**: numbers, codes, dates and names that differ from the original are marked for review with the original shown; a final read-through fixes inconsistencies.

## Interface

| | |
|---|---|
| ![Excel](docs/images/readme/app-excel.png) | ![PDF and images](docs/images/readme/app-pdf.png) |
| Excel: pick files, choose languages and output on the right | PDF: results per page; any page can be regenerated |
| ![CAD drawings](docs/images/readme/app-cad.png) | ![Tasks](docs/images/readme/app-tasks.png) |
| CAD: write-back options on the right | Tasks: run several at once; a stopped task can finish only what is left |

## Models

Enter the provider, model name and API key under Settings → Models, then test the connection.

| Type | Services |
|---|---|
| Cloud | OpenAI, Claude, DeepSeek, Zhipu GLM, Alibaba Bailian, SiliconFlow and other OpenAI-compatible APIs |
| Local | Ollama, LM Studio and other OpenAI-compatible local servers |
| Scanned PDF pages and images | A model that can generate images |

Files are read and written on your computer. Only the text to translate (page images for scans and pictures) is sent to the model service you configure. With a local model, documents never leave your computer.

## Download and install

- macOS (Apple silicon): `Translator_macOS_arm64_<version>.dmg`, macOS 12.0 Monterey or later
- Windows (x64): `Translator_Windows_x64_<version>_Setup.exe`, Windows 10 or later

Download from the [releases page](https://github.com/KlaraGraff/XL_Translator/releases/latest). The app checks for updates on launch and updates itself from Settings → Updates & about.

### macOS

Open the DMG and drag `Translator.app` into Applications. If macOS says the developer cannot be verified, choose Open Anyway under System Settings → Privacy & Security.

### Windows

Run `Setup.exe`. It installs for the current user and needs no administrator rights. If SmartScreen shows "Windows protected your PC", choose More info → Run anyway. If the WebView2 runtime is missing, the installer downloads it.

<details>
<summary>Verify the download</summary>

Each installer comes with a `.sha256` file of the same name.

```bash
# macOS
shasum -a 256 -c Translator_macOS_arm64_<version>.dmg.sha256
```

```powershell
# Windows: the hash should match the one in the .sha256 file
Get-FileHash "$env:USERPROFILE\Downloads\Translator_Windows_x64_<version>_Setup.exe" -Algorithm SHA256
```

</details>

## AI agents

Translator works as an MCP server for Claude Code, Cursor, Claude Desktop and other agents, and as a command-line tool. Under Extensions → Agent access, click Copy setup instructions and send them to your agent. Manual setup and command-line use: [docs/MCP.md](docs/MCP.md).

## Development

The desktop shell uses Tauri 2 (Rust), the interface TypeScript, and the document engine Python. See the [architecture notes](docs/ARCHITECTURE.md) and the [checklist for adding a file type](docs/ADDING_A_TRANSLATION_PAGE.md).

## License

[MIT](LICENSE)
