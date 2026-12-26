# 互不相让

## Unreal Engine 5 版本

当前工程使用 Unreal Engine 5.9，入口文件是 `MutualNoYield.uproject`。

- 默认地图是 `Lvl_Ring3D`
- 第一版采用单个平整圆形平台，优先验证移动、跳跃和扫把对抗
- 内侧有紫色安全边缘和深色落下区域
- 场景包含低位、中位、高位三根旋转扫把蓝图实例
- UE5 版本当前是一关可运行场景切片，浏览器版承担完整的本地双人回合原型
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

已经用 `UnrealEditor-Cmd.exe -game` 验证 `Lvl_Ring3D` 能进入游戏世界，使用的 GameMode 是模板的 `BP_ThirdPersonGameMode_C`。当前地图是一个平整圆形平台，包含两个 PlayerStart 和三根 `BP_RotatingSweeper`。

隐藏验收可以执行 `powershell -ExecutionPolicy Bypass -File Scripts/ValidateUnrealHeadless.ps1`。脚本会关闭 Zen 自动启动，使用受控 DDC 参数，并检查地图进入 World、两个运行时 Pawn 以及双人 Bootstrap 资产。

完整检查可以执行 `powershell -ExecutionPolicy Bypass -File Scripts/Dev.ps1 -Task demo -TimeoutSeconds 240`。它会先验收已保存的视觉状态和出生点，再运行浏览器与 UE 无界面检查。

场景预览图位于 `Media/ArenaPreview.png`。当前画面包含三根不同高度的旋转扫把、红蓝出生标记、黄色外圈装饰和保存的灯光背景。

要查看 UE5 画面时，打开项目后直接运行默认地图即可。当前项目没有提交打包文件，运行需要本机 UE5.9。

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

## 操作

| 玩家 | 移动 | 冲撞 |
| --- | --- | --- |
| P1 | WASD | Space 跳跃，Shift 蹲下 |
| P2 | 方向键 | Num0 跳跃，右 Shift 蹲下 |
| 手柄 | 左摇杆 | A 跳跃，B 蹲下 |

每轮结束后按 Enter、Space 或手柄 A 进入下一轮。首版共三轮，第三轮为终局回合。
