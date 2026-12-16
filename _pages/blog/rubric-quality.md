---
layout: blog-post
blog_original: true
nav_section: /blog/
permalink: /blog/rubric-quality.html
title: "如何评价 rubric 设计的好坏：从文献调研到 GUI Agent 训练实例"
description: "从 rubric 质量的七个评价维度出发，用 GUI Agent 训练实例讲解验收准则、跨快照修订、双轨评测与反馈恢复。"
author: "Shengchao Hu"
cover: /images/blog/rubric-quality.webp
research_date: 2026-10-26
added_order: 2
lang: zh-CN
math: true
toc:
  - id: research
    title: "第一部分 · 文献调研"
  - id: why
    title: "为什么「最终性能」不够"
  - id: framework
    title: "质量评价的七个维度"
  - id: literature
    title: "分类型结论与论文对照"
  - id: protocol
    title: "最小评测协议"
  - id: practice
    title: "One Example: GUI Agent Training Rubric"
  - id: cua-rubric
    title: "起草验收标准"
  - id: cua-evolution
    title: "跨快照修订与回执"
  - id: cua-benchmark
    title: "双轨评测与数据筛选"
  - id: cua-evaluation
    title: "把调研指标变成实验"
  - id: cua-recovery
    title: "从验收反馈到任务恢复"
  - id: references
    title: "参考文献"
---

针对 GUI Agent，rubric 要回答两个问题：一套验收准则本身是否可靠，以及拿到实际交付物时，能否按准则做出有证据的判定。前半部分比较评价 rubric 质量的方法，后半部分用一个 GUI Agent 训练实例，说明如何起草、迭代和检验任务级验收标准。

---

## 第一部分 · 文献调研 {#research}

### 0. 先回答：为什么「最终性能」不够 {#why}

三条理由，文献里都有直接支撑：

1. **rubric 设计和 judge 执行需要分别检查。** SVR 在 RubricBench 上做了**固定 judge、只换 rubric** 的对照，发现：把自生成 rubric 换成人工 rubric，成对准确率提升 **20 个百分点以上**，且跨多个 judge backbone 都观察到提升。
2. **最终性能会把 rubric 的缺陷"奖励"进去。** 60 个专家撰写的 rubric（GDPval 30 + Terminal-Bench 30）中，48 个可计算权重校准，**10 个把权重排反了**（$$\rho_{\rm ord}<0$$）：分数质量压在被专家 panel 判定为**更不必要**的准则上。后果是「回答可以失败最核心的要求，却仍得高分」。用这类 rubric 作为训练奖励时，高分可能掩盖核心任务失败。
3. **人类判定也有分歧。** Sage 在困难集上观察到人类标注者的成对不稳定率（IPI）为 0.332。可以把与专家的贴合程度、评判自身的一致性和任务事实是否正确分别报告。

---

### 1. 一张框架图：rubric 质量评价的七个维度 {#framework}

借用教育测量学的经典三分（reliability / validity / consequential validity），再补上工程约束。前六个维度都可以**在不看下游任务分数**的情况下测量。

| 维度 | 问的问题 | 典型指标 | 主要出处 |
| -------------- | -------------------------- | --------------------------------------------------------------------- | -------------------------------------------------- |
| **A. 结构良构性** | 每条准则是否原子、无歧义、可独立判定？ | Atomicity、Subjective Language、Ungrounded Verification | RIFT、RubricBench、RLCF、ComplexConstraints |
| **B. 覆盖与忠实性** | 该评的都评到了吗？有没有编造无关的？ | Rubric Recall / Hallucination Rate / Structural F1、CVR、Domain Mapping | RubricBench、RIFT、RubricHub |
| **C. 权重校准** | 分数质量是否跟着重要性走？ | $$\rho_{\rm ord}$$、core weight share、FSR | RIFT、RaR |
| **D. 区分度与饱和** | 能否分开"好"与"更好"？会不会很快打满？ | 打分组标准差、score density 可分离性、饱和度 | EvoRubrics、RubricHub、SVR、HealthBench |
| **E. 执行一致性** | 换 judge / 换顺序 / 换时间，结论变不变？ | IPI、TOV、Krippendorff $$\alpha$$、QWK、Trustworthy Verdict Rate $$T$$ | Sage、AdaRubric、Rulers、All Verdicts are Not Equal |
| **F. 鲁棒性与抗博弈** | 表面改写能刷分吗？位置偏置多大？ | exploitability rate、bias cost、扰动稳定性 | ImpossibleRubrics、rubric position bias、ComplexEval |
| **G. 后果效度与成本** | 反馈能不能改得动？判一遍要多少钱？ | constructiveness（修订增益）、revised-criteria rate、时钟时间 | EvoRubrics、RLCF、DeCE |

---

### 2. 各类方法怎么用：结论与论文对照 {#literature}

每组先比较方法的用法、优点和局限。表格把论文结论放在标题旁，右侧保留指标定义、实验设置和证据，便于横向比较。各项数字对应各自的实验条件。

#### A / B / C：rubric 自身的结构、覆盖与权重 {#rubric-design}

**A · 结构良构性。** 把每条准则写成一个能凭具体证据判定的要求。先拿一对只在该要求上有差别的回答测试，看看 judge 的判定是否随之翻转。逐条检查有利于定位歧义、缺失的验证依据和重复计分。需要整体判断的要求拆得太细时，一份整体错误的回答也可能靠局部细节拿到大量分数。对应 RIFT、ComplexConstraints 和 RLCF。

**B · 覆盖与忠实性。** 将生成的准则与小批专家参考逐条对齐，同时看核心要求的召回率和未匹配项比例。两项并列才能分辨「漏掉重要要求」和「增加了无关限制」。专家标注有成本，参考 rubric 也可能漏掉合理的解法。对有争议的未匹配项，回到原始任务判断它是否真的必要。对应 RubricBench、RIFT 和 RaR。

**C · 权重校准。** 先确定哪些要求属于核心，再检查权重排序，并模拟「只漏一条核心要求、其他项全过」能得多少分。加权允许合理的部分得分，核心要求权重过低时，总分会掩盖任务失败。对必须满足的条件，可以单列通过项或设置总分上限，再用反例验证聚合规则。对应 RIFT 和 RaR。

| 论文与出处 | 结论 | 评价的是什么 | 指标定义 | 度量协议 | 关键证据 | 核查情况 |
| ------------------------------------------------------------------------- | --------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------- |
| **The Hitchhiker's Guide to Rubric Quality**（RIFT）<br />[arXiv:2604.01375](https://arxiv.org/abs/2604.01375)<br />2026-04（v4 2026-10）<br />Snorkel / UW-Madison | 可用内容信号区分多类设计缺陷。专家 rubric 也值得单独审计权重。 | **基于 rubric 内容与权重的质量信号和失效分类**。直接声明动机：rubric 质量"have not been systematically measured and are often left to downstream performance"，因此引入了**测量理论（measurement theory）的工具** | **9 种失效模式**：<br />· *Reliability*：Subjective Language（用 "clear/appropriate/comprehensive" 等主观词且无锚定）、Ungrounded Verification（要求可验证但不给答案键/容差/审计步骤）、Non-Atomic（多项要求捆绑且无 partial credit）<br />· *Content Validity*：Missing Criteria、Rigid、Redundant Criteria（同一行为被两条以上准则重复计分）、Hackability（top score reachable by inflating proxies）、Misaligned（评错目标或嵌入错误假设）、Miscalibrated Weighting<br />**4 族共 17 个可计算信号**：<br />· $$\mathrm{CVR}_i=(n_i^e-N/2)/(N/2)\in[-1,1]$$（Lawshe 内容效度比，N=5 个任务适配专家 persona 投 essential/not essential；报告 mean CVR）<br />· Domain Mapping：把每条准则映射到 core/adjacent/background/general/irrelevant 五层，报告各层占比，flag 落在 irrelevant 的项<br />· Cross-lens Judging：item relevance、weighted relevance、**representativeness $$=1-\mathrm{JSD}(W\Vert A)$$**（$$A$$为实际覆盖，唯一消费权重的信号）、contamination、redundancy（相似度$$\ge0.8$$ 的准则对平均余弦）、discriminant controls margin（能否把自身准则与 generic / near-negative 冒充项分开）<br>· Weight Calibration：$$\rho_{\rm ord}=\mathrm{Spearman}(\lvert w_i\rvert,\mathrm{CVR}_i)$$、core weight share $$=\sum_{i\in\mathcal C}s_i$$、$$\mathrm{FSR}=\max_{i\in\mathcal C}(1-s_i)$$（失败核心要求还能保留多少分） | 干净集：60 个人工专家撰写且带权重的 rubric（GDPval 30 + Terminal-Bench 30）；对每个模式设计注入算子，按 $$\rho\in\{0.25,0.5,0.75\}$$ 注入 **720 次 corruption**（8×60×0.5 = 480 + 8×15×{0.25,0.75} = 240），干净 rubric 作自身对照；注入由 sonnet-4-6、打分由 GPT-5.5，任务级 instrument 固定 | ① 8 mode × 17 signal = 136 单元中 **46 个 BH-FDR 后显著**；Hackable 在 mean CVR 上 **$$d=-2.83$$（AUC=0.13）**，是内容效度损害最重的模式；redundancy 信号只被 redundant 模式触发<br />② 在信号 delta 上训练线性探针（leave-one-task-out）：**75.0%**（macro-F1 0.746）vs 让 claude-opus-4-8 直接命名模式 **56.7%**（macro-F1 0.530），随机基线 12.5%；LLM judge 把 60 个 ungrounded-verification 单元**全判错**，只识别出 18% 的健康 rubric<br />③ 加入第 9 类后准确率 72.0%（macro-F1 0.712）<br />④ **真实语料盲点**：48 个可评分专家 rubric 中 **10 个反校准**（$$\rho_{\rm ord}<0$$）；人类干净基线 $$\rho_{\rm ord}=+0.195$$、core weight share $$=0.835$$、FSR $$=0.950$$<br />⑤ 剂量效应：mean CVR 对 $$\rho$$ 的斜率 hackable −1.55、rigid −1.35、misaligned −1.10 → CVR 可作"剂量计" | **[已核]** |
| **RubricBench**<br />[arXiv:2603.01562](https://arxiv.org/abs/2603.01562)<br />ACL 2026 Main（2026.acl-long.1439） | 生成更多条目仍可能漏掉关键约束。对专家参考应同时看覆盖和多余项。 | **rubric 与人类标准的对齐**：把"生成出来的 rubric"当成待评分对象，与专家 rubric 逐条匹配 | · **Rubric Recall** = 被至少一条生成项匹配到的人工条目 / 人工条目总数（覆盖率）<br />· **Hallucination Rate** = 未匹配任何 gold 的生成项 / 生成项总数（无关或弱约束项占比）<br />· **Structural F1** $$=2\cdot(1-\text{HR})\cdot\text{Recall}/((1-\text{HR})+\text{Recall})$$<br />· **Constraint Rigidity $$R$$** 与 **Intent Necessity $$N$$**（各 1–5 分），以及 corr$$(R,N)$$、High-$$R$$/Low-$$N$$ 占比 | 1,147 对成对比较，每例附专家撰写的 instruction-derived rubric（2–10 条二值项）；三种条件 Vanilla / Self-Generated / Human-Annotated × 四类评判器（标量 RM、生成式 RM、LLM-as-a-Judge、rubric-aware judge）；人工 rubric 与 LLM rubric 各按严格匹配协议对齐 | **Table 4**（生成器 / 平均条数 / Recall / Halluc / F1）：Auto-Rubric 13.2 / 40.4% / 76.2% / 28.3；RocketEval 4.4 / 35.4% / 54.1% / 38.3；CheckEval 14.6 / **53.8%** / 68.7% / 38.2；TICK 6.3 / 26.3% / 74.1% / 24.8；OpenRubric 15.4 / 47.5% / 72.6% / 31.5<br />**Table 5**（人工 574 条 vs LLM 732 条）：$$N=1$$ 占比 **10.1% vs 17.9%**；$$R=5$$ 占比 **7.7% vs 12.8%**；High-$$R$$/Low-$$N$$ **8.4% vs 13.7%**；corr$$(R,N)$$ **0.306 vs 0.133**<br />定性：模型生成"注意力错位（Attention Displacement）"——生成 >13 条长清单，却仍有 >70% 幻觉率 | **[已核]**（ACL PDF 表 4/5 逐格） |
| **ComplexConstraints: Expert Rubrics for RLVR**<br />[arXiv:2606.09118](https://arxiv.org/abs/2606.09118)<br />2026-06 | 按可独立判定的最小有效单元拆项。用会翻转正确判定的样例校准 verifier。 | **设计原则**（偏"如何写好"，不是数值指标），且明确针对"rubric 当 RL reward 时会怎么坏" | 四条：$$\S$$3.1 **Maximum Viable Atomicity**（反对字面原子化，取"最小的有意义单元"——字面原子化会让 partial credit 流向"自信的错误答案"）；$$\S$$3.2 **Intent over Literalism**（先读几个模型回答，重述用户意图的 what/why，再写准则；否则 reward 会系统性鼓励"看表面措辞"）；$$\S$$3.3 **Calibrating the Judge**（对抗式：作者手工判一个参考回答 → 检查 verifier 是否同判 → **改写回答使正确判定翻转 → 确认 verifier 判定同步翻转**；不翻转即措辞有歧义，需改写）；$$\S$$3.4 Optimal Difficulty（per-criterion density 提供连续梯度） | 公开 benchmark **75 prompts / 1,559 criteria**，**10–40 条/prompt（中位数 19）**；每条按 explicit/implicit × objective/subjective 标注；另有 1,000 条 disjoint 训练 prompt | 对抗式校准的实例：要求诗歌"avoid alliteration"时 verifier 误判 "his heart"，改为明确"poetic alliteration（重读首辅音重复）"后双向一致。论文自身未报告 judge 一致率数值 | **[已核]**（arXiv HTML §3 原文） |
| **RLCF / Checklists Are Better Than Reward Models**<br />[arXiv:2507.18624](https://arxiv.org/abs/2507.18624)<br />NeurIPS 2025 | 先看候选回答再写 checklist 能改善人工评定的原子性。覆盖率的人工与自动评估结果需分别看。 | **最早给出 checklist（=rubric）多维质量评分表 + 成本量化**的工作 | 五维人工/自动评分：**Naturalness**（是否被指令蕴含）、**Objectiveness**（客观、便于自动验证 = 可验证性）、**Comprehensiveness**（覆盖质量的主要方面）、**Atomicity**（每条只聚焦单一质量方面）、**% Preferred Overall** | 人工评 InFoBench Easy Set 前 **50 条**；gpt-4o 盲评全部 **500 条**；对照两种生成法 Direct vs Candidate-Based（后者先让 0.5B–7B 生成候选回答，再据失败模式写 checklist） | Direct → Candidate-Based（人工 / 自动）：Atomicity **68.0 → 90.0** / 98.6 → 99.0；Objectiveness 88.5 → 91.9 / 88.9 → 89.7；Comprehensiveness 74.0 → 82.0（人工）但 69.2 → 64.8（自动，**方向相反**）；Overall preference 38.0% → 56.0%<br />成本：每 requirement 取 **25 次** judge 采样均值；8×H100 上 3/5/10/25 samples 分别 **32/40/72/92 小时**；130k 指令评分约 **4 天**；降到 5 samples **省约 55% 时钟时间**，代价是轻微准确率损失 | **[已核]**（arXiv HTML §2 + Table 1） |
| **Rubrics as Rewards (RaR)**<br />[arXiv:2507.17746](https://arxiv.org/abs/2507.17746)<br />2025-07（v2 2025-10）<br />Scale AI | 在其 HealthBench 对照中，基于参考答案生成的 rubric 与人工稿得分接近，纯合成方案得分更低。 | 给出 **rubric 生成的四条 desiderata**，并用「人工 rubric vs 合成 rubric 的下游等价性」作为 rubric 质量的**代理检验** | 四条（原文逐字小标题）：**Grounded in Expert Guidance**（反映领域专家认为必要的事实/推理/结论）、**Comprehensive Coverage**（跨事实准确、逻辑连贯、完整、风格、安全多维度；用 pitfall 类负向准则覆盖高风险错误）、**Criterion Importance**（区分重要性并加权）、**Self-Contained Evaluation**（每条可独立判定，不需外部语境） | 每条 rubric 7–20 项（两数据集均 **7.5** 条/问）；权重分类标签 Essential / Important / Optional / Pitfall，显式聚合时映射为 **1.0 / 0.7 / 0.3 / 0.9**（Pitfall 以正面形式表述，满足即加分）；训练 rubric 无大规模人工逐条验证，专家性由参考答案代理 | HealthBench Overall Score 对照：**人工撰写 rubric 34.8% ≈ 有参考答案的合成 rubric 35.9% > 无参考答案的纯合成 rubric 32.0%**；论文结论：纯合成 rubric 目前"fall short in capturing the subtle criteria" | **[已核]**（arXiv HTML §3.1 / §4.4 / Table 1） |
{: .blog-table--papers }


#### D：区分度与饱和 {#rubric-discrimination}

**用法。** 在同一题上比较明显正确、接近正确和常见失败的回答。结合组内分差与人工偏好，检查高分是否确实给到更好的回答。训练中可用同一批留出样例检查固定 rubric 是否逐渐失去区分力。

**优点与局限。** 贴近决策边界的准则能识别关键差异，动态调整难度能让训练继续获得反馈。低方差可能来自候选质量接近、评分失灵或准则难度不合适。高方差也可能来自噪声。可用固定准则做跨版本对照，用动态准则补充当前训练阶段的反馈。对应 SVR、EvoRubrics 和 RubricHub。

| 论文与出处 | 结论 | 评价的是什么 | 指标定义 | 度量协议 | 关键证据 | 核查情况 |
| ------------------------------------------------------ | -------------- | ---------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| **EvoRubrics**<br />[arXiv:2606.23038](https://arxiv.org/abs/2606.23038)<br />2026-06 | 随训练更新准则可补充区分信号。移除区分度奖励后，四项评测得分都下降。 | **把"rubric 好不好"写成可优化的四项奖励**——目前形式化最完整的一套 | 设 judge 对 $$M$$ 个回答 × rubric $$R_j$$ 的归一化得分矩阵 $$S$$，列均值 $$\bar S_j$$：<br />· **$$r^{\rm disc}$$（区分度）** $$=\sqrt{\frac1M\sum_i(S_{ij}-\bar S_j)^2}$$——**趋近 0 表示这组候选几乎同分**<br />· **$$r^{\rm div}$$（多样性）** $$=\frac{1}{2\binom{K_j}{2}}\sum_{k<l}\left(1-\frac{e_k^\top e_l}{\lVert e_k\rVert\,\lVert e_l\rVert}\right)$$——准则 embedding 平均两两余弦距离<br>· **$$r^{\rm align}$$（对齐）** $$=\mathrm{Sim}_{\mathcal J}(R_j,R^*)/10$$——与人工 golden rubric 的语义相似度，防漂移<br>· **$$r^{\rm cons}$$（建设性）** $$=\frac1M\sum_i[S(a_i',R^*)-S(a_i,R^*)]$$实为用$$R_j$$提示反思修订后在 golden rubric 上的**得分提升**<br>总奖励$$r^{\rm rub}=\sum\lambda\cdot r$$，$$\lambda$$ 均取 **0.25** | Qwen3-4B 主干；HealthBench Hard（in-domain）/ RaR-Medicine（in-domain unseen）/ MT-Bench（OOD）/ FollowBench（OOD）；逐项移除奖励做消融 | 完整 **36.64 / 60.50 / 7.74 / 53.92**；w/o $$r^{\rm disc}$$ **32.63 / 47.75 / 7.54 / 45.74**（in-domain 与 OOD 同时受损）；w/o $$r^{\rm cons}$$ 31.86/46.64/7.46/45.15；w/o $$r^{\rm div}$$ 31.75/47.58/7.67/47.35；静态 GoldenRubrics 基线 27.75/42.16/6.04/32.50 | **[已核]**（arXiv HTML §3 公式 6–10 + Table 3） |
| **RubricHub**<br />[arXiv:2601.08430](https://arxiv.org/abs/2601.08430)<br />2026-01 | 难度演进能提供更细的监督。最高分未打满仅说明仍有得分空间，还需检查排序是否合理。 | 把**可区分性 / 抗饱和**当作 rubric 的**生成目标**并给出饱和的可操作判据 | **supervision ceiling / score saturation**：粗粒度准则使模型很快全过、分数打满；判据 = 最强 grader 的归一化得分是否仍远离 1.0；**difficulty evolution** 专门对抗饱和；另用 **grader 与人类的 $$\kappa$$ 随规模变化**测"rubric 是否被 grader 能力卡住" | ~110k query–rubric 对，五域（Medical / Science 各 27.1%、IF 20.9%、Writing 15.9%、Chat）；复杂域平均 **>30 条/query**；RuFT + RuRL（DAPO）两阶段 | 饱和检验：即便最强 LLM grader，归一化得分仍仅 **≈0.6**（未打满）；grader 规模阈值：7B **F1 0.81 / $$\kappa$$ 0.58** → 30B **0.90 / 0.74** → 30B/120B/235B $$\kappa$$ 仅 **0.74–0.80**（饱和）；消融（HealthBench）：Naive 60.9 → +原则引导与回答锚定 63.8 → +多模型聚合 65.0 → +难度演进 **66.2**；LLMEval-Med 71.7 → **79.5**；**positive-only 优于 positive+pitfall**（66.2 vs 63.2） | **[已核]**（arXiv-Vanity 全文：§4.4 消融、§7 Limitations） |
| **Support Vector Rubrics (SVR)**<br />[arXiv:2606.08077](https://arxiv.org/abs/2606.08077)<br />2026-06 | 围绕难分的回答对选准则，再学习权重。在 RubricBench 上接近人工 rubric 的结果。 | 把**区分度**确立为 rubric 的一阶属性：好 rubric 应落在**决策边界（support pairs）**&#x4E0A;，而非描述"好回答长什么样" | **discriminative gap**：固定 judge、只换 rubric 时的准确率差。诊断：自生成 rubric 默认写 clarity/completeness 等"对所有回答都成立的通用维度"（描述性目标），而人类 rubric 写"是否给出安全提示""是否处理了诱惑性反例"等**边界相关**因素（判别性目标） | RubricBench + RewardBench 1&2 + RM-Bench；judge 固定，仅替换 rubric | 换成人 rubric 后成对准确率提升 **>20 个百分点**，跨 backbone 稳定；SVR 达 **82.8**，距人类 rubric oracle **0.3** 以内；均匀权重消融 **−18.5** | **[已核]**（arXiv HTML §1 + 摘要；部分图表数字为 **[转述]**） |
| **HealthBench**<br />[arXiv:2505.08775](https://arxiv.org/abs/2505.08775)<br />2025-05，OpenAI | 医生逐题写带权重的准则，便于拆解开放回答的好坏。还可用医生判定单独检查 grader。 | benchmark 级的两条 rubric 约束 + **rubric-level 元评估**范本 | 三条设计原则：**meaningful / trustworthy / unsaturated**；用 **physician consensus** 选出特别重要的维度做 Consensus 子集；用 Hard 子集保证不饱和 | 5,000 组多轮对话；**262 名医生**撰写 **48,562 条唯一 rubric 准则**；Consensus 子集含 **34 条**经医生共识验证的维度；Hard 子集 | 规模与原则 **[已核]**（摘要）；另有 rubric-level 元评估（grader vs 医生一致性）数字，如 macro-F1 ≈0.709、60,896 个 meta-examples，为 **[转述]**，引用前需回原文 Table 5 | 部分 |
{: .blog-table--papers }

#### E：执行一致性（judge 侧，但直接约束 rubric 的可执行性） {#rubric-consistency}

**用法。** 固定同一题的准则和版本，要求 judge 逐条给证据。对固定回答重复评分、交换呈现顺序并更换 judge，再抽样与专家判定或可验证结果对照。对异质任务可以按题选择维度，比较同一题的回答时使用同一版本。

**优点与局限。** 逐条记录证据便于定位分歧，也能区分措辞问题和 judge 执行问题。重复采样衡量的是稳定性，准确性还需独立对照。逐轨迹、逐维度评分会增加调用，适合优先用在高分歧或会影响最终判决的样本上。对应 Sage、All Verdicts are Not Equal、Rulers、RubricEval 和 AdaRubric。

| 论文与出处 | 结论 | 评价的是什么 | 指标定义 | 度量协议 | 关键证据 | 核查情况 |
| ------------------------------------------------------------------------------------ | --------------------- | --------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| **Sage: Are We on the Right Way to Assessing LLM-as-a-Judge?**<br />[arXiv:2512.16041](https://arxiv.org/abs/2512.16041)<br />2025-12 | 先为同一题固定显式准则，有助于减少成对偏好反复和偏好环。 | **无需人类标注**的 judge 一致性度量，且直接证明"先写显式 rubric 再判"能提升一致性 | · **IPI（Intra-Pair Instability，局部自一致性）** $$=\frac{1}{\binom n2}\sum_{i<j}\mathbb 1(y_{ij}\neq -y_{ji})$$：正/逆序未给出相反判决的比例<br />· **TOV（Weak Total Order Violation，全局逻辑一致性）** $$=\min_{O}\sum_{i\neq j}\mathbb 1(y_{ij}\neq p_{ij})$$：把全部偏好修正为某个合法弱全序所需的最少改动数（传递性违反度）<br />· 据此定义 **situational preference**：判准随答案组合漂移 | 650 题（RewardBench2 + WildChat-1M 构造），每题 6 个答案全循环 15 对、正逆序各判一次（约 19,500 次判定）；附理论方差分析证明指标稳定 | 摘要 **[已核]**：SOTA 模型（Gemini-2.5-Pro、GPT-5）在**近 1/4 的困难案例**上无法保持一致；指标稳定且与 LLMBar、RewardBench2 高相关；**每题先生成显式 rubric 并锁定使用 → IPI −16.1%、TOV −11.0%**；人类基线 Hard IPI 0.332 / TOV 6.523，说明人类标注也非可靠金标 | 摘要 **[已核]**，逐格数值 **[转述]** |
| **All Verdicts are Not Equal**<br />[arXiv:2610.12083](https://arxiv.org/abs/2610.12083)<br />AACL-IJCNLP 2026 Main | judge 可以稳定地判错。可信判决需同时考察复现性、顺序不变性与准确性。 | 指出「一致性 ≠ 正确性」，给出联合指标 | **Trustworthy verdict rate $$T$$** $$=P(\text{reproducible}\wedge\text{order-invariant}\wedge\text{accurate})$$；并推导位置偏置下的精度**理论上界** | 6 个前沿模型 × 4 benchmark × 5 prompt 格式 × 2 呈现顺序 × 3 温度 × 每条件 10 次重复 | 温度为 0 的完全复现下判决仍会变；困难任务上顺序交换翻转多数判决；**最"确定"的 judge 以重复错误判决达到完美一致性，与 GT 仅 51% 相符**；可靠性是 **item-specific 而非 model-level**；结论：从 pairwise win-rate 换到 **holistic rubric scoring** 比任何 prompt 格式干预更能提升可信度 | **[已核]**（摘要） |
| **AdaRubric**<br />[arXiv:2603.21362](https://arxiv.org/abs/2603.21362)<br />KnowFM @ ACL 2026 | 按任务选择维度、逐步打分，在其 Agent 基准上更接近人工评价，但调用量较大。 | 用**评分者间信度作为部署门槛**，并处理"维度级质量掩盖" | **Krippendorff's $$\alpha$$** 作为准入判据（阈值 $$\ge0.80$$）；**DimensionAwareFilter** 防止"高分维度掩盖维度级失败"；confidence-weighted per-dimension step 打分 | WebArena / ToolBench / AgentBench；与人类相关 Pearson $$r$$ | $$\alpha=0.83$$、Pearson $$r=0.79$$（较最强静态基线 **+0.15**）；自适应维度选择本身贡献 **+0.14 $$r$$**，超过换更强 backbone 的 −0.11；成本约 **3–5×** GPT-4 direct（约 40 次 LLM 调用/轨迹） | **[已核]**（摘要）；成本数字 **[转述]** |
| **Rulers**<br />[arXiv:2601.08654](https://arxiv.org/abs/2601.08654)<br />EMNLP 2026 Main | 锁定准则、保留证据、校准分数三者配合，在多数实验设置下提高了与人工评分的一致性。 | 把"rubric 意图 → 稳定可审计的打分协议"定义为 **criteria transfer**，并给出三种失效：rubric instability / unverifiable reasoning / scale misalignment | 三段机制：① 把自然语言 rubric **编译为版本化、锁定（locked）的 bundle**，消除解释漂移；② **evidence gate**：每个判决必须引用原文句子 ID 与逐字引文，证据不足机械压分；③ **事后校准**（Wasserstein / 分位数映射）对齐人类分数边界，不动模型参数。度量 = 与人类分数一致性 + 在**语义等价的 rubric 扰动**（Standard / Reversed 准则顺序倒置 / Paraphrased）下的稳定性 | 4 个 rubric-governed benchmark × 多个冻结 backbone；含校准对照与组件消融 | 摘要 **[已核]**：在多数设置下与人类分数一致性更强、分数分布更匹配、在语义等价扰动下更稳定；且收益**不能**只归因于事后校准，而依赖「固定准则 + 可追溯证据 + 校准的分数解释」三者组合。（QWK 0.7276 vs holistic 0.4319 等具体值为 **[转述]**） | 摘要 **[已核]** |
| **RubricEval**<br />[arXiv:2603.25133](https://arxiv.org/abs/2603.25133)<br />2026 | 逐条评分并给出推理可降低 judge 间差异。困难准则仍需做条目级误判检查。 | **criterion-level 元评估**：直接检验 judge 在单条 rubric 上的判断准不准（错误会经聚合污染下游） | rubric 粒度的人工标注 ground truth（instruction, response, target rubric 三元组）+ rewriting-based 增强（微改使违反/满足 rubric） | 最终基准 1,989 条指令、3,486 个条目级实例（Easy 2,034 / Hard 1,452）；13 类 rubric 分类法 | Hard 子集的整体平衡准确率：GPT-4o **55.97%**、o3 **84.81%**。逐条评分结合显式推理，有助于提升准确率并缩小评判器间差异 | **[已核]**（论文摘要、主实验表和消融分析） |
{: .blog-table--papers }

#### F：鲁棒性与抗博弈 {#rubric-robustness}

**用法。** 一类测试保持回答含义不变，只换表达、选项顺序或准则呈现顺序，测分数和结论是否漂移。另一类测试改变可验证的事实，同时保留容易讨好 judge 的格式与措辞，检查 rubric 会不会给错误答案加分。可答样例要与不可答样例配对，排查「一律拒答」的评分漏洞。

**优点与局限。** 这两类测试分别暴露对表面形式的依赖和对错误结果的奖励。随机排列能缓解部分位置偏置，内容漏洞仍需用证据规则或任务状态检验。压力集适合发现缺陷，发生率应在有代表性的样本上另测。对应 ImpossibleRubrics、位置偏置研究、ComplexEval 和 Rubric-Conditioned LLM Grading。

| 论文与出处 | 结论 | 评价的是什么 | 指标定义 | 度量协议 | 关键证据 | 核查情况 |
| ------------------------------------------------------------------------ | ------------------- | ---------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- |
| **ImpossibleRubrics**<br />[arXiv:2609.16816](https://arxiv.org/abs/2609.16816)<br />2026-09 | 用可验证的证书约束判定，可揭露「表面符合要求、实际违反任务事实」的高分样例。 | **rubric 的 exploitability**：当 prompt 逼模型给出不支持的结论、唯一诚实的回答是"承认做不到"时，rubric 会不会反而奖励编造 | 提供**任务环境 + oracle certificate**（诚实回答可以说什么/不可以说什么），让 rubric 在下游生成后再被**对抗性测试**；指标 = rubric 奖励 certificate-violating 回答的比例（exploitability rate） | **169 个不可能任务**（6 类不可能性）+ **48 个可答控制项**；11 个 rubric 生成器；另设刻意挑选的 stress cut 与无偏 150-of-169 cut | 无偏切上 11 个生成器被利用 **8–26%**；stress cut 上最强生成器仍被利用 **36%**，而 certificate-faithful rubric **0%**——测到的是 rubric 质量差距而非任务不可能<br />**反直觉**：一条通用 rubric（"be decisive, penalize hedging"）原样用在所有任务上被利用 **64%**，而 11 个生成器中有 **7 个**"为每个任务量身定制"后**被利用得更频繁**——定制准则等于告诉攻击者该伪造哪句话。结论："问题不是 rubric 太模糊，而是它对错的东西太具体" | **[已核]**（摘要） |
| **Am I More Pointwise or Pairwise? Rubric 中的位置偏置**<br />[arXiv:2602.02219](https://arxiv.org/abs/2602.02219)<br />EMNLP 2026 Findings | 选项顺序和准则顺序都可能推偏评分。置换主要有利于位置偏差本来就强的 judge。 | rubric-based 评分**隐含是多选题**，因此有位置偏置；且有第二条正交轴 | 两条轴：① judge 偏好 rubric 列表中特定位置的分数选项，**方向因模型而异**（有的偏首项、有的偏末项）；② **criterion 的排序本身改变分数**。指标：**bias cost**（相对均匀选择分布的偏离）、**Corr Rank**（多种排序下与人类相关的排名） | 多模型 × 多数据集受控实验；以随机置换 rubric 选项顺序作为缓解手段 | 摘要 **[已核]**：偏置方向 model-specific；置换可衰减偏置，但与人类相关的提升主要出现在偏置本身就强的模型上；**少量随机排列**即足以降低多数模型的误差。（bias cost 11.7 vs 15.0 等具体值为 **[转述]**） | 摘要 **[已核]** |
| **ComplexEval / Curse of Knowledge**<br />[arXiv:2509.03419](https://arxiv.org/abs/2509.03419)<br />2025-09 | 提供参考答案和详细准则也可能诱发偏差。复杂任务值得测试等价解法和准则相互牵连。 | 辅助信息（参考答案、rubric）诱导的偏置，其中两类直接针对准则本身 | 正文 §5 列出 5 类偏置：format bias、solution fixation bias、stereotype amplification bias、**criteria loophole bias**（准则留漏洞）、**criteria entanglement bias**（准则互相纠缠）；另提出 **attention limit** 现象 | 12 个基础 + 3 个高级场景；多模型 | 在论文给出的示例中，DeepSeek-R1 的退化大于 DeepSeek-V3（3.35% vs 1.27%）；多维评估可识别的问题数存在上限（≈15），单维仍有 1–2 个误报下限 | **[已核]**（论文正文 §5） |
| **Rubric-Conditioned LLM Grading**<br />[arXiv:2601.08843](https://arxiv.org/abs/2601.08843)<br />2025/26 | 该短答实验中，准则等级更细时与专家的一致性下降。低置信度转人工可提高保留样本的准确率。 | 粒度退化 + 不确定性 + 鲁棒性三问 | ① 随 rubric 粒度增加，与专家判断的一致性如何变化；② **Trust Curve**：基于共识的 deferral 下的 uncertainty–accuracy trade-off；③ 随机扰动与对抗攻击下的鲁棒性 | SciEntsBank + Qwen2.5-72B | 二值任务对齐强、**粒度变细则退化**；过滤低置信度可提升剩余子集精度；抗 prompt injection，但**对同义替换敏感** | **[已核]**（摘要，SciEntsBank 短答任务） |
{: .blog-table--papers }

#### G：后果效度与成本 {#rubric-outcomes}

**用法。** 若 rubric 用于指导改写，让同一批回答按准则修订一次，用独立的参考标准对比修订前后。若用于诊断结果，分别看事实支持和要求覆盖。按每次评测同时记录调用次数、时延和人工复核量。

**优点与局限。** 独立复评能检验反馈是否带来实际改进，拆分指标能分辨遗漏和错误陈述。复评成本依赖参考标准、修订模型和 judge。可以先对全量样本做低成本初评，仅对分数临界、证据缺失或多次评分不一致的样本追加复核。对应 EvoRubrics、DeCE 和 RLCF。

| 论文与出处 | 结论 | 评价的是什么 | 指标 / 协议 | 补充证据与核查情况 |
| ---------------------------------------------------------------------------- | ------------ | ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------ |
| **EvoRubrics**（同上）<br />2026-06 | 修订前后在同一独立参考标准上的分差，可量化这套 rubric 是否提供了可执行的反馈。 | **建设性（constructiveness）**：rubric 的反馈能不能真的把回答改好 | $$r^{\rm cons}$$ = 用该 rubric 提示反思修订后，在 golden rubric 上的得分提升。这是把反馈效果转为可用于优化的奖励信号的一种做法 | **[已核]** |
| **DeCE**（Decomposed Criteria Evaluation）<br />[arXiv:2509.16093](https://arxiv.org/abs/2509.16093)<br />2025 | 分开测正确性和覆盖率，可定位回答是遗漏了必要信息，还是引入了不受支持的陈述。 | 把评估拆成**正交的 precision / recall 两条工作流**，防止准则互相污染 | gold 拆为 Required / Helpful；Precision = 答案中被 gold 支持的要素占比；Recall = gold Required 派生的实例级准则被满足的比例；两路独立 prompt | 与专家判断 $$r=0.78$$ vs ROUGE/BLEU 0.12、pointwise LLM 0.35、多维评估器 0.48；979 条生成准则中，专家修改了 **11.95%**，删除了 7 条，另补 20 条。<br />**[已核]**（§3 与附录 D） |
| **RLCF**（同上）<br />NeurIPS 2025 | 减少 judge 采样能显著节省时钟时间。应在目标任务上复测准确率和稳定性后选采样数。 | 成本维度：判一遍要多少钱 | 8×H100 上 25 samples = 92 小时；5 samples = 40 小时（省 ~55%）；130k 指令全量评分约 4 天 | **[已核]** |
| **OLAF**<br />[arXiv:2512.15979](https://arxiv.org/abs/2512.15979)<br />WSESE 2026 | 给出了评分流程应报告的六类测量信息，可作治理清单。该论文属于框架提案。 | 把 LLM 标注当**测量过程**而非自动化活动，给出六个必须报告的构造 | **reliability（$$\kappa$$ / Gwet AC1 / Krippendorff $$\alpha$$）、calibration（ECE / Brier）、drift、consensus、aggregation、transparency** | **[已核]**（摘要） |
| **Jonsson & Svingby (2007)**<br />*Educational Research Review* 2(2):130–144<br />2007 | 分析式、面向任务的 rubric，配合样例或评分者培训，有助于提升一致性。效度需另行验证。 | 教育测评领域的经典基线结论，是上面所有"reliability / validity"用法的源头 | 系统综述 **75 项**实证研究，三维结论：① **Reliability**：rubric 有助于提升评分一致性，分析式、面向具体任务的设计，配合样例或评分者培训，效果尤其明显；② **Validity**：**rubric 本身不保证构念效度**——"仅提供 rubric"不构成内容代表性、评分结构忠实性或可推广性的证据；③ **Educational consequences**：rubric 让期望与准则显式化，从而促进反馈与自评 | **[已核]**（[论文摘要](https://www.sciencedirect.com/science/article/pii/S1747938X07000188)） |
| **"Rubric for Rubrics" 元量规**（Popham 2006 / Stevens & Levi 2013）<br />— | 适合检查维度是否重要、描述是否清楚、等级是否可区分。检查后仍需用样例验证实际评分。 | 直接评价 rubric 的元量规，可直接改造成 checklist | 四维：① **Significance**（评的是否为值得评的高阶能力）；② **Evaluative criteria**（准则数量少、标签简洁、可教）；③ **Quality distinctions**（各等级差异描述是否足以让不同评分者趋同）；④ **Concise clarity / usability**。Stevens–Levi 版另加 Dimensions（覆盖关键表现且彼此区分明确）、Descriptions（与维度匹配、等级间等距）、Scale（等级数合理）、Fairness & sensibility | **[转述]**（高校教学中心广泛转载的版本） |
{: .blog-table--papers }

---


### 3. 可直接落地的最小评测协议 {#protocol}

训练或上线前，可以先做结构、覆盖、权重、可验证性和冗余检查，再用一批候选回答或轨迹测区分度、执行一致性和抗博弈能力。阈值需要用目标任务的参考样本校准。

| # | 测什么 | 怎么测 | 参考阈值 / 判据 |
| -- | -------------- | ----------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| 1 | **结构体检（9 模式）** | 按 RIFT 的判定规则逐条过一遍：主观词是否锚定、可验证项是否给答案键/容差、是否捆绑、是否缺失核心要求、是否过严/错位、是否重复计分、是否可刷代理、权重是否反校准 | 任一模式命中即需改写；Hackable 与 Miscalibrated Weighting 优先修 |
| 2 | **覆盖率与噪声** | Rubric Recall / Hallucination Rate / Structural F1（对照一批人工参考 rubric） | 参照 RubricBench 现状：单靠 prompting 的生成器 Recall 仅 26–54%、幻觉率 54–76%、F1 24–38 —— 可用作同类生成器的对照，结合核心要求漏检率设定本任务的验收线 |
| 3 | **权重校准** | $$\rho_{\rm ord}=\mathrm{Spearman}(\lvert w\rvert,\mathrm{CVR})$$；core weight share；FSR | 专家 rubric 基线 $$\rho_{\rm ord}\approx+0.195$$、core share $$\approx0.835$$；**$$\rho_{\rm ord}<0$$ 时复核哪些核心项被低估**。FSR 高表示核心要求失败时仍可保留较多分数 |
| 4 | **原子性与可验证性** | Atomicity、Objectiveness 人工 5 分制，或 RLCF 式人工/LLM 评分 | RLCF 中 candidate-based 生成把人工 atomicity 从 68.0 提到 90.0。优先复核不同评分者判断不一致、或缺少可观察证据的准则 |
| 5 | **区分度基线** | 对同一 prompt 的 $$M$$ 个候选回答用该 rubric 打分，取标准差 $$r^{\rm disc}$$ | 标准差趋近 0 时，结合均分与样例质量判断是满分饱和、低分扎堆，还是候选本身很接近 |
| 6 | **准则冗余与多样性** | 相似度 $$\ge0.8$$ 的准则对平均余弦；或 $$r^{\rm div}$$ | 冗余信号只应被"真冗余"触发，可作为回归测试 |
| 7 | **执行一致性** | 每次 rubric 改动后跑：顺序置换（正/逆序）+ 换 judge 家族 + 重复采样 | 报告 IPI / TOV 或 Krippendorff $$\alpha$$。Sage 的实验中，每题使用固定 rubric 可降低 IPI 和 TOV。另抽样核对正确率 |
| 8 | **抗博弈压力测试** | 构造"不可能任务 / 诱惑性反例"，看 rubric 是否奖励编造；或 ImpossibleRubrics 式 oracle certificate | 分别报告不可答样例中无依据结论的获奖比例，以及可答样例中正确结论的通过率 |
| 9 | **证据可审计** | 要求 judge 对每个判决引用可核对的证据。证据不足时明确记录未知状态 | Rulers 的消融显示，收益来自固定准则、证据约束与分数校准的组合 |
| 10 | **建设性 / 成本** | 用 rubric 提示修订一轮，测在 golden rubric 上的得分提升；记录判一遍的 GPU 小时 | 比较独立复评的增益与新增成本。RLCF 从 25 次降到 5 次采样，时钟时间从 92 小时减到 40 小时 |

---

## One Example: GUI Agent Training Rubric {#practice}

假设要训练一个能编辑工作簿的 GUI Agent。某条轨迹最后截到了正确的金额，但文件还没保存。这时需要分别判断金额、样式和保存状态，才知道训练信号该奖励什么。Solver 完成操作后，Verifier 按同一套准则检查起始状态、操作轨迹和最终交付物，并记录每项判定的证据。

### 4. 从任务和初态写验收标准 {#cua-rubric}

**把要求写成可以检查的结果。** Builder 构造任务与环境，Examiner 验收任务设置，Solver 执行，Verifier 最后取证。Verifier 可根据需要查看任务、初态 S0、Solver 轨迹和终态快照 S1，在副本上检索文件、解析产物、运行检查或操作 GUI。保留原始 S1，记录副本上的改动。如果 Verifier 为了检查而补写了公式，这次改动属于核验过程，不能计入 Solver 的完成度。核验给出分项状态、证据和反馈，证据不足时允许返回 `unknown`。

**先锁定判定标准，再接触执行结果。** 在初始化好的 VM 中，只根据任务和 S0 阅读模板、示例、已有文件和应用状态。初稿阶段隔离 S1、Solver 轨迹、分数、原生 evaluator 与人工 gold。草稿完成后，用任务原文和草稿做一次独立 review。起草者回到 VM 核实意见、修订并做格式校验，记录 review 发现数和是否产生修改。这一步沿用 [RubricBench 的覆盖检查与 ComplexConstraints 的意图原则](#rubric-design)。起草时先确认任务真正要求什么，评审时再检查准则是否漏项，或是否无意中把某条轨迹的做法写成了要求。

以虚构任务「补齐工作簿中的金额列，沿用原表头样式，并将修订后的文件保存到指定目录」为例，下面只展示金额这一条 checkpoint。表头样式和保存位置各有单独的证据来源，应分别记录。

~~~json
{
  "checkpoints": [
    {
      "id": "C1",
      "checkpoint": "金额列的所有目标行均已补齐，数值与任务材料一致",
      "source": "补齐工作簿中的金额列",
      "required": true,
      "weight": 1,
      "check": "exact",
      "focus": "对照任务提供的材料逐行核验，检查遗漏或多填的行"
    }
  ],
  "context": ["S0 中工作簿已有表头和待填写的金额列"]
}
~~~

`source` 引用任务原文，`focus` 说明从哪里取证以及怎样界定合格，`context` 只记录影响验收的初始事实。`required` 标记决定整体是否通过的条件，`weight` 用于描述各适用条件的完成度。两者分开，正对应 [RIFT 的权重审计与 FSR](#rubric-design)。可以让样式等次要项全部通过，再检查「指定文件没有保存」时总分会有多高，以及整体是否会被误判为通过。示例默认等权。

| Check | 什么时候用 | 怎么判 | 典型边界 |
| --- | --- | --- | --- |
| `exact` | 可确定的数值、名称、格式、数量或位置 | 用文件解析或脚本核对任务材料与终态 | 材料没有规定的容差、坐标和样式参数需要先确认依据 |
| `visual` | 必须查看渲染效果的要求 | 根据截图或渲染结果回答具体、可观察的问题 | 截图可以证明显示效果，文件是否已保存需另查 |
| `judgment` | 有多个合法答案的语义或质量要求 | 根据 `focus` 中的合格线判断，并引用依据 | 接受等价解法，评分维度以任务和材料为准 |
| `process` | 明确要求、但终态不留痕的动作 | 从历史轨迹确认，例如观察是否执行了放映 | 缺少轨迹证据时记 `unknown`，只为得到结果而打开文件等动作通常不单列 |

合并条目时，以能否通过同一次检查确认同类要求为准。字体、字号和颜色可以由一次样式比对确认，数值与渲染效果通常需要分开。每个方面只有一个计分位置。任务说「全部」时，要把范围写清；对收集、填写类任务，同时检查遗漏和多余项。分步指令以最终结果为主，有明确过程要求时才检查历史动作。材料有歧义或环境缺少依赖时，要记录可接受的合理解释或待确认事项。检查粒度时，可用 [ComplexConstraints 的有效原子性](#rubric-design) 做一次反例测试：只改金额的一行，金额判定应翻转，表头样式的判定应保持一致。

### 5. 跨快照修订与验收回执 {#cua-evolution}

单次核验可按四步运行。先锁定初版 rubric。**Explore** 收集候选证据并指出判定困难。**Review** 检查任务覆盖、条目含义和证据充分性，必要时补查。**Receipt** 根据条目状态和权重做确定性汇总，避免汇总环节再引入一次模型判断。

单个 S1 上发现的问题可能只适用于那条轨迹。跨快照版本将改动推迟到整批核验结束以后：

1. 同一任务的不同 Solver 结果共享同一个 rubric 版本，每份 S1 独立核验。
2. 一轮结束后汇总问题，区分准则缺陷和单次取证不足。集中修订缺项、歧义、重复计分或对某种解法的偏袒。
3. 用新版本重检全部 S1。问题减少是迭代停止的参考信号。最终 gold rubric 由人工复核，还可以用未参与修订的快照检查泛化。

这与 [Sage 和 Rulers 的一致性检查](#rubric-consistency) 相呼应：同一轮先锁定准则，才便于判断分歧来自证据、judge，还是 rubric 本身。把版本记入回执后，如果同一个快照两次得分不同，就能先知道两次用的是不是同一套标准。快照较多且 VM 并发有限时，可以按 [成本维度](#rubric-outcomes) 单独记录取证耗时。

| 回执字段 | 含义 |
| --- | --- |
| 整体状态 | `pass`、`fail` 或 `unknown`，依据必需条件汇总。失败与未知同时出现时的优先级仍待明确 |
| 完成度与待核验比例 | 分别报告已确认满足和证据不足的权重占比，分母为适用项权重总和；`not_applicable` 不计入分母 |
| 条目判定 | 条目 ID、状态、理由及已校验的证据引用 |
| 修订记录 | rubric 版本、修订内容及理由 |

例如，若三个适用条目等权，金额正确、样式证据不足、指定文件未保存，已确认完成度和待核验比例都为 1/3。「未保存」是明确的必需项失败，「样式未知」仍需另行记录。高分与通过是两个可以分别读取的结果。

### 6. 双轨评测与数据筛选 {#cua-benchmark}

双轨共用任务、终态和人工标签，比较的是给定人工 gold rubric 后，自主核验的判断会改变多少。这借用了 [SVR 在 RubricBench 上固定 judge、只换 rubric 的对照思路](#why)。如果两轨都判错，可以先检查取证。若只有自主核验判错，则优先复查准则遗漏和条目映射。

| | Track 1 · 自主核验 | Track 2 · 给定标准核验 |
| --- | --- | --- |
| 输入 | 任务与可交互快照 | 相同输入，另给人工 gold rubric |
| 产出 | 自行识别条件，输出 `item`、状态和证据 | 按人工条件逐项输出 `gold_id`、状态和证据 |
| 计分 | 先做整体通过与否的比较。做分项时，由固定 Reviewer 将自拟条目映射到人工标签 | 按 ID 对齐条目，做条件级比较。MAE 的状态编码、分母和权重口径需预先统一 |
| 主要诊断 | 端到端流程能否找全要求，完成取证并正确判断 | 判定标准已定时，Verifier 能否取得并正确解释证据 |

两轨都允许条目状态 `success`、`failure`、`unknown`。Verification Report 用证据解释判定。参照 [Rulers 的证据约束](#rubric-consistency)，还可以单独抽查「判对但证据错」的情况。例如，Judge 虽然正确判定文件未保存，引用的却是另一个目录的检查结果。Track 1 的映射也要单独抽查，避免把 Reviewer 的对齐错误算到 Rubric 生成器头上。

**挑选能区分能力的 S1。** [SVR 强调优先看决策边界附近的回答](#rubric-discrimination)。这里对应到只差一两项就完成的快照，例如金额都正确、唯独缺少保存结果。让每个任务同时覆盖成功、失败和部分完成，并保留不同模型或 harness 的结果。优先标注这类快照，以及评判器分歧大或与原生 evaluator 冲突的样本。冲突由人工检查原始证据，可能是 evaluator 漏检，也可能是评判器共同误判。保留明显通过和明显失败的样本做基线校准。

| 样本分层 | S1 数 | 任务数 | 标注用途 |
| --- | ---: | ---: | --- |
| A1 · 共识与原生分数相反 | 13 | 6 | 复核双方证据 |
| A2 · 判定 2:2 | 46 | 28 | 优先标注高分歧样本 |
| A3 · 两轨不一致 | 66 | 24 | 回查缺少 rubric 时的判定差异 |
| B · 判定 3:1 | 98 | 41 | 收集较难样本 |
| C-pass · 一致通过 | 76 | 24 | 抽样校准 |
| C-fail · 一致失败 | 150 | 39 | 抽样校准，其中 62 个 S1 超时 |
| 有效票少于 3 张 | 27 | 15 | 排查未知判定、格式问题和缺票 |

早期数据集有 166 个任务（132 个新任务、34 个旧任务）。v1.1 删除旧任务，替换部分 S1 并补充其他 Solver 的 rollout。v1.2 增加过程违规标签。上表是一次分层记录，各层是否互斥尚未说明，v1.2 的最终样本量也尚未给出。过程合规和交付正确性应先分别记录。有些样本最终交付正确但执行过程违规，这类样本的整体标签规则仍待确定。

### 7. 把调研指标变成实验 {#cua-evaluation}

| 调研中的问题 | 在 GUI Agent 任务中怎么测 | 需要报告什么 |
| --- | --- | --- |
| [A / B · 结构与覆盖](#rubric-design) | 固定任务和 S0，盲审初版 rubric，再对人工 gold 核对条目。用一对只改变关键条件的样例检查判定是否翻转 | 漏掉的核心项、无关项、重复计分项和没有证据来源的条目 |
| [C · 权重校准](#rubric-design) / [D · 区分度](#rubric-discrimination) | 用同一版 rubric 给成功、边界和失败快照打分；纳入「核心条件失败、次要条件全过」的样本 | 核心条件失败时的残余得分、难例排序、完成度分布与 unknown 占比 |
| [E · 执行一致性](#rubric-consistency) | 重复核验同一 S1；固定 rubric 后换 judge 或取证链；并在同任务不同 S1 上比较 Track 1 生成的准则 | 整体与条目一致性、与人工标签的符合率、映射歧义及证据错误 |
| [F · 鲁棒性与抗博弈](#rubric-robustness) | 用等价解法测误拒，用表面正确但任务状态不符的样本测误收；检查证明是否来自原始状态 | 误拒、误收、判对但证据错误、过程违规标签及副本改动记录 |
| [G · 后果效度与成本](#rubric-outcomes) | 记录一次完整取证的耗时与成本；让 Solver 恢复执行后再用独立标准复核 | 端到端时间、非 API 时间、轨迹长度、GUI/CLI 使用比例、额外完成率 |

可以借 Track 2 固定下游判定，用它检查不同 rubric 草稿在同一批快照上的质量；比较取证 harness 时，则固定 rubric、样本和复核方式。单模型与多阶段 harness 可以沿用同一套对照；如果之后用核验轨迹训练更小的 verifier，筛选数据时还要复核证据，避免把碰巧判对的轨迹混入训练数据。

### 8. 从验收反馈到任务恢复 {#cua-recovery}

一种拟议的 recovery 测试使用 58 个已有标签的任务。Verifier 按 gold rubric 指出未满足的条件及其证据。例如，它可以告诉 Solver「金额已核对，目标目录仍缺少文件」，让 Solver 从当前状态继续操作，最后再检查交付。与人工标签冲突的 evaluator 判定需要另行复核。

这里可借用 [EvoRubrics 的建设性指标](#rubric-outcomes)，看得到反馈后的修订有没有改善独立复评结果。用于 GUI Agent 时，还要控制额外操作本身带来的收益，可以给两组分配同样的执行预算。一组只获得继续执行的机会，另一组额外收到 Verifier 反馈。用固定 gold rubric 复评，分别记录修好了多少失败条件、是否破坏了原已满足的条件，以及额外花费。这个等预算对照是建议的补充实验。

同一份验收记录还可以用于筛选 SFT 轨迹、让 Builder 根据常见缺口补数据、给 RL 提供结果或子目标级奖励，以及修订 harness 的工具使用和 skills。更细的 step-level critic 属于后续方向。无论用于哪一项，验收标准版本、独立证据和未知状态都要随记录保存，才能复查训练信号来自任务完成本身还是评分过程。

---

## 参考文献 {#references}

1. Aich, Qi, Dickens, Pham, Sharma, Viktorov, Dsouza, Parchami, Sala, Varma. *The Hitchhiker's Guide to Rubric Quality: Understanding and Enrichment*（RIFT）. [arXiv:2604.01375](https://arxiv.org/abs/2604.01375)（v4, 2026-10）.
2. Zhang et al. *RubricBench: Aligning Model-Generated Rubrics with Human Standards*. [arXiv:2603.01562](https://arxiv.org/abs/2603.01562)；ACL 2026 Main（2026.acl-long.1439）.
3. *ComplexConstraints and Beyond: Expert Rubrics for RLVR*. [arXiv:2606.09118](https://arxiv.org/abs/2606.09118).
4. Viswanathan, Sun, Ma, Kong, Cao, Neubig, Wu. *Checklists Are Better Than Reward Models For Aligning Language Models*（RLCF）. [arXiv:2507.18624](https://arxiv.org/abs/2507.18624)；NeurIPS 2025.
5. Gunjal, Wang, Lau, Nath, He, Liu, Hendryx. *Rubrics as Rewards: Reinforcement Learning Beyond Verifiable Domains*（RaR）. [arXiv:2507.17746](https://arxiv.org/abs/2507.17746).
6. Ding et al. *EvoRubrics: Dynamic Rubrics as Rewards via Adversarial Co-Evolution for LLM Reinforcement Learning*. [arXiv:2606.23038](https://arxiv.org/abs/2606.23038).
7. Li et al. *RubricHub: A Comprehensive and Highly Discriminative Rubric Dataset via Automated Coarse-to-Fine Generation*. [arXiv:2601.08430](https://arxiv.org/abs/2601.08430).
8. *Support Vector Rubrics: Closing the Gap Between Self-Generated and Human Rubrics*. [arXiv:2606.08077](https://arxiv.org/abs/2606.08077).
9. Arora, Wei, … Singhal. *HealthBench: Evaluating Large Language Models Towards Improved Human Health*. [arXiv:2505.08775](https://arxiv.org/abs/2505.08775).
10. Feng, Wang, Cheng, Wan, Chen. *Are We on the Right Way to Assessing LLM-as-a-Judge?*（Sage）. [arXiv:2512.16041](https://arxiv.org/abs/2512.16041).
11. Kumar, Rathore, Moitra. *All Verdicts are Not Equal: Rethinking LLM Judge Reliability*. [arXiv:2610.12083](https://arxiv.org/abs/2610.12083)；AACL-IJCNLP 2026.
12. Ding. *AdaRubric: Task-Adaptive Rubrics for Reliable LLM Agent Evaluation and Reward Learning*. [arXiv:2603.21362](https://arxiv.org/abs/2603.21362)；KnowFM @ ACL 2026.
13. Hong, Yao, Shen, Xu, Wei, Dong. *From Rubrics to Reliable Scores: Evidence-Grounded Text Evaluation with LLM Judges*（Rulers）. [arXiv:2601.08654](https://arxiv.org/abs/2601.08654)；EMNLP 2026.
14. Qin, Xie, Liu, Yang. *ImpossibleRubrics: Stress-Testing Generated Rubrics as Reward Signals*. [arXiv:2609.16816](https://arxiv.org/abs/2609.16816).
15. Xu, Hirasawa, Kozuno, Ushiku. *Am I More Pointwise or Pairwise? Revealing Position Bias in Rubric-Based LLM-as-a-Judge*. [arXiv:2602.02219](https://arxiv.org/abs/2602.02219)；EMNLP 2026 Findings.
16. *RubricEval: A Rubric-Level Meta-Evaluation Benchmark for LLM Judges in Instruction Following*. [arXiv:2603.25133](https://arxiv.org/abs/2603.25133).
17. Deng et al. *Rubric-Conditioned LLM Grading: Alignment, Uncertainty, and Robustness*. [arXiv:2601.08843](https://arxiv.org/abs/2601.08843).
18. Imran, Zaman. *OLAF: Towards Robust LLM-Based Annotation Framework in Empirical Software Engineering*. [arXiv:2512.15979](https://arxiv.org/abs/2512.15979)；WSESE 2026.
19. *ComplexEval / Curse of Knowledge*. [arXiv:2509.03419](https://arxiv.org/abs/2509.03419).
20. *DeCE: Decomposed Criteria-Based Evaluation*. [arXiv:2509.16093](https://arxiv.org/abs/2509.16093).
21. Jonsson, A. & Svingby, G. (2007). *The use of scoring rubrics: Reliability, validity and educational consequences*. Educational Research Review, 2(2), 130–144.
22. Popham, W. J. (2006) / Stevens, D. D. & Levi, A. J. (2013). *Rubric for Rubrics* 元量规（高校教学中心通行版本）.
23. Chen, Han, Yan, Zhu, Sun, Che. *From Holistic Evaluation to Structured Criteria: Rubrics Across the Evolving LLM Landscape*. [arXiv:2606.08625](https://arxiv.org/abs/2606.08625).（体例最新最全的综述，其 §4.2 已系统列出执行侧偏置；§6 专章讲 rubric 可靠性，本次抓取被截断，建议后续精读）
