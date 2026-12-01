# Piggy Cursors 🐷

一套用于 macOS 的二维小猪鼠标指针素材与静态主题，通过 [Mousecape-swiftUI](https://github.com/sdmj76/Mousecape-swiftUI) 导入和应用。

**v0.5 是首个准备上传的版本：15 款已确认素材，13 种可映射的系统状态，全部为静态图。** 手写和候选选择作为补充素材提供，不占用其他系统状态。

![15 款小猪素材的浅色、深色和尺寸预览](previews/piggy-cursors-v0.5.png)

## 下载

- [v0.5 完整压缩包](dist/piggy-cursors-v0.5.zip)：三个尺寸的主题、预览、使用说明及两张补充素材。
- [48 pt 主题（建议先试用）](themes/v0.5/piggy-cursors-v0.5-48pt.cape)
- [32 pt 主题](themes/v0.5/piggy-cursors-v0.5-32pt.cape)
- [64 pt 主题](themes/v0.5/piggy-cursors-v0.5-64pt.cape)
- [SHA-256 校验文件](dist/SHA256SUMS-v0.5.txt)

目前文件已在本地生成，尚未上传到 GitHub 或发布 Release。上传后，在 GitHub 文件页选择 **Download raw file** 下载，不要保存网页。

## 安装与恢复默认

1. 下载并打开 [Mousecape-swiftUI v1.2.0](https://github.com/sdmj76/Mousecape-swiftUI/releases/tag/Swift_v1.2.0) 的 Mousecape.app。
2. 点击“导入 Cape”，选择一个尺寸的主题包。
3. 在主题库选择 **Piggy Cursors v0.5**，点击“应用”。
4. 暂停使用时选择 **文件 → 重置为系统光标**，或按 **⌘R**。

三个尺寸的标识独立，可以同时导入。pt 是整张透明画布的逻辑尺寸，实际图案略小；每种尺寸均提供 1×、2× 图像。32 pt 遮挡较少，48 pt 较均衡，64 pt 更显眼。

使用的是 sdmj76 的 SwiftUI 版本，并非旧版 Mousecape 1813。详细步骤和卸载说明见[使用说明](docs/USAGE.md)。

## 包含哪些状态

系统主题覆盖普通选择、帮助选择、后台运行、忙碌、精确选择、文本选择、不可用、垂直调整、水平调整、两个对角方向调整、移动及链接选择，共 **13 种图案、35 个系统指针条目**。

后台运行和忙碌均为单帧图像，没有循环动画；只在应用或系统实际请求相应指针时出现。

[手写](assets/source/handwriting.png)和[候选选择](assets/source/alternate.png)保留在素材中，完整压缩包的 extras 目录也提供这两张图。加载器 v1.2.0 的[状态表](https://github.com/sdmj76/Mousecape-swiftUI/blob/Swift_v1.2.0/Mousecape/mousecloak/MCDefs.m)未列出这两个独立状态，因此本版未给它们指定系统映射。15 款素材不代表 macOS 会自动触发 15 种样式。

## 验证范围

- 15 张源图均为用户确认的定稿；垂直调整采用用户指定恢复版。
- 三个尺寸的包均完成解析、状态映射、透明通道、1× / 2× 图片和热点换算检查。
- 非正方形素材只补透明边，不拉伸或重画。
- 结果与源图哈希记录见[构建检查报告](assets/validation-v0.5.json)。
- **v0.5 尚未进行实机导入和应用验证。** 各状态触发、点击定位、窗口边缘和边角的调整手感仍需试用。

此前已在 macOS 27.2.1（26B131）、Apple Silicon、Mousecape-swiftUI v1.2.0 环境中验证加载器导入、实际替换和恢复默认流程；这些历史结果不能代替 v0.5 的逐状态验证。

## 素材与构建

- assets/source/：15 张定稿 PNG。
- assets/cursors/：15 款图案的 32、48、64 pt 及 1× / 2× PNG。
- assets/theme.json：状态映射、源图定位点和尺寸配置。
- assets/provenance.json：定稿来源、哈希及内置 image_gen 提示词。
- assets/mapping-source.json：核对过的加载器状态表与源码标识。
- themes/v0.5/：三个可导入的主题文件。
- previews/：当前版本总览。
- dist/：分发压缩包及校验文件。

使用 Python 3.10 或更新版本：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/build_theme.py
.venv/bin/python scripts/verify_theme.py
```

构建过程只补透明边、缩放、设置热点及打包，不调用图像生成服务。只有已知系统状态会写入主题；两款补充素材仍会生成所有尺寸的 PNG。旧主题、被退回的试稿和临时预览已从发布目录清理。

## 来源与授权

图案依据用户提供的第三方二维参考，通过内置 image_gen 重绘并逐组确认。参考原图和裁切图仅在本地用于对照，不纳入上传或分发包。来源和授权状态见 [CREDITS.md](CREDITS.md)；本仓库尚未指定开源许可证。

[版本说明](docs/RELEASE-v0.5.md) · [造型指南](assets/character-guidelines.md)
