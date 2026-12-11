# 一人一智剪辑 Skill

为科技观点口播、对话、硬件体验和单机位访谈整理的剪辑流程。

- 按原声时码梳理条件、例子、推理和结论后再剪。
- 关键接句保留完整原声，字幕跟随最终音轨。
- 真实截图、报告和演示跟随讲解，数据和出处放在画面下方。
- 封面每期按主题和平台比例独立设计。

## 用 Claude Code 调用

从 GitHub Releases 下载 `yirenyizhi-video-director-v2.0.0.zip`。解压后，把整个 `yirenyizhi-video-director` 文件夹放到 `~/.claude/skills/`，再打开 Claude Code 输入：

```text
/yirenyizhi-video-director <素材目录或任务说明>
```

规则入口见 [SKILL.md](SKILL.md)，工作表在 [templates](templates/)。本仓库提供自有工作流程、脚本和空白模板。片源与授权的 Motion 模板由使用者在本机提供。
