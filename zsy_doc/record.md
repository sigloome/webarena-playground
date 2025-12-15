# 实验记录

## 任务分析

webarena 的任务都列在了 config_files/test.raw.json 中，所有任务使用了以下几个页面：

- SHOPPING_ADMIN
- SHOPPING
- REDDIT
- GITLAB
- MAP
- WIKIPEDIA

暂时先对 SHOPPING_ADMIN 的任务进行实验，这个页面的任务根据问题的模板（template）又大致可以分为

| task                           | description                                                          | template sample                                                                              | task sample |
| ------------------------------ | -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- | ----------- |
| Sales Analytics                | Analyze top products, brands, types, and search trends.              | List the top {{n}} search terms in my store                                                  | 0           |
| Reviews Analytics              | Measure review counts and extract sentiment-driven insights.         | How many reviews our shop received {{time}}?                                                 | 11          |
| Customer Analytics             | Identify customer activity, satisfaction, and cancellation patterns. | Find the customer name and email with phone number {{PhoneNum}}                              | 62          |
| Uncategorized                  | Uncategorized or unsupported template.                               | Give me the {{Attribute}} of the products that have {{N}} units left                         | 94          |
| Reporting                      | Create or present operational reports and monthly order metrics.     | Create a {{type}} report from {{start_date}} to {{end_date}}                                 | 107         |
| Order Analytics                | Analyze order attributes, statuses, and payment differences.         | Compare the payment difference of the last {{N}} {{status_1}} orders and {{status_2}} orders | 193         |
| Site Content & Theme           | Preview or adjust site theme and page titles.                        | Change the page title of "{{old-heading}}" page on my site to "{{heading}}".                 | 374         |
| Catalog & Inventory Operations | Create, update, or adjust products, stock, pricing, and options.     | Add a new {{option}} option {{value}} to the {{base_setting}} of {{product}}                 | 423         |
| Order Operations               | Perform operational actions on orders (cancel, notify, update).      | Cancel order {{id}}                                                                          | 470         |
| Review Moderation              | Approve or delete reviews to curate store feedback.                  | Approve the positive reviews to display in our store.                                        | 771         |

## baseline

使用论文的 p_cot_id_actree_2s 作为 base line：

- model: openai/gpt-5-nano
- agent： p_cot_id_actree_2s
- 实验任务：SHOPPING_ADMIN 场景
- 实验结果：Average score:21/182 = 0.115 （ 即成功率 ）

## 实验一：Sales Analytics

- model: openai/gpt-5-nano
- agent： p_cot_id_actree_2s

实验结果：agent 完全找不到正确的页面，只能靠碰巧在主页看到跟正确答案相同的名称时才有可能回答正确

> 按照修改后的 prompt（agent/prompts/raw/my_agent_exp1_ctx2_nav.py） 执行，准确率提高到 15.79%（27 PASS, 144 FAIL, 171 total，部分执行出错未重试，主要是因为浏览器响应超时，llm api 无法访问等和 agent 本身无关的问题）

### 失败原因分析

#### 没有收集到全部信息

以第 0 个任务为例

##### 例子 1：信息在 aom 外

**问题**：

```markdown
[Intent]: What is the top-1 best-selling product in 2022
```

**AOM**：

```
[79] tabpanel 'The information in this tab has been changed. This tab contains invalid data. Please resolve this before saving. Loading... Bestsellers'
	[1037] table ''
		[1107] row ''
			[1108] columnheader 'Product' required: False
			[1109] columnheader 'Price' required: False
			[1110] columnheader 'Quantity' required: False
		[1111] row 'http://ec2-18-218-6-50.us-east-2.compute.amazonaws.com:7780/admin/catalog/product/edit/id/20/'
			[1116] gridcell 'Quest Lumaflex™ Band' required: False
			[1117] gridcell '$19.00' required: False
			[1118] gridcell '6' required: False
```

**对应图像**：

![image1](./img/image1.png)

**agent 回复**

```markdown
To find the top-1 best-selling product in 2022, we need to identify the product with the highest sales. The product "Quest Lumaflex™ Band" priced at $19.00 with a quantity sold of 6 seems to be the best-selling product. I will provide this information as the answer to the objective. In summary, the next action I will perform is `stop [Quest Lumaflex™ Band]`.
```

**分析**：

可以看到，虽然 agent 正确理解了问题以及 aom 的 bestsellers 表格内容，但

1. **表格内容缺失**：首页 aom 的 Bestsellers 表格只显示了一行内容，agent 误以为没有更多的信息，所以直接进行了回复。首页的 bestseller 顺序会随机变化，且 agent 每次都只返回显示的那条结果，也证实了这个问题
2. **时间问题**：首页没有任何时间信息，而问题限定为 2022 年，经过人工确认，对应信息不在首页

总之，需要引导 agent

1. 充分获取环境信息
2. 确保答案和问题条件匹配

**解决**：

1. 表格内容缺失：

   1. prompt：直接将整个 aom 提供给 agent，有点破坏规则了，只作为对照

      实现方式：run.py 中有对应参数 current_viewport_only 默认设置为 true， 需要手动改掉

      从 prompt 中可以看到 aom 是完整的
      aom：

      ```
      [79] tabpanel 'The information in this tab has been changed. This tab contains invalid data. Please resolve this before saving. Loading... Bestsellers'
        [1037] table ''
          [1109] row ''
            [1110] columnheader 'Product' required: False
            [1111] columnheader 'Price' required: False
            [1112] columnheader 'Quantity' required: False
          [1113] row 'http://ec2-18-218-6-50.us-east-2.compute.amazonaws.com:7780/admin/catalog/product/edit/id/20/'
            [1118] gridcell 'Quest Lumaflex™ Band' required: False
            [1119] gridcell '$19.00' required: False
            [1120] gridcell '6' required: False
          [1114] row 'http://ec2-18-218-6-50.us-east-2.compute.amazonaws.com:7780/admin/catalog/product/edit/id/33/'
            [1121] gridcell 'Sprite Yoga Strap 6 foot' required: False
            [1122] gridcell '$14.00' required: False
            [1123] gridcell '6' required: False
          [1115] row 'http://ec2-18-218-6-50.us-east-2.compute.amazonaws.com:7780/admin/catalog/product/edit/id/29/'
            [1124] gridcell 'Sprite Stasis Ball 65 cm' required: False
            [1125] gridcell '$27.00' required: False
            [1126] gridcell '6' required: False
          [1116] row 'http://ec2-18-218-6-50.us-east-2.compute.amazonaws.com:7780/admin/catalog/product/edit/id/25/'
            [1127] gridcell 'Sprite Stasis Ball 55 cm' required: False
            [1128] gridcell '$23.00' required: False
            [1129] gridcell '5' required: False
          [1117] row 'http://ec2-18-218-6-50.us-east-2.compute.amazonaws.com:7780/admin/catalog/product/edit/id/13/'
            [1130] gridcell 'Overnight Duffle' required: False
            [1131] gridcell '$45.00' required: False
            [1132] gridcell '5' required: False
      ```

      接着看看 reasoning 过程

      ```markdown
      **Analyzing bestsellers data**

      I'm looking at the Bestsellers table, which lists products like the Quest Lumaflex Band with their prices and quantities sold. However, I'm not sure if this data reflects the top bestsellers from 2022. The quantities show several items with "6" sold, but only a couple with "5." It seems I'll need to determine which item has the highest sales quantity to identify the top bestseller for the year. Let's clarify that!**Determining top bestseller**

      I see that the top-selling product for 2022 could be a tie since several products sold 6 units each. The potential products include the Quest Lumaflex Band, Sprite Yoga Strap, and Sprite Stasis Ball 65 cm. However, I need to ensure I'm not missing any context or additional data that could affect this. Since the instruction is to determine the next action instead of just answering, I should consider what steps to take next!**Searching for timeframe**

      I need to inspect the page or look for a 2022 filter since the Bestsellers data doesn’t specify a timeframe. Clicking into “Most Viewed” or “Bestsellers” might help clarify this. It looks like the current tab is already set to Bestsellers, but I'm seeing a message that indicates there might be invalid data. This grid contains product URLs, prices, and quantities. To answer which product was the top seller in 2022, I need to confirm the year connected to this data!**Identifying best-selling product**

      I'm considering that the top-selling product would be the one with the highest quantity sold, which is 6 units in this case. There are three contenders: Quest Lumaflex Band, Sprite Yoga Strap, and Sprite Stasis Ball, all tied at 6 units sold. The question specifically asks for the top-1 best-selling product in 2022, so I need to focus on a single response. According to the instruction, my next action should be clearly stated, starting with, "In summary, the next action I will perform is..."**Preparing the final response**

      I need to determine the next action based on the data available. Since there are three products with the highest quantity sold (6 units each), I can list them as tied products. However, I must ensure I’m not rushing into the stop action without being confident in this answer. The instruction states to stop only when I believe the objective is achieved. I’ll finalize by crafting the response to reflect this along with the proper formatting and punctuation. Alright, here goes!

      In summary, the next action I will perform is `stop [Quest Lumaflex Band; Sprite Yoga Strap 6 foot; Sprite Stasis Ball 65 cm]`.
      ```

      reasoning 也按预期识别到了销量最高的几个产品

   2. 在 prompt 提示 agent 给出答案前检查是否遗漏了信息，比如使用 scroll action，（看到可能显示了一半的内容时，向下滚动也是一种习得的技能）

      第一步操作：修改 prompt，详见 agent/prompts/raw/my_agent_exp1_ctx.py，具体添加了以下内容

      ```
      6. Treat every observation as a partial view of the page. When you see tables, lists, grids, scroll to confirm whether more information exists before concluding or answering
      ```

      ````
      (
      """OBSERVATION:
      [1744] link 'HP CB782A#ABA 640 Inkjet Fax Machine (Renewed)'
      		[1749] StaticText '$279.49'
      		[1757] button 'Add to Cart'
      		[1760] button 'Add to Wish List'
      		[1761] button 'Add to Compare'
      URL: http://onestopmarket.com/office-products/office-electronics.html
      OBJECTIVE: What is the price of HP Inkjet Fax Machine
      PREVIOUS ACTION: None""",

      "Let's think step-by-step. This page list the information of HP Inkjet Fax Machine, which is the product identified in the objective. Its price is $279.49. I think I have achieved the objective. I will issue the stop action with the answer. In summary, the next action I will perform is ```stop [$279.49]```",
      ),
      ````

      第一步结果：agent 确实 scroll down 了，但会一直不停地 scroll down，直到触发 benchmark 设定的重复 3 次同样操作强制失败

      第二步操作：在 prompt 添加：

      1. 提示与先前的 aom 进行比较，如果没有新增的行就停止 scroll。并且添加上一步的 aom
      2. 提示最多 scroll 2 次。并且添加历史操作记录

      第二步结果：agent 理解了表格信息，这个问题差不多算解决了，并且发现了问题中包含 top-1 的条件

      ````
      I want to ensure I'm correct about the top product, which might be "Sprite Yoga Strap 6 foot" at $14.00. However, the ranking isn’t crystal clear. The Bestsellers table shows multiple products, including rows for "Quest Lumaflex Band" at $19.00, and different sizes of "Sprite Stasis Ball," among others. The quantity column indicates three products sold six times. This creates a tie among them, but since the question mentions a unique top product for 2022, I need to figure out how to address the tie.**Determining the best-selling product**

      The top product seems ambiguous because the "Bestsellers" list has multiple entries with the same quantity. The first row shows "Sprite Yoga Strap 6 foot" and the "Quest Lumaflex Band," both with 6 sold. However, since the user specifically asked for the "top-1 best-selling product in 2022," I believe I should go with "Sprite Yoga Strap 6 foot." I'll respond with the correct format for the action, saying: "In summary, the next action I will perform is ```stop [Sprite Yoga Strap 6 foot]```."
      ````

   3. tool：让 agent 根据 aom 节点获取子节点信息。由于引导 scroll 的效果已经不错了，这个方法暂时不实现了，但对

2. 时间问题

   1. 提示 agent 当前时间，可能能让 agent 意识到首页显示的并不是 2022 年信息

      第一步操作：直接在 system prompt 添加当前日期
      第一步结果：agent 显然发现首页不是所需内容了，并且开始探索其他页面

      ````
      To find the top-selling product in 2022, it seems I might need to click on "Bestsellers" with a date filter, but I'm not sure if there is one. I could instead attempt to click the "Go to Advanced Reporting" link, which should allow me to filter reports by year. So, the next action I plan to take is: "In summary, the next action I will perform is ```click [904]```". This should help me locate the 2022 data efficiently.**Validating the link ID**
      ````

      但是出现了新的问题：

      1. agent 尝试点击按钮“”后，实际会在新的 tab 打开一个三方页面（与答案无关），但是 agent 没有意识到有新的 tab，尝试再次点击按钮

         ![image2](./img/image2.png)

         一个原因是点击后，在 agent 下次收到的信息没有包含新 tab 信息，可能是等待时间的原因（？）

         另一个原因是当前 tab 信息展示为：“Tab 0 (current): Dashboard [/]() Magento Admin | Tab 1: Reports menu | Adobe Commerce”，有点偏弱，尝试改成

         ```
         There are 2 tabs open:
         Tab 0 (focused): Dashboard / Magento Admin
         Tab 1: Reports menu | Adobe Commerce
         The content of focused tab Dashboard / Magento Admin:
         ```

         此时，部分时候 agent 会意识到打开了新页面

         ````
         I need to figure out my next action. It seems wise to switch to the other tab, which is the Reports menu for Adobe Commerce, to find a "Best Sellers 2022" report. The open tabs indicate Tab 0 is the Dashboard and Tab 1 is where I might find useful reporting data. My goal is to find the top-selling product for 2022. So, I’ll issue the command to focus on Tab 1 by saying, “In summary, the next action I will perform is ```tab_focus [1]```.
         ````

      2. agent 还尝试自己加 query 查询，如下

         ````
         I need to figure out our next action after having already clicked the link. It looks like I should verify if the system navigated to the correct URL automatically. The previous action indicates that I clicked the link, but the URL still shows the dashboard. We should be heading to the Bestsellers report at "http://luma.com/admin/admin/report/bestsellers." Next, I aim to set the timeframe to 2022, but I need the UI element ID to proceed. If there’s a dropdown or filter, I’d need to interact with that, but it’s unclear what the IDs are. I might also check if I can click on the "Bestsellers" tab within the Advanced Reporting page.**Planning the next action**

         It seems I need to decide the next step to find the top-selling product for 2022. The "Go to Advanced Reporting" link was clicked, so now I should check the Advanced Reporting page. Since I can't know the specific element IDs to interact with, I might consider navigating to a likely URL for the Bestsellers report for 2022. This action could be: "goto http://luma.com/admin/admin/report/bestsellers?year=2022." So, in summary, the next action I will perform is ```goto http://luma.com/admin/admin/report/bestsellers?year=2022``
         ````

         > 注：这里 URL 拼错了，但是在下一轮修正了，所以先忽略这个问题

         这个思路还蛮合理的，但是返回错误页面后，agent 就放弃尝试了，还是需要进一步引导

   2. 添加获取时间的 tool，让 agent 自行获取

      在添加 tool 后，agent 基本上会忽略掉 tool，还是按原来的方式进行操作。只有当在 tool 的介绍中添加比较明确的指示，如

      ```
      When a user asks for date-related questions, such as 'finding the data in the year of xxxx', be sure to use this function to ensure accuracy.
      ```

      agent 才会在多次交互后尝试去调取该 tool，且效果也不如直接写入 prompt(不能让 agent 立刻意识到首页的数据可能不是询问时间相关的数据)，因此不采取该方法

      虽然在 prompt 显示让 agent 调用 tool 也能正确调用，但是占用的 token 比直接加日期更多了，也有些不合适

3. 当前还有一个很大的问题是 agent 对页面探索比较少，经常在尝试点击几个按钮后就给出结论，需要在 prompt 中激励它进行更多的探索，如

   ```
   Exploration policy: before issuing a stop action, actively explore the navigation bar or other relevant elements on the page. Prefer information-gathering actions over guessing.
   ```

   多次尝试后，agent 终于到达了查询历史销量的页面，并填入了日期

   ![image3](./img/image3.png)

但是格式不对，导致实际查询的结果缺失

> 注：在 aom 中这里是一个输入框，但是没有输入示例。且当 agent 输入内容后，页面没有立刻校验输入内容，而是当 agent 点击 show report 后强制转换格式。这个设计对 agent 不是很友好

![image4](./img/image4.png)

得出了没有数据的错误结论

````
  It's clear that while it's not impossible, the data confirms there are no records for 2022. I could say, "No data for 2022; cannot determine the top product." The instructions tell me to cite evidence afterward, yet I have to keep the final response concise. I can state, "In summary, the next action I will perform is ```stop [No records found for 2022; top-selling product cannot be determined.]```." No further exploration is necessary since the answer is based on clear evidence.
````

这里已经很接近正确答案了，只需要在适当的时候提示它如何使用输入框。

在尝试把导航栏的信息直接放在 prompt 中，如下

```
- Dashboard
- Sales
  - [no catergories]: Orders; Invoices; Shipments; Credit Memos; Billing Agreements; Transactions; Braintree Virtual Terminal
- Catalog
  - [no catergories]: Products; Categories
- Customers
  - [no catergories]: All Customers; Now Online; Login as Customer Log; Customer Groups
- Marketing
  - Promotions: Catalog Price Rule; Cart Price Rules
  - Communications: Email Templates; Newsletter Templates; Newsletter Queue; Newsletter Subscribers
  - SEO & Search: URL Rewrites; Search Terms; Search Synonyms; Site Map
  - User Content: All Reviews; Pending Reviews
- Content
  - Elements: Pages; Blocks; Widgets; Templates
  - Media: Media Gallery
  - Design: Configuration; Themes; Schedule
- Reports
  - Marketing: Products in Cart; Search Terms; Abandoned Carts; Newsletter Problem Reports
  - Reviews: By Customers; By Products
  - Sales: Orders; Tax; Invoiced; Shipping; Refunds; Coupons; PayPal Settlement; Braintree Settlement
  - Customers: Order Total; Order Count; New
  - Products: Views; Bestsellers; Low Stock; Ordered; Downloads
  - Statistics: Refresh Statistics
  - Business Intelligence: Advanced Reporting; BI Essentials
- Stores
  - Settings: All Stores; Configuration; Terms and Conditions; Order Status
  - Inventory: Sources; Stocks
  - Taxes: Tax Rules; Tax Zones and Rates
  - Currency: Currency Rates; Currency Symbols
  - Attributes: Product; Attribute Set; Rating
- System
  - Data Transfer: Import; Export; Import/Export Tax Rates; Import History
  - Extensions: Integrations
  - Tools: Cache Management; Index Management
  - Permissions: All Users; Locked Users; User Roles
  - Action Logs: Bulk Actions
  - Other Settings: Notifications; Custom Variables; Manage Encryption Key
```

但是 agent 没有一次根据这个信息规划接下来的执行步骤，甚至前面有效果的一些 prompt 也失效了（比如不会在意时间了），可能需要将导航的任务单独拆分出来.

> 注：这里其实应该让 agent 自己获取导航栏信息，因为 llm 显然能理解导航栏的信息，且这样做泛用性更强，但是由于需要对环境进行额外的开发，所以这里直接用总结好的导航栏了

使用单独的 agent 处理起来效果明显好很多，可以根据几乎一样的 prompt 生成预期的回答，比如

```
{
  "path": "Reports -> Products -> Bestsellers",
  "rationale": "The Bestsellers tab is located under Reports -> Products. Open it and filter the data for the year 2022 to view yearly performance."
}
```

看起来拆解问题还是很有必要的。

不过上述的 path 还是有点问题，中间的 “Products” 其实不需要点击，存在误导 agent 的可能里，可以从列表中去掉

在实验过程中也发现了 agent 会根据自己的上下文进行一些纠错的操作，比如

```mermaid
sequenceDiagram
    participant u as user
    participant m as main agent
    participant s as sub agent <br/>（navigation helper)

    u ->> m: What is the top-1 best-selling product in 2022
    note right of m: Advanced Reporting 为错误信息
    m ->> s: **Click the Advanced Reporting link** to access year-specific bestsellers data

    note left of s: Views； Bestsellers 为错误信息(没根据分号分割开)
    s ->> m: 推荐路径："Reports -> Advanced Reporting" <br>备选路径：["Reports -> BI Essentials", "Reports -> **Views； Bestsellers**"]
    note right of m: 这里 agent 实际操作时并没有被上述错误信息误导
   	m ->> m: 实际操作：Reports -> Bestsellers
```

4. 表单填写：除了上面提到的填写时间时没有样例和错误提示的问题外，有时还会遇到操作错误的问题。默认 prompt 给出的输入操作如下：

   ```
   `type [id] [content] [press_enter_after=0|1]`: Use this to type the content into the field with id. By default, the "Enter" key is pressed after typing unless press_enter_after is set to 0
   ```

   输入文本的操作应该类似于 `type [1350] [01/01/2022] [0] `，但是有时 agent 会输成 `type [1350] [01/01/2022] [press_enter_after=0 ] `，在实际执行时，输入内容被理解成 `01/01/20220`，就不是一个合理的日期了。这里感觉可以参考 claude plays pokemon 那样，把操作变成 tool，方便实现一些参数的定义和校验。

   ![image6](./img/image6.png)

   这块有时间尝试一下

   还有的时候进入页面后，发现在初始状态下数据为空，就直接认为不存在，返回 `stop [N/A]`

   ![image7](./img/image7.png)

   ```
   I'm considering the "Period" combobox, thinking it might need to be set to something different. The "From" and "To" fields need to be filled with True values; otherwise, we might end up with zero results. If these fields are empty, it’s hard to tell. The row stating "We couldn't find any records" is there too. Since the user asked for the top-selling product of 2022 but gets no records, I should suggest responding with "N/A" or stating there's no data available.
   ```

## 实验二：Reviews Analytics

任务：Tell me the the number of reviews that our store received by far that mention term "disappointed"

在之前的 prompt 优化基础上，agent 能很准确地进入相关的页面

![image8](img/image8.png)

但是由于筛选框使用得有问题：应该在 Review 一栏查找，但是这里输入到了 ID (即下面的操作 type [2589] [disappointed] [1])。虽然 agent 有意识到可以筛选 review，但是最后不知道为什么就把关键词填到了 ID 中去了

cot：

````
**Analyzing the Magento Admin page**

I'm currently observing the Magento Admin page, specifically the reviews section for products. The user's goal is to find out how many reviews mention the term "disappointed." To do this, I’ll need to search or filter by that keyword in the reviews. It looks like there are options to access "All Reviews" and a search field for filtering, which I should use to input "disappointed" for the results.

**Clarifying search functionality**

To find the reviews mentioning "disappointed," the simplest approach is to use the search box labeled "Search." I see there's a textbox where I need to input text for the search. There's also a button for "Search" and one for "Reset Filter." I want to ensure I'm using the correct field, as there's some confusing static text about data synchronization that isn't relevant. That's making it tricky to identify the right input, but I can still try typing into the search field.

**Identifying search fields**

I’m observing various elements on the page, such as column headers for 'SKU' and 'Review.' It seems there’s a 'Search' button that can filter reviews based on current inputs. There might also be a text field near the 'New Review' button, which could be useful. I really need to narrow down the correct id for the search textbox to look for "disappointed." I should explore more by trying to type into search fields, especially any near the header for better results.

**Considering search methods**

I could click the 'Search' button, but without any input, it might just apply existing filters. It seems smarter to use the "From," "To," and "Any" filters to narrow things down. However, I specifically want to count how many times "disappointed" shows up in the review texts. I could use the browser's search function, but I can't run the "find" command. I see relevant text boxes for "From" and "To" that might help refine the search further for my goal.

**Planning the search for "disappointed"**

I see there are two rows of reviews currently displayed, but I need to determine how many mention the word "disappointed." While I could scan these rows, there are 345 records overall, so I should scroll down for more. I want to filter or search using the "Review" column. I think I need to type "disappointed" into the textbox associated with the review section and then click the 'Search' button to get accurate results.

I'll proceed with typing into the textbox and initiate the search to find the exact count.

**Preparing to execute the action**

Okay, I need to follow the instruction to issue one action at a time, starting with summing up what I'm about to do. In summary, the next action I will perform is ```type [2589] [disappointed] [1]```. This will allow me to search for how many reviews mention "disappointed." Now I’m getting ready to execute this action, and I want to ensure it’s done correctly! Let's proceed with the plan!

````

操作后结果：

![image9](img/record/image9.png)

解决方法：

之前已经在 system prompt 中添加了如何在表单中填入时间描述，再继续添加下去可能会导致 context 变大，效果变差，也不便于维护。而且之前使用独立的 agent 引导主 agent 点击导航栏的效果不错，这里打算添加一个专门填写表单的 agent，输入表单内容和目标，输入如何填写表单。大致如下

```
{
    "type": "function",
    "name": "form_filler",
    "description": (
        "Suggest how to fill out a web form based on the objective and the form structure. "
        "Returns a JSON object describing field values, what to leave empty, and submission advice."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "objective": {
                "type": "string",
                "description": "User objective or goal for using the form.",
            },
            "form_structure": {
                "type": "string",
                "description": (
                    "Text description of the form structure (preferably extracted from the OBSERVATION): "
                    "field ids, labels, required flags, input types, placeholders, select options, and buttons."
                ),
            },
        },
        "required": ["objective", "form_structure"],
        "additionalProperties": False,
    },
    "strict": True,
},
```

但主 agent 不是很会使用，主要体现在两方面：

1. 在出现表单的时候经常不调用，仍然尝试自己填写。这个打算在 system prompt 中添加引导
2. 输入的内容有误，比如

   ```
   {
   	"objective":"Tell me the the number of reviews that our store received by far that mention term \\"disappointed\\"",
   	"form_structure":"textbox \'Search\' focused: True required: False"
   }
   ```

   form_structure 填写的是 1 所示的问号图标的 aom："textbox \'Search\' focused: True required: False"，而实际需要填的是 2 所示的表单。

   ![image10](img/image10.png)

   这是因为在 agent 看来 1 比 2 更像表单，2 的 aom 如下所示

   ```
   		[1348] table ''
   			[2225] row ''
   				[2226] columnheader '\xa0' required: False
   				[2227] columnheader 'ID' required: False
   				[2228] columnheader '↑ Created' required: False
   				[2229] columnheader 'Status' required: False
   				[2230] columnheader 'Title' required: False
   				[2231] columnheader 'Nickname' required: False
   				[2232] columnheader 'Review' required: False
   				[2233] columnheader 'Visibility' required: False
   				[2234] columnheader 'Type' required: False
   				[2235] columnheader 'Product' required: False
   				[2236] columnheader 'SKU' required: False
   				[2237] columnheader 'Action' required: False
   			[1350] row ''
   				[2238] gridcell 'Any' required: False
   					[2562] combobox '' hasPopup: menu expanded: False
   				[2239] gridcell '' required: False
   					[2565] textbox '' required: False
   				[1351] gridcell 'undefined \ue627 undefined \ue627' required: False
   					[1354] textbox 'From' required: False
   					[2567] button 'undefined \ue627'
   					[1356] textbox 'To' required: False
   					[2572] button 'undefined \ue627'
   				[2240] gridcell '' required: False
   					[2577] combobox '' hasPopup: menu expanded: False
   				[2241] gridcell '' required: False
   					[2580] textbox '' required: False
   				[2242] gridcell '' required: False
   					[2581] textbox '' required: False
   				[2243] gridcell '' required: False
   					[2582] textbox '' required: False
   				[2244] gridcell '' required: False
   					[2583] combobox '' hasPopup: menu expanded: False
   				[2245] gridcell '' required: False
   					[2586] combobox '' hasPopup: menu expanded: False
   				[2246] gridcell '' required: False
   					[2589] textbox '' required: False
   				[2247] gridcell '' required: False
   					[2590] textbox '' required: False
   				[2248] gridcell '\xa0' required: False

   ```

   llm 有时直接忽略了，有时认为它只是可能是一个表单。说明直接将页面转换成 aom 的操作，其实不能将语义完全表达清楚。

   ```
   I see there might be a filter form, potentially with the id "review_grid_filter_text." However, I'm not entirely sure. The best approach seems to be searching for text inputs labeled "Search" or "Filter" on the page. It appears that I’m looking at the Dashboard page of Magento Admin, which isn't what I want. I should either use the form filler tool if I had its structure or navigate to the "Marketing -> All Reviews" page as the nav planner suggests. Clicking "All Reviews" again seems sensible for loading content, but I should focus on issuing one action at a time.
   ```

   由于主 agent 识别表单的成功率太低了，因此将识别表单的逻辑也一起放到了 tool 中

TODO Memory :

记录各个页面的信息和作用，以及如何操作到这个页面，但是太适合直接用在 benchmark 上

https://github.com/MemoriLabs/Memori 这个可以直接接入 openai sdk
