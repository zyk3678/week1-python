# AI 智能记账本

一个用 Python 写的命令行记账工具，能调用通义千问大模型分析消费结构并给出改进建议，还支持预算超支提醒和「一句话记账」。

## 功能

- 记一笔：手动输入金额和类别
- 查看总额与明细
- AI 消费分析：给出总评价、问题、建议
- 自动生成 Markdown 报告（`报告_日期.md`）
- 一句话记账：说「打车花了28块」，自动识别金额和类别
- 预算提醒：某类别超支时自动警告
- 数据持久化：账本和预算都存在本地 JSON 文件

## 运行方法

### 1. 安装依赖

需要 Python 3.10 以上。

```bash
pip install requests
```

### 2. 配置密钥

在项目根目录新建 `config.py`，填入自己的阿里云百炼信息：

```python
API_KEY = "你的 API Key"
BASE_URL = "https://你的工作空间地址/compatible-mode/v1"
MODEL = "qwen3.8-max-0902"
```

> `config.py` 已加入 `.gitignore`，不会上传到仓库。

### 3. 运行

```bash
python jizhang.py
```

## 数据文件

| 文件 | 内容 |
|---|---|
| `账本.json` | 每一笔记录 |
| `预算.json` | 各类别的预算上限 |
| `报告_日期.md` | 每天生成的消费报告 |

## 项目结构

```
week1/
├── jizhang.py    主程序（12 个函数）
├── config.py     密钥配置（不提交）
├── 账本.json     账本数据
└── 预算.json     预算数据
```

## 用到的技术

- Python 基础：函数、列表、字典、循环、异常处理
- `requests` 调用大模型 API
- JSON 读写与结构化输出
- 提示词工程：让 AI 只输出 JSON、字段校验、类别白名单兜底

## 开发中遇到的问题

- 给预算功能写检查函数时，`if records not in budget` 一调用就报 `TypeError`。原因是把参数 `category` 写成了 `records`，两个名字太像。函数参数名一定要写对。

## 后续计划

- [ ] 用 Streamlit 做成网页界面
- [ ] 支持按月份查询
- [ ] 加图表可视化