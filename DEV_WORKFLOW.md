# 本地开发循环

开发阶段的首要目标是缩短“改一处代码或资产到看到结果”的时间。提交和 CI 放在可验证切片之后，不要求每次尝试都先提交。

## 常用入口

查看当前工作区和分支：

```powershell
powershell -ExecutionPolicy Bypass -File Scripts/Dev.ps1 -Task status
```

启动浏览器版：

```powershell
powershell -ExecutionPolicy Bypass -File Scripts/Dev.ps1 -Task serve
```

只检查浏览器版：

```powershell
powershell -ExecutionPolicy Bypass -File Scripts/Dev.ps1 -Task browser
```

检查浏览器版和本机 UE5.9：

```powershell
powershell -ExecutionPolicy Bypass -File Scripts/Dev.ps1 -Task check
```

## 一次改动的最小循环

1. 先写一句本轮目标，例如“让第二个玩家在圆台内出生”。
2. 只修改完成这个目标需要的代码或资产。
3. 立刻运行对应的快速检查。浏览器改动运行 `browser`，UE 改动运行 `ue`。
4. 失败时先保留日志和复现步骤，再修复。不要继续叠加无关改动。
5. 通过后再做人工观察和截图，形成一个可独立回退的切片。
6. 一组切片稳定后再提交，不把半成品和临时实验混进主线。

## 反馈速度规则

- 浏览器玩法先在浏览器版验证，再同步到 UE，避免每次小改动都等待 UE 启动。
- UE 资产改动集中到一个场景任务，完成后一次运行无界面检查和一次人工 smoke test。
- 任何一次检查都要输出明确的通过、失败或跳过原因。
- 实验性改动可以留在短分支和脏工作区，但每天结束前保留一个可恢复的本地提交或补丁文件。
- 不使用 `git add .` 批量收集资产。先查看 `git status --short`，再按目标选择文件。

## 后续重构顺序

浏览器版稳定后，把 `game.js` 逐步拆成输入、回合状态、碰撞和渲染模块。每次只拆一个边界，并保持 `Scripts/ValidateBrowser.ps1` 通过。这样重构不会阻塞玩法验证。
