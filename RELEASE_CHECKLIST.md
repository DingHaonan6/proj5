# 发布检查清单

版本：`vX.Y.Z`  
发布日期：  
负责人：

## 变更范围

- [ ] 关联的 Issue 和 Pull Request 已列出
- [ ] 已知限制和回滚版本已记录
- [ ] 版本标签从经过验证的 `main` 创建

## 浏览器版

- [ ] `node --check game.js` 通过
- [ ] `node Scripts/ValidateBrowserHeadless.mjs` 通过
- [ ] `powershell -ExecutionPolicy Bypass -File Scripts/ValidateBrowser.ps1` 通过
- [ ] 静态服务器首页返回 HTTP 200
- [ ] 入口页面、操作说明和截图已更新

Node 版本：  
启动命令：`node Scripts/serve.mjs`  
入口页面：`http://localhost:5173`

## Unreal Engine 版

- [ ] 使用 Unreal Engine 5.9 验证
- [ ] `powershell -ExecutionPolicy Bypass -File Scripts/ValidateUnrealHeadless.ps1` 通过
- [ ] 默认地图和 GameMode 已记录
- [ ] 关键蓝图、地图、材质和输入资产已列出
- [ ] 运行时人工 smoke test 已完成
- [ ] 验证日志路径已保存

EngineAssociation：`5.9`  
默认地图：`/Game/MutualNoYield/Maps/Lvl_Ring3D`  
验证日志：

## 发布后

- [ ] Release 说明包含已知限制
- [ ] 发布入口可由另一名成员复现
- [ ] 回滚到上一个稳定标签的步骤已确认
