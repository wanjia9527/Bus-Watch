# 公交 CLI 交互式查询工具

**日期**: 2026-05-03
**状态**: 已批准
**作者**: Claude

## 概述

一个终端交互式 CLI 工具，用于查询实时公交到站信息。用户输入公交线路、选择方向、输入所在站点名称，即可获得格式化的到站预测信息，包括公交车 ID、预计到站时间、剩余站数和距离。

## 动机

现有 API 端点（`/api/bus/next`、`/api/bus/realtime`）要求调用方事先知道确切的 `line_id`、`direction` 和 `station_sort` 参数。此 CLI 工具提供引导式交互流程，通过模糊匹配和数字菜单帮助用户发现和选择这些参数。

## 范围

- 单文件：`scripts/bus_cli.py`（约 150 行）
- 直接导入 scraper 模块（无需启动 HTTP 服务）
- 可选 `rich` 依赖用于终端美化，支持纯文本降级
- 不修改现有 API 代码

## 交互流程

```
🚌 德阳公交实时查询
─────────────────────
请输入线路名称: 1

📋 匹配到线路: 1路 (上行31站 / 下行36站)
   请选择方向:
   [1] 上行: 火车站城北公交总站 → 汽车南站 (31站)
   [2] 下行: 汽车南站 → 火车站城北公交总站 (36站)
请输入方向编号: 1

📍 请输入您所在的站点名称: 火车
   模糊匹配到以下站点:
   [1] 火车站城北公交总站 (第1站)
   [2] 火车站 (第5站)
   [0] 重新输入
请选择站点编号: 1

🚌 实时到站信息
─────────────────────
线路: 1路 上行
站点: 火车站城北公交总站 (第1站)
最近公交车: 506路
剩余站数: 3站
预计到站: 5分32秒
距离: 1.2公里
```

## 设计详情

### 1. 脚本结构

```python
scripts/bus_cli.py
├── fuzzy_match(query, candidates) -> list  # 模糊匹配
├── load_all_lines() -> list  # 调用 scraper.get_all_lines() 获取所有线路
├── smart_line_input(all_lines) -> (line_id, line_info_up, line_info_down)
├── direction_select(line_info_up, line_info_down) -> (int, station_list)
├── station_input(stations) -> station_sort
├── display_result(bus_data, station_name, direction_label)
└── main()
```

### 2. 模糊匹配逻辑

- **线路输入**：用户输入 `1` 或 `1路`。若缺少 `路` 后缀自动补全。在缓存的线路列表中搜索。若无精确匹配，搜索线路名包含关键词的结果。以编号列表展示所有匹配项。
- **站点输入**：先对所选方向的站点列表做精确匹配。若无匹配，模糊搜索站点名包含关键词的结果。带站序号展示匹配项。输入 `0` 可重新输入。
- **方向选择**：固定 2 选项数字菜单（1=上行，2=下行）。

### 3. 数据流

```
用户输入线路
  → 调用上游 GET /realtime/api/line/get_all_lines（scraper 新增方法）
    → 模糊匹配用户输入与线路列表
  → 调用 scraper.get_line_info(line_id, 0) 和 scraper.get_line_info(line_id, 1)
    → 提取两个方向的站点列表和起终点站名
    → 展示方向菜单（含起终点站名和站数）

用户选择方向
  → 使用该方向预获取的站点列表

用户输入站点名
  → 模糊匹配站点列表
  → 从匹配结果提取 station_sort

查询实时数据
  → scraper.get_line_realtime(line_id, direction, station_sort)
  → 解析 select_bus 对象获取到站预测
  → 格式化输出
```

**注意**：需要在 `DeyangBusScraper` 中新增 `get_all_lines()` 方法，用于获取线路列表。这是对现有上游端点 `GET /realtime/api/line/get_all_lines` 的薄封装。

### 4. 输出格式

- 有 `rich` 时：彩色文本、表格、面板
- 无 `rich` 时：普通 `print` + 文本分隔线（─────）
- 配色：标题蓝色，公交车信息绿色，警告黄色

### 5. 错误处理

- 无效线路输入：显示可用线路列表
- 所选线路/方向无公交车运行：显示提示信息，如有 `next_time` 则一并显示
- 网络错误：捕获异常，打印用户友好错误信息
- 站点无匹配：列出该方向所有站点供参考

## 依赖

- `rich`（可选）：`pip install rich` 用于格式化输出
- 现有模块：`app.core.scraper`、`app.core.config`

## 测试

- 对 `fuzzy_match` 函数进行单元测试，覆盖各种输入场景
- 对 `smart_line_input` 解析逻辑进行单元测试
- 使用 mock scraper 响应进行集成测试
- 手动运行 `python scripts/bus_cli.py` 进行端到端验证

## 不在范围内

- 不修改现有 API 端点
- 不涉及 Web 前端
- 不持久化用户偏好
- 不支持多线路或批量查询
