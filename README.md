# 互不相让

## Unreal Engine 5 版本

当前工程使用 Unreal Engine 5.9，入口文件是 `MutualNoYield.uproject`。

- 默认地图是 `Lvl_Ring3D`
- 第一版采用单个平整圆形平台，优先验证移动、跳跃和扫把对抗
- 内侧有紫色安全边缘和深色落下区域
- 场景包含低位、中位、高位三根旋转扫把蓝图实例
- UE5 版本当前是一关可运行的本地双人三回合玩法，浏览器版保留同一套三回合规则原型
- `BP_DuoCharacter`、`BP_DuoPlayerController` 和 `BP_DuoGameMode` 已接入地图
- `BP_DuoColorDirector` 已放入地图，BeginPlay 会给两个本地角色应用红蓝队伍材质
- `BP_ArenaHUD` 已接入 `BP_DuoGameMode`，显示标题、回合状态、双方颜色、当前得分、跨回合累计与最终结算提示
- HUD 的跨回合累计包含三轮固定时序的超时提交，第三轮结束后会显示最终胜者和 `MATCH_COMPLETE`
- `BP_ArenaDirector` 已放入地图，BeginPlay 会自动串起三轮 COUNTDOWN、ROUND_ACTIVE 和 ROUND_OVER_TIMEOUT。每轮在同一关卡内重生两名玩家，累计 `MatchP1Score`、`MatchP2Score` 和 `CompletedRounds`，第三轮写入 `FinalWinner` 与 `MatchState=MATCH_COMPLETE`。它还提供 `RestartRound` 自定义事件用于手动重置
- 地图已加入 `PlayerBootstrap`，在 BeginPlay 时创建第二个本地玩家
- 地图视觉资产已经保存到 `Lvl_Ring3D`，`Scripts/ApplyArenaVisuals.py` 只作为显式的场景修改工具，不在验收截图阶段重复改材质
- 出生点会固定在对角安全区，装饰物和出生台保持 `NoCollision`，扫把包围体会避开出生区

UE5 资产位于 `Content/MutualNoYield`，编辑器脚本位于 `Scripts`。当前地图可用 `Scripts/SimplifyArena.py` 重建为最小可玩平台。

浏览器版仍保留在根目录，可直接打开 `index.html` 预览双人规则原型。

开发分工和验收标准记录在 `DEVELOPMENT_PLAN.md`。

工程流程、分支约定、评审清单和完成定义记录在 `ENGINEERING_PROCESS.md` 与 `CONTRIBUTING.md`。浏览器改动可以先运行统一检查入口：

```powershell
powershell -ExecutionPolicy Bypass -File Scripts/ValidateBrowser.ps1
```

## UE5 运行验证

已经用 `UnrealEditor-Cmd.exe -game` 验证 `Lvl_Ring3D` 能进入游戏世界，使用的 GameMode 是 `BP_DuoGameMode_C`。当前地图包含两个 `BP_DuoCharacter`、两个本地 PlayerController、两个 PlayerStart 和三根 `BP_RotatingSweeper`。

隐藏验收可以执行 `powershell -ExecutionPolicy Bypass -File Scripts/ValidateUnrealHeadless.ps1`。脚本会关闭 Zen 自动启动，使用受控 DDC 参数，并检查地图进入 World、两个运行时 Pawn、`ArenaDirector` 以及双人 Bootstrap 资产。导演资产本身可以用 `powershell -ExecutionPolicy Bypass -File Scripts/ValidateArenaDirector.ps1` 检查。

角色、HUD 和运行时证据可以分别执行 `powershell -ExecutionPolicy Bypass -File Scripts/Dev.ps1 -Task duo`、`powershell -ExecutionPolicy Bypass -File Scripts/Dev.ps1 -Task hud` 和 `powershell -ExecutionPolicy Bypass -File Scripts/ValidateUnrealRuntimeEvidence.ps1`。完整安装优先执行 `powershell -ExecutionPolicy Bypass -File Scripts/Dev.ps1 -Task install_demo`，它只启动一次编辑器。完整检查可以执行 `powershell -ExecutionPolicy Bypass -File Scripts/Dev.ps1 -Task demo -TimeoutSeconds 300`。

场景预览图位于 `Media/ArenaPreview.png`，双人场景截图位于 `Media/DuoPreview.png`。当前画面包含三根不同高度的旋转扫把、红蓝出生标记、黄色外圈装饰、保存的灯光背景和红蓝展示角色。截图使用圆柱与球体组合的静态展示代理，避免编辑器捕获时的角色动画状态影响验收。实际地图运行仍使用 `BP_DuoCharacter` 的 Quinn 骨骼角色。

截图流程会执行 `Scripts/ValidatePreviewQuality.ps1`，检查尺寸、透明度、亮度、饱和色覆盖和红蓝角色色块，避免全黑、全蓝或角色缺失的截图进入提交。

要查看 UE5 画面时，打开项目后直接运行默认地图即可。当前项目没有提交打包文件，运行需要本机 UE5.9。

UE5 当前支持两个本地手柄分别控制两个角色，按连接顺序分配给 P1 和 P2。两个手柄都可用左摇杆移动、A 跳跃、B 蹲下。P1 的 WASD 和空格键模板映射仍然保留，P2 的方向键、Enter 和右 Shift 已加入本地输入上下文作为键盘备用方案。由于 UE5.9 的 Python 接口无法稳定地给单个 LocalPlayer 动态挂载新的 Enhanced Input 子系统，上述键盘动作会由两个本地玩家共享接收，试玩时使用 P1 手柄或 WASD 与 P2 键盘组合最稳定。`BP_ArenaDirector` 已提供 COUNTDOWN、ROUND_ACTIVE、ROUND_OVER_TIMEOUT、ROUND_OVER_ELIMINATION 和 MATCH_COMPLETE 状态、倒计时变量、KillZ 掉落边界、同场景重生和 `RestartRound` 重开事件。角色低于安全高度 -180 时，导演 Tick 会实时投影存活比分、掉落淘汰和胜者文本，并在三轮流程中累计 Match 分数。WorldSettings KillZ=-2000 负责最终销毁掉落角色。

当前已知限制是 `RestartRound` 还没有绑定键盘 R 或 HUD 按钮，自动三回合链可以完成结算。掉落后的重生沿用固定回合时间链，不会在掉落同一帧立即重生。HUD 超时同步跟随当前 3 秒倒计时和 15 秒回合时序，若以后调整导演时序，需要同步调整 HUD 时间窗口。扫把已经改为 `BaseSpeed + GameTime * Acceleration` 的逐帧加速，杆体碰撞已启用 `OnComponentHit` 和角色推力反馈，地图中心也加入了与三根杆高度对应的可见轴心和护环。

proj3 的本地双人小游戏合集原型，当前包含三个回合。

- **旋转扫把**：在立体竞技台上躲避高低扫把，低杆跳起，高杆蹲下。
- **颜色快停**：记住目标颜色，在地板下沉前站到正确颜色上。
- **滚球争夺**：把中央滚球推进对方颜色的球门，先到三分或时间结束结算。

## 运行

项目没有构建依赖，使用项目自带的 Node 静态服务器即可。推荐在项目目录执行：

~~~powershell
node Scripts/serve.mjs
~~~

然后访问 http://localhost:5173。

也可以在不打开浏览器的情况下运行 headless smoke test：

~~~powershell
node Scripts/ValidateBrowserHeadless.mjs
~~~

浏览器在 localhost 下更容易识别手柄。两个手柄会按连接顺序分配给 P1 和 P2，键盘可以作为备用输入。

## 浏览器版操作

| 玩家 | 移动 | 冲撞 |
| --- | --- | --- |
| P1 | WASD | Space 跳跃，Shift 蹲下 |
| P2 | 方向键 | Num0 跳跃，右 Shift 蹲下 |
| 手柄 | 左摇杆 | A 跳跃，B 蹲下 |

每轮结束后按 Enter、Space 或手柄 A 进入下一轮。首版共三轮，第三轮为终局回合。

## UE5 版操作

UE5 版当前以两个手柄作为双人试玩标准。第一个连接的手柄控制 P1，第二个连接的手柄控制 P2。P1 的 WASD 和空格键仍然可用，B 键蹲下已经接入两个手柄。P2 方向键、Enter 和右 Shift 已加入 UE5 输入上下文，作为键盘备用操作。UE5.9 的 Python 运行时无法稳定把新上下文只挂到 P2 LocalPlayer，因此键盘动作目前由本地双人共享输入上下文接收。
