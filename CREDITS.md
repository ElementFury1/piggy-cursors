# 素材来源与授权状态

Piggy Cursors 是独立的小猪鼠标指针项目，与 Google、Mousecape 及 Mousecape-swiftUI 没有从属或授权关系。

## 图像

用户提供了一张含 15 种小猪指针的总览图，以及若干从小红书收集的参考图片。当前定稿通过内置 image_gen 参考重绘，并由用户分组确认；垂直调整使用用户再次提供并指定恢复的图片。

原始参考的作者及公开分发授权尚未确认。AI 重绘和用户确认不构成原作者授权声明。第三方参考原图及裁切图仅在本地保留，不随仓库上传或分发压缩包提供。

定稿来源编号、文件哈希和生成提示词保存在 assets/provenance.json。代码和图像目前尚未指定开源许可证；这里不将上游项目或原始参考作者的权利转授给使用者。

## 加载工具与格式参考

- Mousecape-swiftUI：https://github.com/sdmj76/Mousecape-swiftUI
- 原版 Mousecape：https://github.com/alexzielenski/Mousecape
- 状态映射依据：Mousecape-swiftUI 的 Swift_v1.2.0 标签下 Mousecape/mousecloak/MCDefs.m，文件标识 3bdcfecdd1f09ae331b136692c261beec1ab14fa。

项目使用这些工具的公开格式和状态名称，没有将加载器二进制或完整上游源码打入分发包。
