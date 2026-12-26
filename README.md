# proj5

一个可直接用于 Codex 云端环境的 Python 服务基础项目。

## 项目结构

- `src/proj5` 包含 HTTP 服务
- `tests` 包含健康检查测试
- `scripts/install.sh` 安装依赖并运行测试
- `scripts/start.sh` 启动本地服务
- `START.md` 记录云端启动配置

## 本地运行

```bash
bash scripts/install.sh
bash scripts/start.sh
```

服务启动后访问 `http://127.0.0.1:8000/`，健康检查地址是
`http://127.0.0.1:8000/healthz`。
