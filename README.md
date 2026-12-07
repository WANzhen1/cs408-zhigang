# 408 知纲 · 计算机统考知识点系统

四科 408 知识点浏览器：数据结构、计算机组成原理、操作系统、计算机网络。
纯静态页面（HTML + CSS + 原生 JS），双击 `index.html` 即可使用，无需服务器。
在线访问：https://wanzhen1.github.io/cs408-zhigang/

## 数据来源

- [naplatte/CS-Postgraduate-Entrance-Examination-408-Database](https://github.com/naplatte/CS-Postgraduate-Entrance-Examination-408-Database) — 四科 XMind 知识导图（6,117 个知识点）
- [by-be-young/zhistack](https://github.com/by-be-young/zhistack) — 2025 版王道四本书全文（按节拆分，约 165 万字，含配图；仅供个人学习）
- [chenxi101w/408-first-round](https://github.com/chenxi101w/408-first-round) — 「复旦发哥带学 408」课程的精读笔记（四科分章 Markdown，约 54 万字，仅供个人复习使用）
- [asdfkjs/CS-408](https://github.com/asdfkjs/CS-408) — 数据结构复习笔记（Markdown，含代码）

## 功能

- 四科 / 26 章大纲树，逐级展开，层级深度最高 11 级
- 全文搜索（6,000+ 节点），命中高亮，点击直达对应节点
- 王道教材：每章内嵌 2025 版王道四本书全文，按节折叠阅读，图片随文展示
- 节点 ↔ 教材按「章 › 节」路径精确对应（如 8 › 4 › 2 ↔ §8.4.2），点标签直达
- 精读笔记：每章内嵌对应课程笔记，支持小节目录跳转、表格/代码渲染，并纳入全文搜索
- 重点标记、最近阅读、展开状态记忆（localStorage）
- 关系视图（树状层级）、一键复制纯文本大纲
- 导图内嵌图片（24 张）按节点展示
- 响应式：桌面双栏，窄屏单栏；支持键盘操作与减少动效

## 快捷键

| 键 | 作用 |
| --- | --- |
| `/` | 聚焦搜索 |
| `Enter` / `Space` | 展开 / 收起当前节点（叶子节点则标记重点） |
| `→` / `←` | 展开 / 收起 |
| `M` | 标记 / 取消重点 |
| `Esc` | 返回总览 |

## 目录结构

```
app/
├── index.html      # 页面、样式与交互（单文件）
├── data.js         # 由脚本生成的数据包（window.DATA）
├── build_data.py   # 从 XMind / Markdown 抽取数据 → data.js
├── check_ui.py     # Playwright 无头冒烟检查
└── shots.py        # 各状态截图（需 Playwright + Chromium）
```

## 重新构建

```bash
python3 build_data.py --check   # 重新抽取数据并自检
python3 check_ui.py            # 无头浏览器 UI 冒烟检查
python3 shots.py /tmp/shots    # 输出各状态截图
```

`build_data.py` 默认读取同级目录之外的 `../repo-db` 与 `../repo-cs`，
可用 `--db` / `--cs` 指定其他路径。
