# WebArena Agent 实验总结

## benchmark 介绍

WebArena 提供了几个不同的网页（如 [link](http://ec2-18-218-6-50.us-east-2.compute.amazonaws.com:7780/admin)），并给定一系列任务(如：What is the top-1 best-selling product in 2022) 让 agent 通过操作页面得到正确结果。

并且 webarena 制定了一套 agent 和浏览器交互的方式：

agent 的输入（浏览器显示的内容）：基于 [Accessibility tree](https://developer.mozilla.org/en-US/docs/Glossary/Accessibility_tree) 构建的浏览器视图，比如

```
[1] RootWebArea 'Dashboard / Magento Admin' focused: True
	[178] link 'Magento Admin Panel'
		[201] img 'Magento Admin Panel'
	[85] menubar '' orientation: horizontal
		[87] link '\ue604 DASHBOARD'
		[90] link '\ue60b SALES'
		[96] link '\ue608 CATALOG'
		[102] link '\ue603 CUSTOMERS'
		[108] link '\ue609 MARKETING'
		[114] link '\ue602 CONTENT'
		[120] link '\ue60a REPORTS'
		[138] link '\ue60d STORES'
		[144] link '\ue610 SYSTEM'
		[150] link '\ue612 FIND PARTNERS & EXTENSIONS'
	[821] button 'System Messages: 1'
	[240] heading 'Dashboard'
	[242] link '\ue600 admin'
	[244] link '\ue607'
	[896] textbox '\ue60c' required: False
	[48] main ''
		[219] StaticText 'Scope:'
		[250] button 'All Store Views' hasPopup: menu
		[253] link '\ue633 What is this?'
		[226] button 'Reload Data'
		[900] HeaderAsNonLandmark ''
			[902] StaticText 'Advanced Reporting'
		[903] StaticText "Gain new insights and take command of your business' performance, using our dynamic product, order, and customer reports tailored to your customer data."
		[904] link 'Go to Advanced Reporting \ue644'
		[907] StaticText 'Chart is disabled. To enable the chart, click '
		[908] link 'here'
		[1136] StaticText 'Revenue'
		[1034] StaticText '$0.00'
		[1137] StaticText 'Tax'
		[1138] StaticText 'Shipping'
		[1139] StaticText 'Quantity'
		[1048] StaticText '0'
		[57] tablist '' multiselectable: False orientation: horizontal
			[59] tab 'The information in this tab has been changed. This tab contains invalid data. Please resolve this before saving. Loading... Bestsellers' expanded: True selected: True controls: grid_tab_ordered_products_content
				[67] link 'The information in this tab has been changed. This tab contains invalid data. Please resolve this before saving. Loading... Bestsellers'
			[61] tab 'The information in this tab has been changed. This tab contains invalid data. Please resolve this before saving. Loading... Most Viewed Products' expanded: False selected: False controls: ui-id-1
				[69] link 'The information in this tab has been changed. This tab contains invalid data. Please resolve this before saving. Loading... Most Viewed Products'
			[63] tab 'The information in this tab has been changed. This tab contains invalid data. Please resolve this before saving. Loading... New Customers' expanded: False selected: False controls: ui-id-2
				[71] link 'The information in this tab has been changed. This tab contains invalid data. Please resolve this before saving. Loading... New Customers'
			[65] tab 'The information in this tab has been changed. This tab contains invalid data. Please resolve this before saving. Loading... Customers' expanded: False selected: False controls: ui-id-3
				[73] link 'The information in this tab has been changed. This tab contains invalid data. Please resolve this before saving. Loading... Customers'
		[79] tabpanel 'The information in this tab has been changed. This tab contains invalid data. Please resolve this before saving. Loading... Bestsellers'
			[1068] table ''
				[1140] row ''
					[1141] columnheader 'Product' required: False
					[1142] columnheader 'Price' required: False
					[1143] columnheader 'Quantity' required: False
				[1144] row 'http://ec2-18-218-6-50.us-east-2.compute.amazonaws.com:7780/admin/catalog/product/edit/id/29/'
					[1149] gridcell 'Sprite Stasis Ball 65 cm' required: False
					[1150] gridcell '$27.00' required: False
					[1151] gridcell '6' required: False
		[913] StaticText 'Lifetime Sales'
		[916] StaticText '$0.00'
		[920] StaticText 'Average Order'
		[927] StaticText 'Last Orders'
		[928] table ''
			[959] row ''
				[960] columnheader 'Customer' required: False
				[961] columnheader 'Items' required: False
				[962] columnheader 'Total' required: False
			[963] row 'http://ec2-18-218-6-50.us-east-2.compute.amazonaws.com:7780/admin/sales/order/view/order_id/299/'
				[968] gridcell 'Sarah Miller' required: False
				[969] gridcell '5' required: False
				[970] gridcell '$0.00' required: False
			[964] row 'http://ec2-18-218-6-50.us-east-2.compute.amazonaws.com:7780/admin/sales/order/view/order_id/65/'
				[971] gridcell 'Grace Nguyen' required: False
				[972] gridcell '4' required: False
				[973] gridcell '$190.00' required: False
```

对应浏览器中如下内容

![image1](./img/image1.png)

agent 的输出（对浏览器的操作）：将点击、输入等操作进行了封装并和浏览器进行了绑定

```
Page Operation Actions:
`click [id]`: This action clicks on an element with a specific id on the webpage.
`type [id] [content] [press_enter_after=0|1]`: Use this to type the content into the field with id. By default, the "Enter" key is pressed after typing unless press_enter_after is set to 0.
`hover [id]`: Hover over an element with id.
`press [key_comb]`:  Simulates the pressing of a key combination on the keyboard (e.g., Ctrl+v).
`scroll [direction=down|up]`: Scroll the page up or down.

Tab Management Actions:
`new_tab`: Open a new, empty browser tab.
`tab_focus [tab_index]`: Switch the browser's focus to a specific tab using its index.
`close_tab`: Close the currently active tab.

URL Navigation Actions:
`goto [url]`: Navigate to a specific URL.
`go_back`: Navigate to the previously viewed page.
`go_forward`: Navigate to the next page (if a previous 'go_back' action was performed).

Completion Action:
`stop [answer]`: Issue this action when you believe the task is complete. If the objective is to find a text-based answer, provide the answer in the bracket. If you believe the task is impossible to complete, provide the answer as "N/A" in the bracket.

```

## 范围

- 基准：`config_files/test.raw.json` 中的 `SHOPPING_ADMIN` 任务，及相关页面（`SHOPPING`、`REDDIT`、`GITLAB`、`MAP`、`WIKIPEDIA`）。
- 目标：通过提示工程与辅助工具提升代理的导航、信息收集与表单使用能力。

## 基线

- Agent：`p_cot_id_actree_2s`，模型：`openai/gpt-5-nano`。
- 场景：`SHOPPING_ADMIN`。
- 结果：平均得分 `21/182 ≈ 0.115`（成功率）。

## 实验一：Sales Analytics

- 主要问题：

  - agent 信息收集不完整：当 agent 打开首页时，页面中的 Bestsellers 表仅显示了第一行，agent 误以为获取了全部信息，直接作答。但实际需要执行 `scroll [down]` 操作才能查看表格余下内容（首页的 bestseller 排序可能随机变化，隐藏的多行信息会影响结论）。
    - 解法（prompt）：在提示中强调“观察为局部视图”，让 agent 滚动并对比滚动前后 AOM 是否出现新增行；无新增立即停止滚动并限制滚动次数（如 ≤2）。最后达到和关闭 current_viewport_only （即 agent 能看到整个页面内容）类似的表现
  - 时间条件未满足：首页展示的是未限定年份的汇总或近期数据，缺少年份筛选或时间范围。agent 在未确认数据对应 2022 年的前提下即作答，导致答案不符合时间约束。
    - 解法（prompt）：在 system prompt 注入当前日期并增加时间约束检查；当 OBSERVATION 未显示时间相关证据时不得返回结果。
      > 也尝试过让 agent 用 tool 获取时间的方式，但是调起率不稳定，且实际 token 消耗会更高
  - 探索不足与过早停止：agent 通常在尝试少量点击后直接 `stop`，未系统性查看导航栏、报表目录或列表底部更多内容，遗漏关键信息。
    - 解法（sub agent）：将根据导航栏定位到目标页面的逻辑单独封装成一个 agent，效果显著优于直接让主 agent 自己规划路径，在当前任务下几乎每次都能正确导航到目标页面
      > 在要求 agent 在 `stop` 前主动探索导航栏或其他相关元素后，agent 仍然很难坚持在不同的导航栏进行探索，经常在一两次点击后后停止
  - 标签页状态感知不足：点击“Advanced Reporting”会在新标签页打开第三方页面，agent 未意识到已产生新标签页，也未尝试 `tab_focus [1]` 切换至新标签，从而继续在旧页操作，造成路线误判与重复点击。
    - 解法（prompt）：强化标签页上下文描述（列出标签页与当前焦点），明确使用 `tab_focus [index]` 切换并在反思中核对当前标签页。
  - 滚动策略缺陷：在强化滚动提示后，agent 会持续 `scroll [down]`，但未比较滚动前后 AOM 是否出现新增行，导致重复三次同动作触发基准的“重复动作失败”规则。应在每次滚动后比对 AOM，若无新增内容立即停止滚动并改用其他信息采集动作。
    - 解法：检测 agent 前两次操作，如果相同，则在 prompt 提示禁止 agent 再次返回相同操作。结果重复操作导致失败的比率明显下降
  - 日期输入格式不正确：过滤表单中的 `From`/`To` 文本框在 AOM 中未给出示例格式，页面也仅在点击“Show report”后才进行格式校验与转换。agent 使用错误格式或参数拼接错误（例如错误处理 `press_enter_after=0` 导致内容被附加字符），查询返回“无记录”，进而误判为数据不存在。需采用正确日期格式并避免参数误解析。
    - 解法（prompt）：在提示中加入输入格式示例与参数用法（如 `type [id] [01/02/2000] [0]`）
      > 这里其实主要原因是环境对 agent 不友好：页面没有输入格式提示，且输入错误内容后 agent 也没有直观的反馈

- Prompt 改动与效果：

  - 控制对照：关闭 `run.py` 的 `current_viewport_only`，在提示中提供完整 AOM。
  - 局部视图意识：要求把每次观察视为局部视图，表格/列表/网格在回答前先滚动。
  - 滚动止损：跨滚动对比 AOM，无新增行则停止；限制滚动次数（如 ≤2），利用历史操作避免重复。
  - 时间意识：在 system prompt 注入当前日期，促使导航到具备年份过滤的报表页面。
  - Tab 上下文：明确展示标签页列表与当前焦点，促进 `tab_focus` 行为。
  - 探索策略：在 `stop` 前优先探索导航栏与信息采集，避免猜测式作答。

- 导航辅助：

  - 引入轻量导航规划子代理，给出路径建议如 `Reports -> Bestsellers`，并移除易误导的中间项“Products”。
  - 主代理在路径建议含轻微错误时具备一定自纠能力。

- 工具取舍：

  - 尝试“获取当前时间”工具，但除非强提示否则采用率低；相较直接注入日期，token 成本更高，暂不采用。

- 效果：

  - 按当前 prompt（agent/prompts/raw/my_agent_exp1_ctx2_nav.py） 执行的准确率提高到 15.79%（27 PASS, 144 FAIL, 171 total，部分执行出错未重试，主要是因为浏览器响应超时，llm api 无法访问等和 agent 本身无关的问题）
  - 更稳定抵达 Bestsellers 页面并意识到并列与年份约束。
  - 仍需提升日期格式与过滤器的稳健性，避免“无记录”误判。

### 图示

- 首页 Bestsellers 表局部视图（信息不完整）：

  ![Bestsellers 局部视图](./img/image1.png)

- 点击 Advanced Reporting 后新页签未被识别：

  ![新标签页未识别](./img/image2.png)

- 错误日期格式导致空结果：

  ![日期格式错误导致无记录](./img/image4.png)

## 实验二：Reviews Analytics

- 任务：统计提及关键词“disappointed”的评论数量。
- 进展：借助改进的导航，稳定进入 “All Reviews”。

  - 问题（字段选择与参数解析错误）：在 Reviews 列表的过滤行中，agent 将关键词错误地输入到 `ID` 文本框而非 `Review` 文本框；同时，`type [id] [content] [press_enter_after=0|1]` 的第三参数有时被错误拼接到内容尾部（如 `01/01/20220`），影响筛选与匹配结果。需要明确识别表单结构与字段对应关系，并用更稳健的输入工具进行参数校验。
    - 解法（sub agent）：委派给 `form_filler`，提供 OBJECTIVE 与完整 OBSERVATION，由其检测并抽取表单结构，返回字段填充与提交计划（含避免既往失败的策略）；同时建议用具名参数的严格工具替代脆弱的 `type` 文法以做参数校验。

- 方案：表单填写助手

  - 设计 `form_filler` 函数式工具：输入 `objective` 与从 AOM 提取的 `form_structure`，返回字段填充与提交建议。
  - 在主提示中明确当出现表单/筛选需求时委派给 `form_filler`。
  - 工具端扩展“表单识别”以覆盖表格型过滤 UI（AOM 语义不足导致误识别）。

- 效果：

  - 表单交互规划更合理；采纳度依赖明确指令与上下文插入。
  - AOM 对表单语义表达不充分仍是主要挑战。

### 图示

- All Reviews 页面与筛选：

  ![All Reviews 页面](./img/image8.png)

- 错误地在 `ID` 字段输入关键词：

  ![错误字段输入](./img/image10.png)

## 其他发现

- 动作稳健性：将脆弱的输入动作（如 `type [id] [content] [press_enter_after]`）转为具参数校验的工具以防解析错误。
- 避免早结论：初始为空不应直接返回 `N/A`；提示应强制检查时间区间与重试过滤。
- 记忆方向：引入页面语义与导航配方的记忆模块（如 Memori），以提升跨任务泛化。

## 影响总结

- 质的提升：

  - 探索与 Tab 感知更好；到关键报表页面的路径更稳定。
  - 信息收集更谨慎（滚动 + AOM 对比）再作答。
  - 对时间约束与并列情况更敏感。

- 量化状态：

  - 基线成功率为 `0.115`；尚未记录更新的整体指标。

## 后续计划

- 实现并集成健壮的 `form_filler`（字段检测与校验）。
- 为日期输入提供明确格式提示或以工具强制格式化。
- 泛化导航规划器，并在其它模板（Customer/Order Analytics、Reporting 等）上度量改进。
- 重新运行基准，收集更新指标与错误分类以定向优化。

## 问题与解法分类

### Prompt 方案

- 局部视图与滚动止损

  - 问题（局部视图导致信息遗漏）：当首页 Bestsellers 表仅显示首行时，agent 未滚动检查余下内容即作答，忽略随机排序与隐藏行，结论不可靠。应执行 `scroll [down]` 并对比滚动前后 AOM 是否出现新增行。
  - 解法：在提示中强调“观察为局部视图”，先滚动并比较 AOM；无新增行立即停止滚动并限制最多滚动次数。
  - 参考：`agent/prompts/raw/my_agent_exp2.py:47`、`agent/prompts/raw/my_agent_exp2.py:48`；示例演示滚动与止损 `agent/prompts/raw/my_agent_exp2.py:97`。

- 时间意识与约束检查

  - 问题（时间约束未验证）：在首页缺少年份筛选与明确时间范围的情况下，agent 直接回答“2022 年”相关问题，未验证数据对应年份。应先导航到具备 Period/From/To 的报表页或使用能限定年份的过滤控件。
  - 解法：在 system prompt 注入当前日期；在作答前检查 OBSERVATION 是否包含时间相关证据，不满足则继续探索。
  - 参考：日期注入 `agent/prompts/raw/my_agent_exp2.py:3`、规则提示 `agent/prompts/raw/my_agent_exp2.py:49`。

- Tab 感知与切换

  - 问题（标签页切换失败）：点击“Advanced Reporting”后实际在新标签页打开第三方页面，agent 未使用 `tab_focus` 切换至新页签，继续在旧页尝试，导致路径偏离与操作无效。
  - 解法：强化标签页上下文描述，明确使用 `tab_focus` 切换。
  - 参考：`tab_focus` 指令定义 `agent/prompts/raw/my_agent_exp2.py:26`；相关规则 `agent/prompts/raw/my_agent_exp2.py:41-45`。

- 探索策略优先级

  - 问题（过早停止与探索不足）：agent 在少量点击后迅速 `stop`，未对导航栏、报表目录、列表滚动进行充分探索确认，导致遗漏关键信息与结论不充分。
  - 解法：在 `stop` 前优先导航探索与信息采集，避免猜测式作答；引导不确定时先咨询导航规划。
  - 参考：探索策略 `agent/prompts/raw/my_agent_exp2.py:50`；路线规划规则 `agent/prompts/raw/my_agent_exp2.py:51`；模板反思与工具咨询 `agent/prompts/raw/my_agent_exp2.py:138`。

- 证据要求与谨慎结论

  - 问题（证据不足即断言）：当页面初始状态为空或过滤未设置时，agent 直接断言 “N/A”。应在 `stop` 前引用 OBSERVATION 的明确证据（元素 ID、标题或文本片段），并核对目标与答案一致性；不确定则继续探索与重试过滤。
  - 解法：要求在 `stop` 前引用 OBSERVATION 的明确证据，并重新核对目标与答案一致性；不确定则继续探索。
  - 参考：证据与谨慎结论规则 `agent/prompts/raw/my_agent_exp2.py:52-53`、歧义处理 `agent/prompts/raw/my_agent_exp2.py:54`。

- 视口限制的对照实验

  - 问题（视口限制导致误判）：在仅视口范围的 AOM 下，仅显示首屏内容易被误认为全量信息。通过关闭 `current_viewport_only` 提供完整 AOM，可验证滚动策略与评估信息遗漏程度。
  - 解法：将 `current_viewport_only` 关闭以提供完整 AOM 做对照，辅助分析滚动策略效果。
  - 参考：`run.py:235`。

### Tool 方案

- 导航规划 `nav_planner`

  - 问题（导航结构复杂易误导）：在多层导航结构下，子菜单与路径容易混淆，主代理将“Products”误作必须步骤，造成路径偏离。需要由 `nav_planner` 给出稳定路径并移除误导项。
  - 解法：根据导航栏与目标产出推荐路径、备选与回退；移除误导项，指导从 `Reports -> Bestsellers` 等稳定路径入手。
  - 参考：工具规范 `llms/providers/tools.py:47-89`。

- 表单填写助手 `form_filler`

  - 问题：错误识别过滤行或错误填充字段（如将关键词输入到 `ID` 而非 `Review`），以及 `press_enter_after` 参数被误解析。
  - 解法：将 OBSERVATION 与目标交由子工具检测/抽取表单，返回字段填充与提交计划，并避免重复失败尝试；支持表格型过滤行的“准表单”识别。
  - 参考：工具规范（现代）`llms/providers/tools.py:90-128`、（兼容）`llms/providers/tools.py:164-191`；执行器实现 `llms/providers/tools.py:239-333`。

- 当前日期工具 `get_current_date`

  - 问题：时间类问题需要统一时间来源；直接在提示中注入日期更轻量但工具可供调用。
  - 解法：提供 ISO 日期输出工具，配合提示与导航/过滤逻辑使用。
  - 参考：工具规范 `llms/providers/tools.py:35-47`、执行器 `llms/providers/tools.py:235-237`。

- 输入动作健壮化（建议）

  - 问题：`type [id] [content] [press_enter_after]` 文法脆弱、参数解析易错。
  - 解法：建议改造为具名参数的严格工具以做校验，减少解析歧义；与环境动作保持兼容。
  - 参考：输入动作存在 `browser_env/__init__.py:31`、导出 `browser_env/__init__.py:70`。

### Sub-Agent 方案

- 导航子代理（路线规划）

  - 问题：复杂导航下主代理路径选择不稳定。
  - 解法：以子代理/工具 `nav_planner` 返回路径与理由，主代理按建议执行并在含轻微错误时自纠；示例将误导“Products”移除，路径稳定到 `Reports -> Bestsellers`。
  - 参考：`llms/providers/tools.py:47-89`；模板引导 `agent/prompts/raw/my_agent_exp2.py:51`。

- 表单子代理（填写计划）

  - 问题：主代理对表格过滤行的“准表单”识别成功率低，常误填或错过。
  - 解法：委派至 `form_filler`；在模板与示例中演示何时调用与如何等待其计划再决定下一步 UI 操作。
  - 参考：委派规则 `agent/prompts/raw/my_agent_exp2.py:55`；示例用法 `agent/prompts/raw/my_agent_exp2.py:113-126`。

#### 流程图（导航子代理交互示意）

```mermaid
sequenceDiagram
    participant U as 用户
    participant M as 主代理
    participant S as 导航子代理

    U->>M: 查询 2022 年畅销产品
    note right of M: Advanced Reporting 为误导路径
    M->>S: 请求推荐路径（目标+导航栏）
    S->>M: 建议路径：Reports -> Bestsellers<br/>备选：Reports -> BI Essentials 等
    M->>M: 实际执行：Reports -> Bestsellers（自纠去除“Products”）
```
