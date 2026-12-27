# 当前验收记录

## 已通过

- 浏览器原型通过 `node --check game.js`，当前包含旋转扫把、颜色快停和滚球争夺三个回合
- `Scripts/serve.mjs` 通过 `node --check`，隐藏后台启动后首页返回 HTTP 200
- `Scripts/ValidateUnrealHeadless.ps1` 使用 `-ini:Engine:[Zen]:AutoLaunch=false` 和受控 DDC 参数，可隐藏启动 UE 并检查地图进入游戏 World
- `Scripts/ValidateBrowserHeadless.mjs` 通过，真实 `game.js` 在 Node VM 中完成三回合初始化、更新与渲染路径
- UE 地图通过无界面加载检查
- 默认 GameMode 为 `BP_DuoGameMode_C`
- `Lvl_Ring3D` 成功进入游戏 World
- 隐藏运行日志通过 `getall Pawn` 列出两个 Pawn：`BP_DuoCharacter_C_0` 和 `BP_DuoCharacter_C_1`
- `ValidateUnrealRuntimeEvidence.ps1` 确认两个 `BP_DuoPlayerController_C`、两个 Enhanced Input 本地玩家和 `BP_ArenaHUD` 无编译错误
- `BP_DuoColorDirector` 已重建并放入地图，节点链包含两个本地角色的 SkeletalMesh `SetMaterial` 路径
- `ValidateDuoPlayers.ps1` 确认项目默认 GameMode、分屏设置、两个角色资产和 `BP_DuoGameMode` 到 `BP_ArenaHUD` 的绑定
- `Scripts/CaptureArenaPreview.py` 通过 SceneCapture2D 导出 `Media/ArenaPreview.png`，会重复捕获以等待材质 shader warm-up
- `Scripts/ValidateVisualState.py` 通过，检查保存的材质、灯光、三根扫把、装饰物 `NoCollision` 和两个 PlayerStart 的实际包围体清场
- `Scripts/ValidatePlayableArena.py` 通过，检查三根扫把位于圆台范围内，出生点位于安全半径内
- `Scripts/ApplyArenaVisuals.py` 已改成显式修改工具，验收截图不会再自动重新绑定已有材质
- SceneCapture 已切换为 Final Color LDR，导出的 PNG Alpha 为 255，避免聊天窗口把场景当成透明黑图
- `Scripts/ValidatePreviewQuality.ps1` 通过，检查两张截图的尺寸、透明度、亮度、色彩覆盖和红蓝角色色带，并能拦截全黑、全蓝和角色缺失样本
- `Scripts/ValidateGameplayRound.ps1` 通过，检查比分字段、KillZ 掉落边界、淘汰状态字段、胜者/结算字段和重开路径
- 平台、碰撞体、两个 PlayerStart 和三根扫把通过静态几何检查
- UE 地图检测报告为 0 个错误、0 个警告
- `PlayerBootstrap` 蓝图已经安装到地图，BeginPlay 会调用 `GameplayStatics.CreatePlayer`，ControllerId 为 1
- `BP_PlayerBootstrap.uasset` 静态包含 `ReceiveBeginPlay`、`GameplayStatics`、`CreatePlayer`、`ControllerId` 和 `bSpawnPlayerController` 节点信息
- 最新集中安装日志 `Saved/Logs/DevInstallPlayableDemo.log` 通过，四个安装步骤在同一编辑器进程内完成，Blueprint 错误数为 0，常量默认值警告数为 0
- `BP_ArenaDirector` 的掉落提交已经加上 `RoundActive` 门控，启动和重生时的无效 Pawn 不会提交回合
- `BP_ArenaHUD` 的单条 `ReceiveDrawHUD` 链包含固定回合时序的超时提交、跨回合比分、最终胜者和 `MATCH_COMPLETE` 状态显示
- `ValidateGameplayRound.ps1` 已增加 HUD 超时同步、最终结算值和导演活动回合守卫检查

## 尚未完全确认

- 预览图是编辑器 SceneCapture 视角，尚未替代玩家实际运行时的最终跟随镜头
- `Media/DuoPreview.png` 是隐藏 SceneCapture 导出的双人场景截图，使用红蓝圆柱与球体组合的静态展示代理来保证站立姿态和颜色可辨。UE 运行时角色仍沿用模板 Quinn 骨骼模型
- 浏览器版和 UE 版都具备三回合、计分和结算状态。UE 版完成双人生成、角色控制基础、动态回合状态导演、HUD 计时显示、旋转扫把和可碰撞场景。UE 地图使用 WorldSettings KillZ=-2000 作为最终销毁边界，导演 Tick 在角色低于安全高度 -500 时更新存活比分、淘汰字段和胜者文本。三轮在同一关卡内重生玩家，MatchP1Score、MatchP2Score、CompletedRounds、FinalWinner 和 MatchState 由导演维护

## 当前已知限制

- UE 三根扫把目前使用固定 `RotationRate=50`，还没有把速度随时间逐步提高接入运行时
- `RestartRound` 还是导演自定义事件，尚未绑定键盘 R 或 HUD 重开按钮。自动三回合流程可以完成
- 掉落后的下一回合仍沿用固定回合时间链，重生不会在掉落的同一帧立即发生
- HUD 的超时同步依据当前导演的固定 3 秒倒计时和 15 秒回合时序实现，没有直接 Cast 到 `BP_ArenaDirector`。如果以后调整导演时序，需要同步修改 HUD 的三个时间窗口
- 装饰球移动到外围后尚未重新启动 UE 执行完整视觉验证，当前依据是保存日志、静态包检查和本次运行证据

## 环境阻塞

- UE5.9 的 ZenServer 在当前受限环境无法启动，验收脚本通过关闭 Zen 自动启动和受控 DDC 参数完成无界面地图加载
- 当前浏览器自动化环境无法访问沙箱回环地址，因此没有追加页面截图验收
- GitHub 远端 `https://github.com/DingHaonan6/proj5.git` 的 `main` 已保留，当前游戏将推送到独立分支
