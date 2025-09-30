
# File Monitoring System

## Configuration Guide

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure the System

Edit the `config.json` file:

```json
{
    "csv_file_path": "s_acct.csv",
    "monitor_directory": "test/allocate/",
    "email": {
        "smtp_server": "smtp.qq.com",
        "smtp_port": 587,
        "sender_email": "your_email@qq.com",
        "sender_password": "your_app_password",
        "recipient_email": "recipient@example.com"
    },
    "log_level": "INFO",
    "check_interval": 1
}
```

### 3. Run Monitoring

Examples:

```bash
# Continuous monitoring mode
python file_monitor.py

# Single check mode
python file_monitor.py --once

# Use custom config file
python file_monitor.py --config my_config.json
```

## Usage Instructions

### File Monitor (file_monitor.py)

**Function**: Monitors CSV file changes

**Command line arguments**:

- `--config`: Configuration file path (default: config.json)
- `--once`: Perform only one check

**Usage examples**:

```bash
# Continuous monitoring, checks every second by default
python file_monitor.py

# Single check
python file_monitor.py --once

# Use custom configuration
python file_monitor.py --config production.json
```

### Directory Monitor (directory_monitor.py)

**Function**: Independently monitors `acct_*.pkl` file changes in directory

Note: Slightly modified from original requirements, path is `{PROJECT_DIR}/file_watch/test/allocate`

**Command line arguments**:

- `--config`: Configuration file path (default: config.json)
- `--once`: Perform only one check

**Usage examples**:

```bash
# Continuous monitoring with default config
python directory_monitor.py

# Single check
python directory_monitor.py --once

# Use custom config file
python directory_monitor.py --config production.json

# Single check + custom config
python directory_monitor.py --config production.json --once
```

### Processing Script (test.py)

**Function**: Processes detected acct_code and sends email

**Command line arguments**:

- `-a`: acct_code to process

**Usage example**:

```bash
python -m test -a YS3_ZX_DS
```

## Monitoring Rules

### CSV File Monitoring

- **Monitored file**: `s_acct.csv`
- **Trigger condition**: Any modification to non-acct_code columns in any row
- **Processing logic**: Extract the row's acct_code, execute `python -m test -a {acct_code}`

### Directory File Monitoring

- **Monitored directory**: `test/allocate/`
- **File pattern**: `acct_{acct_code}.pkl`
- **Trigger conditions**: File creation or modification
- **Processing logic**: Extract acct_code from filename, execute `python -m test -a {acct_code}`

**Filename examples**:

- `acct_YS1_GF_M.pkl` → extracts `YS1_GF_M`
- `acct_TEST_CODE.pkl` → extracts `TEST_CODE`

## Configuration File Specification

**Note**: Both `file_monitor.py` and `directory_monitor.py` use the same config file format, specified via `--config` parameter.

### config.json

| Configuration Item      | Description               | Example                   |
| ----------------------- | ------------------------- | ------------------------- |
| `csv_file_path`         | CSV file path             | `"s_acct.csv"`            |
| `monitor_directory`     | Directory to monitor      | `"test/allocate/"`        |
| `email.smtp_server`     | SMTP server               | `"smtp.qq.com"`           |
| `email.smtp_port`       | SMTP port                 | `587`                     |
| `email.sender_email`    | Sender email              | `"your_email@qq.com"`     |
| `email.sender_password` | Email password/app secret | `"your_app_password"`     |
| `email.recipient_email` | Recipient email           | `"recipient@example.com"` |
| `log_level`             | Logging level             | `"INFO"`                  |
| `check_interval`        | Check interval (seconds)  | `1`                       |

(Only tested with QQ email for sending)

## Status and Log Files

- **CSV monitor state**: `.s_acct.csv_monitor_state.json`
- **Directory monitor state**: `.allocate_monitor_state.json`
- **Main program log**: `file_monitor.log`
- **Directory monitor log**: `directory_monitor.log`

---



# 文件监控系统

## 配置指南

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置系统

编辑 `config.json` 文件：

```json
{
    "csv_file_path": "s_acct.csv",
    "monitor_directory": "test/allocate/",
    "email": {
        "smtp_server": "smtp.qq.com",
        "smtp_port": 587,
        "sender_email": "your_email@qq.com",
        "sender_password": "your_app_password",
        "recipient_email": "recipient@example.com"
    },
    "log_level": "INFO",
    "check_interval": 1
}
```

### 3. 运行监控

例：

```bash
# 持续监控模式
python file_monitor.py

# 单次检查模式
python file_monitor.py --once

# 使用自定义配置文件
python file_monitor.py --config my_config.json
```

## 使用说明

### 文件监控 (file_monitor.py)

**功能**：监控CSV文件变化

**命令行参数**：
- `--config`：配置文件路径（默认：config.json）
- `--once`：只执行一次检查

**使用示例**：
```bash
# 持续监控，默认每秒检查一次
python file_monitor.py

# 单次检查
python file_monitor.py --once

# 使用自定义配置
python file_monitor.py --config production.json
```

### 目录监控器 (directory_monitor.py)

**功能**：独立监控目录中`acct_*.pkl`文件变化

此处略微修改了原有需求，路经为 `{PROJECT_DIR}/file_watch/test/allocate`

**命令行参数**：
- `--config`：配置文件路径（默认：config.json）
- `--once`：只执行一次检查

**使用示例**：
```bash
# 持续监控，使用默认配置
python directory_monitor.py

# 单次检查
python directory_monitor.py --once

# 使用自定义配置文件
python directory_monitor.py --config production.json

# 单次检查 + 自定义配置
python directory_monitor.py --config production.json --once
```

### 处理脚本 (test.py)

**功能**：处理检测到的acct_code并发送邮件

**命令行参数**：

- `-a`：要处理的acct_code

**使用示例**：
```bash
python -m test -a YS3_ZX_DS
```

## 监控规则

### CSV文件监控

- **监控文件**：`s_acct.csv`
- **触发条件**：任意行的非acct_code列发生修改
- **处理逻辑**：提取该行的acct_code，调用`python -m test -a {acct_code}`

### 目录文件监控

- **监控目录**：`test/allocate/`
- **文件格式**：`acct_{acct_code}.pkl`
- **触发条件**：文件新增或修改
- **处理逻辑**：提取文件名中的acct_code，调用`python -m test -a {acct_code}`

**文件命名示例**：
- `acct_YS1_GF_M.pkl` → 提取 `YS1_GF_M`
- `acct_TEST_CODE.pkl` → 提取 `TEST_CODE`

## 配置文件说明

**注意**：`file_monitor.py` 和 `directory_monitor.py` 使用相同的配置文件格式，通过 `--config` 参数指定配置文件路径。

### config.json

| 配置项 | 说明 | 示例 |
|--------|------|------|
| `csv_file_path` | CSV文件路径 | `"s_acct.csv"` |
| `monitor_directory` | 监控目录路径 | `"test/allocate/"` |
| `email.smtp_server` | SMTP服务器 | `"smtp.qq.com"` |
| `email.smtp_port` | SMTP端口 | `587` |
| `email.sender_email` | 发件邮箱 | `"your_email@qq.com"` |
| `email.sender_password` | 邮箱密码/应用密码 | `"your_app_password"` |
| `email.recipient_email` | 收件邮箱 | `"recipient@example.com"` |
| `log_level` | 日志级别 | `"INFO"` |
| `check_interval` | 检查间隔（秒） | `1` |

（仅对QQ邮箱发送邮件进行了测试）

## 状态与日志文件

- **CSV监控状态**：`.s_acct.csv_monitor_state.json`
- **目录监控状态**：`.allocate_monitor_state.json`
- **主程序日志**：`file_monitor.log`
- **目录监控日志**：`directory_monitor.log`

