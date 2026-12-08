# 本地运行说明（脱离内网后的复现方式）

原项目 PyDemo 的用例指向 `127.0.0.1:20037` 的内网业务系统，并且 `addAudltCard`
还带 MySQL / ES / Solr / HBase 四种数据库校验。离开原内网后直接跑必然全红。
本仓库为此补了两样本地演示设施，**不改动框架的校验逻辑**：

| 文件 | 作用 |
| --- | --- |
| `mockapi/server.py` | 只用标准库实现的被测接口 mock，按 `PyDemo/page` 的 yaml + `*_response.json` 抓包数据回放返回体 |
| `run_demo.py` | 一键脚本：起 mock → 跑 `startup.py` 全链路 → 关 mock（自动设置 `MOCK_DB=1`） |

## 一键演示

```bash
python run_demo.py
```

预期输出末尾：

```
5 passed
```

## 分步执行

```bash
# 终端 A：启动 mock（默认 127.0.0.1:20037）
python mockapi/server.py

# 终端 B：执行全链路测试
# Windows PowerShell: $env:MOCK_DB='1'
# macOS/Linux:        export MOCK_DB=1
python startup.py
```

## 环境变量

- `MOCK_DB=1`：数据库校验不连接真实库，用用例里的期望值回填。
  **仅用于本地无数据库环境的演示**，不能作为真实数据库校验的证据；真实联调时不要设置。
- 不设置 `MOCK_DB` 时：需要可用的 MySQL / ES / Solr / HBase，
  并在 `config/dbConfig.yml` 中填好地址，同时安装 `pymysql` / `elasticsearch` / `pysolr` / `phoenixdb`。

## 依赖

```bash
pip install -r requirements.txt
pip install pytest-xdist pytest-rerunfailures allure-pytest requests-toolbelt simplejson "ruamel.yaml==0.16.13"
```

> `requests-toolbelt` 需要 1.0.0 及以上：0.9.x 会无条件 import `pyopenssl`，
> 在部分 Windows/Anaconda 环境里会因 pyOpenSSL 与 cryptography 版本不匹配而导入失败。

## allure 报告

`startup.py` 末尾会调用 `allure generate`。没有安装 Allure CLI 时该步骤会失败（不影响 pytest 结果）。
安装方式：下载 [allure-commandline](https://github.com/allure-framework/allure2/releases) 解压后把 `bin` 加入 PATH，
并且需要 JDK 8+。

## 自测

```bash
python -m pytest tests -q
```
