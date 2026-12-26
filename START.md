# proj5 启动配置

使用 Python 3.11 或更高版本。

## 安装

运行：

```bash
bash scripts/install.sh
```

安装脚本会以可编辑模式安装项目，并运行标准库测试。

## 启动

需要运行服务时执行：

```bash
bash scripts/start.sh
```

默认监听 `0.0.0.0:8000`。启动后检查：

```bash
curl http://127.0.0.1:8000/healthz
```

预期响应包含 `"status": "ok"`。
