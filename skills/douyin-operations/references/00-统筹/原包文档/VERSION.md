# VERSION

- Current Version: `3.5.0`
- Status: `stable`
- Release Scope: `douyin-fullflow-ops`

## Version Meaning

- `3.5.0`（2026-10-10）
  - 新增第 6 位视频专家「影质」`ft-douyin-cinema-video-expert`，内容家族由 5 类扩为 **6 类**（新增 电影质感创意型）
  - 新增 3 个 Skill：`ft-douyin-cinema-video-production`（主生产）、`ft-douyin-cinema-creative-brief`（创作层简报）、`ft-douyin-topic-cinema-planning`（选题层）
  - 新增 2 份共享真源：`references/cinema-form-catalog.md`、`references/external-video-platform-integration.md`
  - 上下游四位专家（策略 / 选题 / 创作 / 复盘）与主理人全部接入 外部视频平台 路由
  - 明确 外部视频平台 三件套例外：不产本地工程，以「配置确认闸 + 简报版本」替代，确认强度不放宽
  - 修正 `video-skill-routing.md` 中被误带入的 `ft-douyin-*` 命名，归一为本包实际 ID

- `3.3.0`
  - 数字人视频专家新增第 5 个 Skill：`dynamic-video-craft`（外部用户级技能，支持数字人 A-roll + B-roll 与纯 B-roll 双形态）
  - 横屏 Remotion 数字人链路形成双 Skill 择一结构，默认走 `dynamic-video-craft`
  - 上游三层（策略/选题/创作）通过 `content-form-routing.md` 与 `video-skill-routing.md` 获知该 Skill 与选型口径

- `3.2.0`
  - 新增「卡片实现必须照抄真实源码，禁止脑补」铁律（Skill 第四章第 6 条）
  - 数字人专家新增形态构图层：HOST_HIDDEN 元素居中、透明图生成、语音复用
  - 主理人视频专项检查新增 4 条：源码照抄 / 形态构图 / 透明图 / 语音复用

- `3.1.0`
  - 完成两个数字人老 Skill 的结构化重构与本地真源迁移
  - 补齐专家团级交接文档与第一性原理业务流程分析报告
  - 同步版本治理文件、插件清单与 HTML 报告版本口径

- `3.0.0`
  - 新增数据分析与复盘专家
  - 新增每周复盘与策略优化记录闭环
  - 新增版本记录与升级说明体系
  - 新增专家团文档治理规范
