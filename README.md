# Incident Postmortem Kit

离线 SRE 事故复盘 CLI。它从 `incident.json`、`timeline.csv`、`actions.csv` 生成 Markdown/JSON 复盘报告，自动计算影响窗口、MTTA、缓解时间、MTTR，并检查时间线排序、时间线空洞、行动项 owner、due date、状态和超期风险。

它不联网，不依赖任何外部服务，适合放在事故复盘仓库、SRE 模板仓库或 CI 里做质量门：缺 owner、行动项超期、时间顺序错误时让 `check` 返回非零。

## 快速开始

```bash
python -m pip install -e .
ipm inspect --incident examples/incident.json --timeline examples/timeline.csv --actions examples/actions.csv
ipm report --incident examples/incident.json --timeline examples/timeline.csv --actions examples/actions.csv --format markdown
ipm check --incident examples/incident.json --timeline examples/timeline.csv --actions examples/actions.csv
```

初始化模板：

```bash
ipm init-template --dir incident-INC-2026-001
```

## CLI

```bash
ipm report --incident incident.json --timeline timeline.csv --actions actions.csv --format markdown --output postmortem.md
ipm report --incident incident.json --timeline timeline.csv --actions actions.csv --format json --output postmortem.json
ipm check --incident incident.json --timeline timeline.csv --actions actions.csv --output postmortem.md
ipm inspect --incident incident.json --timeline timeline.csv --actions actions.csv
ipm init-template --dir scratch/incident --force
```

命令：

- `report`: 生成 Markdown 或 JSON 复盘报告。
- `check`: 生成报告，并在存在 error 级检查问题时返回 `2`。
- `inspect`: 输出 incident、metrics、checks 摘要 JSON。
- `init-template`: 写入 starter incident/timeline/actions 文件。

## 输入格式

### incident.json

必填字段：

- `incident_id`, `title`, `service`, `severity`
- `started_at`, `detected_at`, `acknowledged_at`, `mitigated_at`, `resolved_at`

建议字段：

- `summary`, `customer_impact`, `root_cause`, `risk_tags`

时间戳使用 ISO 8601，例如 `2026-06-01T10:05:00Z`。

### timeline.csv

字段：

- `timestamp`: ISO 8601 时间。
- `event`: 事件描述。
- `actor`: 人或系统。
- `type`: detection、acknowledgement、diagnosis、mitigation、resolution 等。

### actions.csv

字段：

- `action_id`: 稳定 ID。
- `description`: 行动项说明。
- `owner`: 负责人，CI 会检查缺失。
- `due_date`: ISO 日期或时间。
- `status`: `open`, `in_progress`, `done`, `cancelled`。
- `risk`: low、medium、high 等自由标签。

## 指标

- `impact_minutes`: `started_at` 到 `resolved_at`。
- `mtta_minutes`: `detected_at` 到 `acknowledged_at`。
- `mitigation_minutes`: `detected_at` 到 `mitigated_at`。
- `mttr_minutes`: `detected_at` 到 `resolved_at`。

## CI / SRE 工作流

```yaml
- run: python -m pip install -e .
- run: ipm check --incident incidents/INC-42/incident.json --timeline incidents/INC-42/timeline.csv --actions incidents/INC-42/actions.csv --output incidents/INC-42/postmortem.md
```

推荐流程：

1. 事故发生后用 `init-template` 创建目录。
2. 复盘前补齐 incident、timeline、actions。
3. PR 中运行 `ipm check`，阻断缺 owner、行动项超期和时间顺序错误。
4. 合并后把 Markdown 报告归档到复盘仓库。

## 退出码

- `0`: 成功，且 `check` 未发现 error 级问题。
- `1`: 输入文件、格式或运行错误。
- `2`: `check` 发现 error 级问题。

## 隐私

本工具只读取本地文件，不上传日志、事件或行动项。复盘文件可能包含客户影响、内部服务名、人员姓名和根因细节，请按你的组织策略脱敏和归档。

## 限制

- 不连接 PagerDuty、GitHub、Slack、Jira 或监控系统。
- 不判断根因正确性，只检查结构、时间和行动项质量。
- 时间线空洞阈值当前固定为 60 分钟。
- 行动项超期按本机当前日期判断。
- 复盘文化和责任归属仍需要团队流程支撑。

## 测试

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

## English

Incident Postmortem Kit is an offline SRE incident postmortem CLI. It reads `incident.json`, `timeline.csv`, and `actions.csv`, then generates Markdown or JSON reports with impact window, MTTA, mitigation time, MTTR, timeline checks, and action-item checks.

It never connects to external systems. It is useful for postmortem repositories, SRE templates, and CI gates where missing action owners, overdue actions, and invalid incident timelines should fail a pull request.

### Quick Start

```bash
python -m pip install -e .
ipm inspect --incident examples/incident.json --timeline examples/timeline.csv --actions examples/actions.csv
ipm report --incident examples/incident.json --timeline examples/timeline.csv --actions examples/actions.csv --format markdown
ipm check --incident examples/incident.json --timeline examples/timeline.csv --actions examples/actions.csv
```

### Inputs

`incident.json` contains incident metadata and key timestamps. `timeline.csv` contains timestamped events. `actions.csv` contains action item IDs, descriptions, owners, due dates, status, and risk labels.

### Metrics

The generated report includes impact duration, MTTA, mitigation time, and MTTR. It also lists timeline ordering/gap issues and action-item issues.

### CI Workflow

```yaml
- run: python -m pip install -e .
- run: ipm check --incident incident.json --timeline timeline.csv --actions actions.csv --output postmortem.md
```

Exit codes:

- `0`: success.
- `1`: input or runtime error.
- `2`: `check` found an error-level issue.

### Privacy and Limits

The tool is local-only. It does not fetch data from incident platforms, chat tools, issue trackers, or monitoring systems. It validates structure and timing, but it cannot decide whether a root cause is correct or whether an action item is sufficient.

### Tests

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

## License

MIT
