# GPT-SoVITS 日语角色与情绪参考库

在普通版和快速版推理 WebUI 中按角色、情绪选择日语参考音频。选择后自动填入音频、对应文本和参考语言。可按角色自动切换 v2Pro 权重。

**[下载 v1.1 安装包](https://github.com/blackmilkysky-sudo/GPT-SoVITS-ReferenceLibrary/releases/download/v1.1/GPT-SoVITS_ReferenceLibrary_v1.1.zip)** · [详细使用说明](ReferenceLibrary/使用说明.txt)

## v1.1 更新与升级说明

- 选择角色时自动查找 `GPT_weights_v2Pro/<ID>_full-e15.ckpt` 和 `SoVITS_weights_v2Pro/<ID>_full_e8_s数字.pth`。只有完整且唯一的一对权重才会触发切换。请等模型加载完成后再合成。匹配失败会提示并保留原模型，仅切换参考音。
- 内置 11 个角色名到 ID 的映射，自建角色可用英文 ID 命名文件夹。新增权重后请先刷新模型路径。
- 支持无参考文本的模型在选择中文目标时默认开启该选项，选择日文时关闭。只换情绪会保留手动设置。
- 从 v1.0 升级时，关闭推理进程，用旧版卸载脚本恢复页面，再放入新版检查兼容性并安装。卸载保留参考音频库。

## 安装与使用

1. 确认 GPT-SoVITS 已能正常推理，关闭推理进程。解压后将整个 `ReferenceLibrary` 文件夹放在 `webui.py` 旁。
2. Windows 用户先双击 `检查兼容性.bat`，通过后再运行 `安装.bat`。安装在本地完成，无需重新训练。
3. 在项目根目录的 `参考音频库` 中按角色建文件夹。每个情绪放一段 3～10 秒的 WAV 和同名 UTF-8 文本，文本只写录音中的日语原文。

```
参考音频库/
└── 示例角色/
    ├── 01_平静.wav
    ├── 01_平静.txt
    ├── 02_开心.wav
    └── 02_开心.txt
```

4. 重启推理页面，选择角色和情绪，确认权重加载正确。新增样本后点击「刷新参考库」。默认选中文件名排序第一的样本。

**隐私提醒** 共享 WebUI 时，访问者也能选择库内音频。安装包不含模型、录音或角色台词。

## 兼容性与卸载

已验证 [GPT-SoVITS 6d51ffc](https://github.com/RVC-Boss/GPT-SoVITS/tree/6d51ffceafbf240145619af4c92408a6e54b7924) 和 Gradio 4.44.1。其他版本请先检查兼容性，源码结构检查通过仍需实际试用。

升级上游前建议关闭推理进程，运行 `卸载.bat`。请保留项目根目录的 `.reference-library-backup-v1` 备份。卸载会保留参考音频库。

本项目是独立的第三方补丁，采用 [MIT 许可证](LICENSE)。
