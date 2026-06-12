# Gitfolio — GitHub 个人主页生成器

输入任意 GitHub 用户名，自动抓取仓库、语言、话题数据，生成一个精美的单页个人主页网站。支持暗色/亮色主题切换、响应式布局，可直接部署到 GitHub Pages。

## 工作原理

```
GitHub 用户名 → GitHub REST API
  ├── 用户信息（头像、Bio、社交链接、统计）
  ├── 仓库列表（按 Stars 排序，过滤 Fork）
  ├── 语言分布（跨仓库聚合字节数）
  └── 话题标签（跨仓库聚合频次）
  → HTML Generator → 自包含单页网站
```

## 功能特性

- **一键生成**：只需 GitHub 用户名即可
- **GitHub 风格**：暗色主题，颜色方案致敬 GitHub
- **明暗切换**：点击按钮切换亮色/暗色模式，偏好自动保存
- **响应式设计**：桌面/平板/手机完美适配
- **语言分布**：Top 10 编程语言进度条，颜色与 GitHub 一致
- **仓库卡片**：名称、描述、Star/Fork/语言/License
- **话题云**：技术标签聚合
- **自包含**：单 HTML 文件，无外部依赖，可直接部署

## 安装

```bash
pip install requests certifi
```

## 使用

```bash
# 生成自己的主页
python -m src.main Xzj0021

# 指定输出路径（GitHub Pages 就绪）
python -m src.main Xzj0021 --output docs/index.html

# 查看任何用户
python -m src.main torvalds --output linus.html
```

## GitHub Pages 部署

1. Settings → Pages → Source: GitHub Actions
2. 推送代码到 `main` 分支
3. GitHub Actions 自动生成并部署

## 许可

MIT License
