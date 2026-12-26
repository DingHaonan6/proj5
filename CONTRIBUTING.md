# 贡献指南

本项目包含浏览器原型和 Unreal Engine 5.9 两条实现轨道。每个改动都需要明确影响的轨道，并选择对应的验证方式。

## 开始前

1. 先建立或认领一个 Issue，写清目标、范围和验收条件。
2. 从 `main` 更新本地代码。
3. 创建一个只服务于该 Issue 的短分支。

```powershell
git switch main
git pull --ff-only
git switch -c feat/123-round-countdown
```

分支名使用 `feat/`、`fix/`、`chore/` 或 `docs/` 加 Issue 编号和短描述。

## 提交和评审

提交信息使用 Conventional Commits，例如 `feat: add round countdown`、`fix: keep player on ring` 或 `test: cover browser round setup`。

Pull Request 必须关联 Issue，并填写模板中的变更范围、风险、回滚方式和验证结果。至少一名成员评审后才能合并。地图、蓝图、输入、碰撞和材质改动需要附上运行截图或短视频，并列出所有变更的资产路径。

合并采用 squash merge，合并后删除短分支。`main` 只接受 Pull Request，不直接推送。

## 本地验证

在提交前运行统一检查入口。

```powershell
powershell -ExecutionPolicy Bypass -File Scripts/ValidateBrowser.ps1
```

它会检查 JavaScript 语法、三回合 headless 路径和静态服务器首页的 HTTP 200。也可以单独运行：

```powershell
node --check game.js
node Scripts/ValidateBrowserHeadless.mjs
```

涉及 Unreal 资产时，在安装 UE5.9 的机器上补充运行：

```powershell
powershell -ExecutionPolicy Bypass -File Scripts/ValidateUnrealHeadless.ps1
```

如果当前机器没有 UE5.9，必须在 PR 中标记 UE 验收为 `blocked`，并记录待补验 Issue。发布前不能跳过这项验收。

## 资产和工作区

- `Saved/`、`Intermediate/`、`DerivedDataCache/`、`Binaries/` 和本地日志不能提交。
- 二进制资产必须保留在正确的 `Content/MutualNoYield` 子目录，PR 描述中写明变更目的和验证地图。
- 不要在脏工作区执行最终验收。提交前运行 `git status --short`，确认没有临时文件或无关改动。
- 只把一个目标需要的改动放入同一个 PR。重构、清理和功能需求分开提交。

## 完成定义

Issue 的验收条件全部通过、代码和资产已纳入版本控制、自动检查通过、必要的 UE 验收完成、评审意见已处理，并且文档或验收记录已同步更新后，Issue 才能关闭。
