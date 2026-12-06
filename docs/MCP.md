# 接入智能体 / AI agents

> **现行文档** · 管：给用户看的智能体接入办法 · 对应代码：`cli/`、`ui/src/views/mcp.ts`

**简体中文** | [English](#english)


Translator 可作为 MCP 服务器，供 Claude Desktop、Claude Code、Cursor 等智能体调用：智能体可查询支持的文件类型、扫描文件、发起翻译、查看进度并取得结果文件的路径。同一程序也可在终端以命令行使用。Translator 打开时，任务显示在任务页；未打开时，翻译引擎在后台运行，结束后自动退出。模型、语言和翻译参数沿用应用中的设置，使用前需先在应用中完成模型配置。译文写入原文件旁的新文件夹，原文件不会被修改。

最简单的接入方式：打开应用侧栏的「扩展」页，进入「智能体接入」页签，点击「复制接入说明」，粘贴并发送给智能体，由它完成配置；按提示重新启动智能体后即可使用。以下为手动配置方法。



翻译引擎的位置：

- macOS：`/Applications/Translator.app/Contents/Resources/sidecar/translator-sidecar/translator-sidecar`
- Windows：`C:\Users\<用户名>\AppData\Local\Translator\sidecar\translator-sidecar\translator-sidecar.exe`

「智能体接入」页签的「高级」中显示本机的实际路径，配置和命令可直接复制。以下示例使用 macOS 路径；Windows 路径写入 JSON 时，需将每个 `\` 写作 `\\`。配置文件中已有其他服务时，将 `translator` 一项加入现有的 `mcpServers` 即可。

**Claude Desktop**：在「Settings → Developer → Edit Config」中打开 `claude_desktop_config.json`（macOS 位于 `~/Library/Application Support/Claude/`，Windows 位于 `%APPDATA%\Claude\`），加入以下内容后重新启动 Claude Desktop。

```json
{
  "mcpServers": {
    "translator": {
      "command": "/Applications/Translator.app/Contents/Resources/sidecar/translator-sidecar/translator-sidecar",
      "args": ["mcp"]
    }
  }
}
```

**Claude Code**：在终端中执行以下命令，对所有项目生效；如仅用于某个项目，可将上面的 JSON 保存为该项目根目录下的 `.mcp.json`。

```bash
claude mcp add --scope user translator -- /Applications/Translator.app/Contents/Resources/sidecar/translator-sidecar/translator-sidecar mcp
```

**Cursor**：将上面的 JSON 保存为 `~/.cursor/mcp.json`（对所有项目生效；Windows 为 `%USERPROFILE%\.cursor\mcp.json`），或项目中的 `.cursor/mcp.json`。

**命令行**：带子命令运行同一程序即可，例如将一个文件译为法语并等待完成：

```bash
"/Applications/Translator.app/Contents/Resources/sidecar/translator-sidecar/translator-sidecar" translate ~/Documents/检查表.xlsx --to fr --wait
```

`--help` 列出全部子命令（`types`、`scan`、`translate`、`status`、`stop`、`mcp`）；`translate --dry-run` 仅列出将翻译的文件和需要确认的事项，不发起翻译。在 Windows PowerShell 中，带引号的路径前需加 `&`。


<a id="english"></a>

## English


Translator can act as an MCP server for agents such as Claude Desktop, Claude Code and Cursor. An agent can list the supported file types, scan files, start a translation, check its progress and retrieve the paths of the output files. The same program can also be used from a terminal. While Translator is open, tasks appear on the Tasks page; otherwise the translation engine runs in the background and exits when done. Models, languages and translation options follow the application settings, so a model service must be configured in the application first. Translations are written to a new folder next to the source files, and the source files are never modified.

The simplest way to connect: open the Extensions page from the sidebar, go to the Agent access tab, click Copy setup instructions, and paste them into a message to the agent, which completes the setup itself. Restart the agent if prompted, and it is ready to use. Manual setup is described below.


Location of the translation engine:

- macOS: `/Applications/Translator.app/Contents/Resources/sidecar/translator-sidecar/translator-sidecar`
- Windows: `C:\Users\<user name>\AppData\Local\Translator\sidecar\translator-sidecar\translator-sidecar.exe`

The Advanced section of the Agent access tab shows the actual path on the computer, with the configuration and command ready to copy. The examples below use the macOS path. When a Windows path is written in JSON, each `\` must be written as `\\`. If the configuration file already lists other servers, add the `translator` entry to the existing `mcpServers`.

**Claude Desktop**: open `claude_desktop_config.json` from Settings → Developer → Edit Config (located in `~/Library/Application Support/Claude/` on macOS and `%APPDATA%\Claude\` on Windows), add the following and restart Claude Desktop.

```json
{
  "mcpServers": {
    "translator": {
      "command": "/Applications/Translator.app/Contents/Resources/sidecar/translator-sidecar/translator-sidecar",
      "args": ["mcp"]
    }
  }
}
```

**Claude Code**: run the following command in a terminal to make Translator available in all projects. To use it in a single project only, save the JSON above as `.mcp.json` in the project root.

```bash
claude mcp add --scope user translator -- /Applications/Translator.app/Contents/Resources/sidecar/translator-sidecar/translator-sidecar mcp
```

**Cursor**: save the JSON above as `~/.cursor/mcp.json` (all projects; `%USERPROFILE%\.cursor\mcp.json` on Windows) or as `.cursor/mcp.json` in a project.

**Command line**: run the same program with a subcommand. For example, to translate a file into French and wait for it to finish:

```bash
"/Applications/Translator.app/Contents/Resources/sidecar/translator-sidecar/translator-sidecar" translate ~/Documents/checklist.xlsx --to fr --wait
```

`--help` lists all subcommands (`types`, `scan`, `translate`, `status`, `stop`, `mcp`). `translate --dry-run` only lists the files that would be translated and any confirmations required, without starting a translation. In Windows PowerShell, prefix a quoted path with `&`.

