# 崩坏：星穹铁道 · B站官方投稿订阅源

- 官方账号：[崩坏星穹铁道](https://space.bilibili.com/1340190821/video)，UID `1340190821`。
- [JSON 源](docs/feed.json)：用于 LangBot 轮询；`items[].title/link/guid/pubDate` 与 RSS 条目相对应。
- [RSS 源](docs/feed.xml)：标准 RSS 2.0，可给通用阅读器使用。
- 仅包含该官方账号的投稿视频，不含任何用户动态、同人投稿。**不含 B 站的纯文字动态、图文动态和直播**。
- 过滤标题中的中奖播报。GitHub Actions 每 30 分钟采样公开列表，可能因平台限制延迟或失败；失败不覆盖上一份成功快照。快照不是实时数据。
- 不保存用户凭据、Cookie 或 QQ Bot 密钥；工作流公开，仅发布公开动态。
