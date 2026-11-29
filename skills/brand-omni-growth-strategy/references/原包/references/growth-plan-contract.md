# 增长驾驶舱与持续计划交接 1.0.0

品牌全域增长专家团2.1.0新增Lab持续计划分路，不替代原报告职责。sourceAuthority=独立Lab，专业主体=WorkBuddy实际成员。

工具真源为当前tools/list。12项：get_growth_cockpit、create_growth_plan_request、list_growth_plans、get_growth_plan、update_growth_plan、submit_growth_plan、record_growth_metric_fact、check_growth_plan、list_growth_expert_queue、claim_growth_plan_check、submit_growth_plan_proposal、review_growth_plan_proposal。

对象分层：GrowthPlan稳定需求与生命周期；GrowthPlanVersion不可变目标基线措施报告；GrowthPlanCheck真实数据检查与专业租约；GrowthPlanProposal待用户决定的措施修订；GrowthMetricFact有证据的逐日上报与不可变修正。计划不是第二套执行任务，具体制作仍关联原业务任务，不补造Task或专家调用。

计划接单：expectedRevision与30分钟lease，planId稳定。提交须同身份/未过期，snapshotRef匹配固定输入；methodVersions实际版本与成员，不伪造独立客户端证据。用户确认生效与允许发布/预算分开。

指标包含真实流程记录和经营来源缺口。完整SQL计数不受列表分页影响；记录0与unknown/partial/error/forbidden分开。经营上报只能有来源；需要逐日完整、同一basis才汇总，CPL/GEO率从同口径分子分母推导。上报证据仍未独立验真，不能用高置信度冒充事实。

专业检查按checkId/expectedRevision领租约，旧计划版本/暂停/关闭拒绝迟到提交；同检查一份提案，重试同键不变。用户采纳新增版本，基线目标预算保留，原版不可覆盖；目标变更需另外明确委托，不能通过降低目标伪造达成。

运行边界：仅新增独立Lab的计划只读检查定时器，不放开旧Scheduler自动任务；无反向WorkBuddy唤起适配。专业队列实际拉取、成员实际执行与结果上报分别验证。不得为了证明集成发起真实业务或补造历史。


## 本机受控后台执行（2.1.1 / 计划Skill 1.0.1）

用户明确授权后台执行时，本机监听器按品牌队列启动WorkBuddy随包引擎；get_growth_executor_state查看90秒内心跳，客户端上报不当作专业完成。严格MCP只提供本次planId/checkId的读取、接单和提交，禁自动生效/采纳/经营事实填报/发布/支出。须TeamCreate真实建队，并使用Task或Agent真实调用至少两名本包不同专业成员，等待实际回传后再提交；methodVersions.executedExperts采用真实subagent_type，不虚构成员、调用或旧历史。工具与文件守卫拒绝越出本次工作区和只读专家包。

此轮走持续计划分路，不强制原五章报告；未知经营指标保持未知，先列补齐资料、措施、负责人、日期与验收。明确授权的联调可以创建标注为当轮联调的委托，不得伪造过往业务。后台提交保持draft或待决定建议，用户确认前不代为生效/采纳。离线或受阻保留队列和真实错误，不回落原系统或其他模型。
