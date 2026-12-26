# 当前验收记录

## 已通过

- 浏览器原型通过 `node --check game.js`，当前包含旋转扫把、颜色快停和滚球争夺三个回合
- `Scripts/serve.mjs` 通过 `node --check`，隐藏后台启动后首页返回 HTTP 200
- `Scripts/ValidateUnrealHeadless.ps1` 已固定使用 `-DDC=InstalledNoZenLocalFallback -DDC-ForceMemoryCache`，可隐藏启动 UE 并检查地图进入游戏 World
- `Scripts/ValidateBrowserHeadless.mjs` 通过，真实 `game.js` 在 Node VM 中完成三回合初始化、更新与渲染路径
- UE 地图通过无界面加载检查
- 默认 GameMode 为 `BP_ThirdPersonGameMode_C`
- `Lvl_Ring3D` 成功进入游戏 World
- 隐藏运行日志通过 `getall Pawn` 列出两个 Pawn：`BP_ThirdPersonCharacter_C_0` 和 `BP_ThirdPersonCharacter_C_1`
- `Scripts/CaptureArenaPreview.py` 通过 SceneCapture2D 导出 `Media/ArenaPreview.png`，画面确认平台、橙色低扫把、紫色高扫把和紫色外沿可见
- 平台、碰撞体、两个 PlayerStart 和两根扫把通过静态几何检查
- UE 地图检测报告为 0 个错误、0 个警告
- `PlayerBootstrap` 蓝图已经安装到地图，BeginPlay 会调用 `GameplayStatics.CreatePlayer`，ControllerId 为 1
- `BP_PlayerBootstrap.uasset` 静态包含 `ReceiveBeginPlay`、`GameplayStatics`、`CreatePlayer`、`ControllerId` 和 `bSpawnPlayerController` 节点信息

## 尚未完全确认

- 预览图是编辑器 SceneCapture 视角，尚未替代玩家实际运行时的最终跟随镜头
- UE 目前仍使用第三人称模板 GameMode，完整的回合结算、扫把命中和 UI 还在开发中

## 环境阻塞

- UE5.9 的 ZenServer 在当前受限环境无法启动，验收脚本通过关闭 Zen 自动启动并使用内存 DDC 完成无界面地图加载
- 当前浏览器自动化环境无法访问沙箱回环地址，因此没有追加页面截图验收
- GitHub 远端 `https://github.com/DingHaonan6/proj5.git` 的 `main` 已保留，当前游戏将推送到独立分支
