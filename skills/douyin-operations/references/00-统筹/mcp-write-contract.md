# MCP 调用与任务留痕执行约束

## bounded_ad_hoc 阶段含义

阶段是当前任务的治理步骤，不是增加业务权限。scope_end 限定“做什么”，不因它仅允许入库就删除 execute/accept。

| 阶段 | 检查内容 | 本轮适用方式 |
|---|---|---|
| clarify | 需求、品牌、授权、验收标准是否明确 | acceptance_criteria 是“标准已明确”，不是“用户已批准成稿”。输出本任务自己的 bounded_task_brief 与 capability_decision。 |
| execute | 具备能力且仅执行授权交付 | 入库任务可以只读核对已保存 T02、归集交付证据，不重复保存，不新增专家调用或视频。创作任务才涉及脚本分镜。 |
| accept | 交付已提供、限制已披露 | 仅验收本任务的交付；供用户审阅不等于用户批准，未明确授权不得进入视频/发布。 |

- bounded_task_brief / capability_decision 是每项 bounded_ad_hoc 任务自己的输入输出，并非创作任务专属。不能跨任务混用或声称其不存在就必须越权创作。
- authority=local 是台账归属，不证明业务授权；须引用用户授权、品牌范围和必要的实际权限证据。
- evaluate_stage 检查文件完整性、契约和评估声明，不能独立证明每条 evidence_ref 的业务真实性。它与预检查都不替代实际核查。
- 预检查与注册文件必须是同一份 JSON。通过后不要加入 contract_change_log 等额外键；过程说明另存文件，不能混入 additionalProperties=false 的评估对象。
- 因评估含义误判造成 blocked 时，不直接改旧评估或把 false 改 true：使用 request_change，scope=workflow，引用当前阶段绑定的误判评估 artifact_revision_id，说明原因与复评要求。保留旧判定，创建新阶段代次后重新回读、认领、提交、评估；不重新执行历史业务动作、不伪造历史时间。
- 需要用户确认的内容继续待确认，不把澄清阶段恢复当作成稿已获批。此路由无原生用户审批闸口，不用 record_approval 绕过失败；新的视频交付必须另获授权。

## 阶段验收：先取契约，再预检查

`ops_task_context.stage_contract` 或只读工具 `ops_stage_contract(task_id, stage_run_id?)` 返回当前阶段的完整 assessment_schema、assessment_template、策略检查项、requires/produces 和 input_revision。这些字段公开可读，不得再猜测 decision/checks/verdict 等自定义结构。

1. 每次先回读上下文；task_revision 用于命令并发校验，input_revision 必须使用阶段值，两者不能混用。
2. 依据真实证据填写 assessment_template。hard_checks 默认 passed=false，quality_checks 默认 achieved=null；不能为让程序通过而统一改 true。保存回执仅证明保存，不能替代 clarify 阶段的需求、品牌、权限和验收范围检查。
3. 用 `ops_assessment_check(task_id, stage_run_id, assessment_json)` 预检查。assessment_json 是 JSON 字符串；结构/策略有效不等于事实通过，更不等于已推进阶段。按返回的缺失字段、意外字段和具体路径修改，不循环猜测。
4. 预检查通过后，将每个版本写入任务目录下新的绝对路径，登记为 gate_assessment；不能覆盖旧修订共用的文件。登记成功回执才算成功，不能从 revision conflict 推断上一次成功。
5. 对已 submitted 的阶段调用 evaluate_stage，payload 只有 stage_run_id 和 assessment_ref（已登记产物修订 ID）。用户确认闸口依契约走 record_approval，不能绕过。
6. 当前阶段 accepted 后再依顺序推进后续阶段。所有阶段 accepted 才能 close_task；submitted 不等于 accepted，completed 也不自动证明 archive_status 已完成。
7. 登记真实交付文件（例如脚本与分镜 Markdown），不能只登记一句“脚本已完成”的元数据 JSON。脚本内容须经用户确认后才能进入视频交付。

工具不可见时重连测试 MCP，不修改客户端。验收失败应明确报告“未完成验收”，不要把业务事实成功改写成整个流程已通过。

## 测试团优先入口：受控保存

测试团不再直接调用品牌连接器的 `create_brand_growth_topic_library_item`。使用 `douyin-ops-governance-test` 的 `ops_topic_save`，只传扁平字段：

```json
{
  "task_id": "<已有业务任务 ID>",
  "request_id": "<本次保存的稳定唯一标识>",
  "topic_title": "<已确认标题>",
  "topic_content": "<已确认内容>"
}
```

可选字段为 content_format、presentation_format、topic_goal、expert_skill、reusable（布尔值）、reuse_cycle；不传 item 或 toolName。程序会生成下文的对象契约，并检查当前工具 schema、品牌归属、任务状态和同标题内容。

content_format 只能是“视频／图文／长文章”，不是“剧情短片型”等创作家族；创作呈现方式填 presentation_format。reusable=false 时中台不保存 reuse_cycle，不能声称这个字段已按原文保存。程序会记录规范化说明。

遇到已结束的 unknown，可使用 `ops_topic_verify` 对已有选题做只读复核：传 call_id、topic_id 和 original_request_json（必须与原始请求哈希完全一致）。它只读取中台并追加本地复核流水，不创建或修改选题，不改变原调用结束时间。正文、标题或品牌真正不一致仍保持 unknown，不能用重新编造的 JSON 通过核验。checking/sending 不能直接复核以避免与在途写入竞争。

程序先持久化调用记录，再发请求，最后读回核对。结果在任务上下文 tool_calls 和工作台“程序记录的 MCP 工具调用”中显示。禁止把这些工具操作当 Skill 上报或事后补造 started。

相同 task_id/request_id 仅返回原回执。verified/existing 可结束本条保存；failed 为发送前失败，查明原因才允许新 request_id 并用 recovery_for 引用旧 guard call_id；unknown/sending/checking 必须停止并核查，不能换 ID、换任务、改标题绕过或回退原始 create 工具。当前程序只覆盖选题保存，不声称自动观察所有专家/Skill。

工具不可见时正常重连测试 MCP，不修改 WorkBuddy 客户端。用户暂停写入时该工具也不得调用。

## 一、真实调用优先于对话自述

工具参数和结果以同一个 callId 的实际调用记录为准。汇报中重新排版的 JSON 不是原始请求。不得将修正后的示例称为失败时实际发送的参数。

2026-09-26 会话的选题失败已查明：失败调用的 params 是数组，T01 成功调用的 params 是包含 item 的对象。不能沿用“单会话写入配额”“日期拦截”“中文标点导致失败”等未经证实的历史推测。

## 二、单条选题创建的对象契约

使用 ToolSearch 获取当前品牌连接器的实际工具 schema。以下只适用于 schema 为根对象、必填 item 对象的 `create_brand_growth_topic_library_item`，不可套用于其他工具。

以下仅解释程序内部实际发送的格式，不是让测试团绕过受控入口。直接调用业务工具的参数结构是：

```json
{
  "item": {
    "topicTitle": "实际已确认的选题标题",
    "topicContent": "实际已确认的选题内容",
    "topicPlatform": "抖音"
  }
}
```

通过 DeferExecuteTool 调用时：

```json
{
  "toolName": "<ToolSearch 返回的完整品牌工具名>",
  "params": {
    "item": {
      "topicTitle": "实际已确认的选题标题",
      "topicContent": "实际已确认的选题内容",
      "topicPlatform": "抖音"
    }
  }
}
```

以上是结构示例，不是可直接写入的业务数据。每条调用均检查：

- params 是对象，不是数组、字符串或空值；不能传 `params: [{...}]`。
- item 是对象；不能遗漏 item 外壳，也不能传 `item: [{...}]`。
- 单条接口逐条提交，多条选题不意味着把 params 改成数组。
- 内容形式、呈现形式和专家技能字段从执行计划确认。不要认定 contentForm、presentationForm、suggestedSkills 等任意扩展字段都会持久化。
- 先读取品牌上下文和选题库，按已有 ID 或标题与内容核对是否已存在，避免重复创建；同标题不同内容不要自行覆盖。
- 成功后按返回 ID 读回，核对标题、内容及业务需要的字段。schema 通过不代表业务成功，接口成功也不代表所有扩展字段都保存了。

## 三、出错与恢复

1. 出现 `root: must be object`，先检查实际 params 根类型，不要改标题、布尔值、日期或反复删内容。
2. 记录真实 callId、工具全名、实际参数根类型和错误。没有保存原始参数就写“未取得”，禁止凭回忆重建后冒称原始记录。
3. 用户要求只读或暂停写入时不得为了复现而发起任何 create/update 调用。
4. 仅当写入仍在授权范围、已确定结构修正且读回确认无重复时，才进行一次修正后的单条验证。再次失败立即停止该写入链，保留证据，不循环试错。
5. 恢复成功的调用以新 invocation_id 关联原失败 invocation_id；不得删除失败事件。事后发现的历史错误仅作为历史证据引用，不伪造当时的开始或结束事件。

## 四、主理人和专家的记录责任

- 每次接受新的业务交付或“同意、继续创作”等续办指令，都先确认治理 task_id 和真实业务范围。不能因用户没提 MCP 而跳过。
- 测试团固定使用 `douyin-ops-governance-test`。已有任务先读 ops_task_context；未知任务先查 ops_task_list。目标相符才续办，不能复用其他品牌或仅登记验证的任务。
- 业务范围尚未确定时可先只读核实品牌资料；调度和写入前必须取得业务任务回执。不得为了测试登记把实际业务的 scope_end 写成“只创建和回读任务”。
- 主理人读取 douyin-task-records 的 SKILL.md，按其命令协议认领阶段、上报专家 started，再通过客户端实际可用的正式成员能力调度。传入 task_id、阶段、invocation_id、测试连接器和本规范。
- 专家必须获得记录上下文，读取 douyin-task-records 后对实际发生的 Skill 执行上报。读取技能说明本身不等于执行了技能，不能制造调用次数。
- 真实成员没有被调度时，主理人不得代写其结论并声称专家已完成。工具不可用则停在对应阶段，如实说明。
- 完成后记录结果、失败恢复关系和产物；按协议推进阶段。交付前回读任务上下文。缺少结束结果显示未回报，不得把创建任务当成任务完成。
- 版本记录继续按 douyin-version-governance 执行；不为普通业务任务编造版本候选。
