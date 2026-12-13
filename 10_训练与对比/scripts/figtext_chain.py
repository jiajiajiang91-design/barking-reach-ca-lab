"""All text of figures 13-17 (the verification chain): TEXT_CHAIN[key] = (English, Chinese).

The figure scripts fig13–fig17 merge this table into the text table of folders 09 and 10 (method and indicator names come from there).
Placeholders are named, %(name)d / %(name).2f / %(name)s, and are filled by the scripts from the files in checks/ and data/;
no number of a result is written here. A literal per-cent sign is %% in strings that carry placeholders and % in the others."""

TEXT_CHAIN = {
    # ---- shared by figures 13-17
    "ch.low": ("Low", "低"),
    "ch.medium": ("Medium", "中"),
    "ch.high": ("High", "高"),
    "ch.yes": ("Yes", "是"),
    "ch.no": ("No", "否"),

    # ---- figure 13: overview
    "fig13.title": ("Fig. 13  Step-by-step verification from the hypotheses to the experimental results", "图 13　从研究假设到实验结果的逐步验证"),
    "fig13.finding": ("At the present sampling spacing on pooled depths, nearest sampled locations differ about as much as any two in a zone; site layers lift both cellular automata "
                      "to %(nca)s level skill (with predictions governed by zone and infill layers); across the 15 splits, "
                      "100%% target recall requires %(lo)d%%–%(hi)d%% soil cover and 90%% target recall averages %(p90_lo).1f–%(p90_hi).1f ha.",
                      "在全深度合并的现有间距下，同分区最近取样位置的实测差别与任意位置相近；输入场地图层后两类元胞自动机的污染等级技能达 %(nca)s（预测主要由分区与回填范围图层决定）；15 次划分中，100%% 目标召回率需覆盖 %(lo)d%%–%(hi)d%% 土体，90%% 目标召回率平均需 %(p90_lo).1f–%(p90_hi).1f 公顷。"),
    "fig13.a": ("Three aspects of the hypothesis, tested in order",
                "研究假设的三个递进方面，依次检验"),
    "fig13.h1.name": ("H1  Spatial autocorrelation premise", "方面一　最近邻规则的空间自相关前提"),
    "fig13.h1": ("Within a zone, nearer exploratory holes have more similar measured values; a zero-layer cellular automaton (CA) that copies the nearest "
                 "sampled location therefore predicts unsampled cells well.",
                 "同一分区内，距离越近的勘探孔实测值越相近；因此，仅令每个元胞取最近取样位置之值的无图层元胞自动机即可预测未取样元胞。"),
    "fig13.h2.name": ("H2  Fill-history layers & trained RD-NCA", "方面二　填筑历史图层与训练型更新规则"),
    "fig13.h2": ("Combining archival fill layers with neighbour diffusion overcomes sparse-borehole noise, and training a reaction-diffusion CA (RD-NCA) on site data further lowers prediction error.",
                 "结合档案填筑历史图层与邻域扩散可克服稀疏取样噪声，由场地数据训练反应扩散更新规则（RD-NCA）可进一步降低预测误差。"),
    "fig13.h3.name": ("H3  Cell-level spatial prediction for cover", "方面三　逐元胞空间预测与洁净覆盖土方决策"),
    "fig13.h3": ("Site fill history and investigation data predict cell-level exceedance probabilities on the 5 m grid, reducing clean cover soil volumes under risk-based target recall.",
                 "由场地填筑历史与勘察数据可在 5 m 网格上逐元胞预测超标概率，从而在目标召回率下减少运入场地的洁净覆盖土。"),
    "fig13.b": ("Seven checks: nearest-pair test, preset vs trained cellular automata, input and neighbour ablation, and out-of-fold cover evaluation",
                "七步检验：近邻置换检验、预设与训练型元胞自动机对比、输入与邻域消融、以及折外覆盖土方评估"),
    "fig13.col.step": ("Step and question", "步骤与问题"),
    "fig13.col.check": ("Data and method", "数据与方法"),
    "fig13.col.result": ("Result", "结果"),
    "fig13.col.verdict": ("Verdict", "结论"),
    "fig13.ref": ("%(h)s · Fig. %(f)s", "%(h)s · 图 %(f)s"),
    "fig13.H1": ("H1", "方面一"),
    "fig13.H2": ("H2", "方面二"),
    "fig13.H3": ("H3", "方面三"),
    "fig13.s1": ("Spatial premise", "空间自相关前提"),
    "fig13.s2": ("Archival-prior CA", "先验扩散规则型 CA"),
    "fig13.s3": ("Trained RD-NCA", "反应扩散神经元胞自动机"),
    "fig13.s4": ("Source of the gain", "增益的来源"),
    "fig13.s5": ("Limit: model", "限制：模型"),
    "fig13.s6": ("Limit: material", "限制：填土垂向异质性"),
    "fig13.s7": ("Remediation decision", "修复覆盖决策"),
    "fig13.c1": ("Within a zone, are the measured values of the nearest two sampled locations closer than those of any two?",
                 "同一分区内，最近两个取样位置的实测值是否比任意两个位置更接近？"),
    "fig13.c2": ("Does coupling archival source priors with 8-neighbour diffusion (rule-based CA) predict better than the baseline and zero-layer 1-NN CA?",
                 "耦合档案污染源先验与同分区 8 邻域扩散的预设规则（规则型元胞自动机），预测表现是否优于基准与无图层最近邻 CA？"),
    "fig13.c3": ("Does an update rule trained on site data (neural CA) improve on the preset rule-based CA?",
                 "由场地数据训练的反应扩散更新规则（神经元胞自动机），是否在关键指标与覆盖效率上优于预设规则型 CA？"),
    "fig13.c4": ("Does the error reduction come from the layers, from the measured values or from the exchange between neighbouring cells?",
                 "误差降低来自场地图层、取样位置的实测值，还是相邻元胞之间的信息交换？"),
    "fig13.c5": ("Does another model or another setting give a clearly better result?", "换用其他模型或超参数设置，结果是否明显改变？"),
    "fig13.c6": ("How much of the variation between samples can a map with one value per location describe?", "每个位置单一数值的二维平面图，最多能解释样品间多少方差？"),
    "fig13.c7": ("Can out-of-fold calibrated predictions reduce clean cover soil volumes at target recall?", "折外标定的预测概率能否在目标召回率下减少洁净覆盖层面积与土方量？"),
    "fig13.k1": ("Median ratio of two measured values; %(nn)d nearest pairs (median spacing %(sp)d m), %(na)s pairs of any two locations; permutation test, "
                 "adjusted over %(nv)d indicators",
                 "两个实测值相差倍数的中位数；最近两个位置 %(nn)d 对（间距中位数 %(sp)d m），任意两个位置 %(na)s 对；置换检验，按 %(nv)d 项指标多重校正"),
    "fig13.k2": ("5-fold cross-validation, random splits repeated %(r)d times (%(n)d splits); error reduction = 1 − error / error of the baseline (site-wide median or proportion)",
                 "5 折交叉验证，随机划分重复 %(r)d 次（共 %(n)d 次划分）；误差降低比例 = 1 − 误差 / 基准的误差（基准：全场中位数或比例）"),
    "fig13.k3": ("The same %(n)d splits; errors of the two automata compared split by split", "同一批 %(n)d 次划分；逐折比较两种元胞自动机的预测误差"),
    "fig13.k4": ("(1) Inputs varied: layers only, measured values only; (2) measured values removed at prediction; (3) neighbour exchange switched off and retrained; "
                 "(4) permutation importance of the %(l)d layers",
                 "① 改变输入源：仅图层、仅实测值；② 预测时移除实测值；③ 关闭邻域信息交换后重新训练；④ %(l)d 个图层的置换特征重要性"),
    "fig13.k5": ("Three methods of different kinds: zone baseline, random forest (no neighbour exchange), neural CA; %(k)d alternative settings of the neural CA",
                 "三种不同范式的方法：分区基线、随机森林（无邻域信息交换）、神经元胞自动机；神经元胞自动机另测 %(k)d 组超参数设置"),
    "fig13.k6": ("Random-effects analysis of variance of log10 concentrations, exploratory holes as groups; %(h)d holes with two or more Made Ground samples (2020 investigation)",
                 "log10 浓度的随机效应方差分解，以勘探孔为分组；%(h)d 个含两个及以上填土样品的勘探孔（2020 年勘察）"),
    "fig13.k7": ("Out-of-fold calibrated thresholds for 100%, 90% and 80% target recall (600 mm clean cover, 15 m³ per cell): recall against soil area covered",
                 "按折外标定阈值评估 100%、90%、80% 目标召回率（铺 600 mm 洁净覆盖层，每元胞 15 m³）：实测超标折外召回率对比全场覆盖面积"),
    "fig13.r1": ("Nearest against any: arsenic ×%(a1).1f and ×%(a2).1f, lead ×%(b1).1f and ×%(b2).1f, benzo(a)pyrene ×%(c1).1f and ×%(c2).1f, petroleum hydrocarbons "
                 "×%(d1).1f and ×%(d2).1f; adjusted p %(plo).2f–%(phi).2f",
                 "最近与任意：砷 ×%(a1).1f 与 ×%(a2).1f，铅 ×%(b1).1f 与 ×%(b2).1f，苯并(a)芘 ×%(c1).1f 与 ×%(c2).1f，石油烃 ×%(d1).1f 与 ×%(d2).1f；校正后 p 为 %(plo).2f–%(phi).2f"),
    "fig13.r2": ("Above 0 across %(k)d of 7 indicators (contamination level %(lev)s; zero-layer 1-NN CA %(v1)s)",
                 "%(k)d/7 项指标优于基准（污染等级 %(lev)s；无图层最近邻 CA 为 %(v1)s）"),
    "fig13.r3": ("Lower error in %(lo)d–%(hi)d of %(n)d splits on %(k)d indicators (lead %(pb)d/%(n)d) and %(olo)d–%(ohi)d of %(n)d on the other %(ok)d; level skill tied (%(a)s vs %(b)s)",
                 "在 %(k)d 项指标上有 %(lo)d–%(hi)d/%(n)d 次划分误差更低（铅 %(pb)d/%(n)d），其余 %(ok)d 项为 %(olo)d–%(ohi)d/%(n)d 次；污染等级技能相当（%(a)s 对 %(b)s）"),
    "fig13.r4": ("Contamination level: layers and measured values %(both).2f, layers only %(lay).2f, measured values only %(seed)s. Change of the mean error reduction "
                 "(largest of 7 indicators): measured values removed %(rm).4f, neighbour exchange switched off %(nb).3f. Permutation importance: "
                 "infilled land %(a).3f, zone %(b).3f, other %(k)d layers at most %(c).4f",
                 "污染等级：图层 + 实测值 %(both).2f，仅图层 %(lay).2f，仅实测值 %(seed)s。平均误差降低比例的最大变化（7 项指标）：移除实测值 %(rm).4f，"
                 "关闭邻域信息交换 %(nb).3f。单图层随机置换后误差增加量：回填范围 %(a).3f，分区 %(b).3f，其余 %(k)d 个图层不超过 %(c).4f"),
    "fig13.r5": ("Contamination level: zone baseline %(z).2f, random forest %(rf).2f, neural CA %(n).2f; %(k)d settings %(lo).2f–%(hi).2f",
                 "污染等级：分区基线 %(z).2f，随机森林 %(rf).2f，神经元胞自动机 %(n).2f；%(k)d 组设置 %(lo).2f–%(hi).2f"),
    "fig13.r6": ("Share between holes: arsenic %(a)d%%, lead %(b)d%%, benzo(a)pyrene %(c)d%%, petroleum hydrocarbons %(d)d%%; total cyanide %(e)d%% "
                 "(%(bdl)d%% of the samples below the detection limit; not quoted alone)",
                 "钻孔间方差占比：砷 %(a)d%%，铅 %(b)d%%，苯并(a)芘 %(c)d%%，石油烃 %(d)d%%；总氰化物 %(e)d%%（%(bdl)d%% 的样品低于检出限，不单独引用）"),
    "fig13.r7": ("100%% target recall: %(lo)d%%–%(hi)d%% of the soil across methods. Definition 1, 90%% target recall: %(a).2f–%(b).2f "
                 "ha of %(tot).2f ha. Definition 2 (with asbestos), 90%% target recall: %(c)d%%–%(d)d%% of the soil",
                 "100%% 目标召回率：各方法需铺土体的 %(lo)d%%–%(hi)d%%。定义一、90%% 目标召回率：%(a).2f–%(b).2f 公顷（全场 %(tot).2f 公顷）。定义二（含石棉）、90%% 目标召回率：土体的 %(c)d%%–%(d)d%%"),
    "fig13.v1": ("Not supported on pooled depths at 28 m spacing", "全深度合并下不成立（28 m 间距）"),
    "fig13.v2": ("Above baseline via source prior (similar to zone baseline)", "依靠污染源先验优于基准（与分区基线相当）"),
    "fig13.v3": ("Matches preset prior from 15 raw layers (%(a)s); leads on Pb", "无需预设权重即达同等精度（%(a)s）；铅误差更低"),
    "fig13.v4": ("Site layers govern once included; measured values decay within 20 m", "输入图层后由图层主导；实测值影响限于 20 m 内"),
    "fig13.v5": ("Level scores close; neighbour smoothing reduces speckle", "等级得分相近；邻域平滑消除单格孤立噪点"),
    "fig13.v6": ("Within-hole vertical variance bounds 2D pooled maps",
                 "钻孔内垂向方差限制了全深度二维图的分辨力"),
    "fig13.v7": ("90%%-recall cover areas overlap across methods (%(a).1f–%(b).1f ha mean)",
                 "90%% 召回率下各方法覆盖面积相近且范围重叠（均值 %(a).1f–%(b).1f 公顷）"),
    "fig13.key.yes": ("Supported", "成立"),
    "fig13.key.no": ("Not supported", "不成立"),
    "fig13.key.part": ("Partly supported", "部分成立"),
    "fig13.key.why": ("Diagnostic check", "机理解释检验"),
    "fig13.key.prov": ("Dashed frame: remediation cover scenario and out-of-fold thresholds", "虚线框：修复覆盖情景与折外阈值标定"),
    "fig13.c": ("Summary: fill-history layers outperform pure proximity, RD-NCA learns key fill boundaries from raw layers, and whole-column 90%%-recall cover spans %(p90_lo).1f–%(p90_hi).1f ha",
                "检验汇总：填筑历史图层显著优于纯近邻规则，RD-NCA 从多源图层自主识别回填边界，全深度 90%% 召回覆盖为 %(p90_lo).1f–%(p90_hi).1f 公顷"),
    "fig13.a1": ("On pooled depths at %(sp)d m spacing, zero-layer 1-NN copying fails (level %(v1)s); "
                 "adding recorded-source priors reaches %(k)d of 7 above baseline, with the gain coming from fill boundaries (steps 1–2).",
                 "全深度合并间距 %(sp)d m 下，无图层最近邻规则失效（等级技能 %(v1)s）；加入污染源先验后 %(k)d/7 项优于基准，增益主要来自历史回填边界（步骤 1–2）。"),
    "fig13.a2": ("RD-NCA has lower level error than random forest in %(rf_lev)d/%(n)d splits and lower lead error than rule-based CA in %(pb)d/%(n)d, "
                 "while matching rule-based CA on level (%(lev)s) and relying on zone and infill layers (steps 3–5).",
                 "RD-NCA 在污染等级上 %(rf_lev)d/%(n)d 折优于随机森林、在铅上 %(pb)d/%(n)d 折优于规则型 CA，污染等级与规则型相当（%(lev)s），预测主要依靠分区与回填范围图层（步骤 3–5）。"),
    "fig13.a3": ("Across the 15 splits, 100%% target recall covers %(lo)d%%–%(hi)d%% of soil; at 90%% target recall (definition 1) "
                 "mean cover is %(a)d%%–%(b)d%% across methods with overlapping ranges; with asbestos (definition 2) it is %(c)d%%–%(d)d%% (steps 6–7).",
                 "15 次划分的折外标定下，100%% 目标召回率需覆盖 %(lo)d%%–%(hi)d%% 土体；定义一在 90%% 目标下各方法平均需覆盖 %(a)d%%–%(b)d%% 且范围重叠；含石棉（定义二）需 %(c)d%%–%(d)d%%（步骤 6–7）。"),
    "fig13.open": ("Open questions", "后续研究与现场核验方向"),
    "fig13.o1": ("Targeted infill boreholes: uniform spacing at %(sp)d m offers limited planar gain, whereas targeted holes in sub-zone disagreement strips can directly verify cover savings.",
                 "靶向补勘验证：按 %(sp)d m 间距均匀加密钻孔对平面决策增益有限，在模型分歧的亚分区条带布设靶向验证孔可直接核实省土潜力。"),
    "fig13.o2": ("Site-wide fill-material mapping: black ash fill was logged at high %(h1)d/%(h2)d, medium %(m1)d/%(m2)d and low %(l1)d/%(l2)d locations "
                 "(2020 investigation; within-zone adjusted p %(pw).2f), but exists only at boreholes and could not enter site-wide grid inputs (Fig. 16d).",
                 "全场填土岩性测绘：黑色灰渣填土见于高等级 %(h1)d/%(h2)d、中等级 %(m1)d/%(m2)d、低等级 %(l1)d/%(l2)d 个位置（2020 年勘察；分区内校正后 p = %(pw).2f），但仅在钻孔处有记录，无法作为全场网格输入（图 16d）。"),
    "fig13.o3": ("Multi-site transfer: testing learned reaction-diffusion kernels across multiple reclaimed brownfields requires standardized borehole-log digitization.",
                 "多场地迁移检验：跨多个填筑棕地检验反应扩散核函数的可迁移性，有赖于多场地钻孔记录的标准化数字化。"),

    # ---- figure 14: steps 1-3
    "fig14.title": ("Fig. 14  Spatial autocorrelation premise and cross-validation of the two cellular automata", "图 14　空间自相关前提检验与两类元胞自动机的交叉验证"),
    "fig14.finding": ("At a median spacing of %(sp)d m on pooled depths, nearest pairs differ about as much as any pair in a zone; zero-layer 1-NN copying falls below baseline on 6 of 7 "
                      "indicators, whereas recorded-source priors lift the rule-based CA to %(k)d of 7 above baseline (similar to the zone baseline), "
                      "and the trained neural CA matches it on level while having lower error on lead in %(pb)d of %(n)d splits.",
                      "在全深度合并间距中位数 %(sp)d m 下，同分区最近点对与任意点对的实测差别相近；无图层最近邻规则在 6/7 项上劣于基准，加入污染源先验使规则型元胞自动机在 %(k)d/7 项上优于基准"
                      "（与分区基线相当），训练的神经元胞自动机在污染等级上与之相当，在铅浓度上于 %(pb)d/%(n)d 次划分误差更低。"),
    "fig14.a": ("Median ratio of two measured values in a zone: nearest pair close to any pair (adjusted p %(plo).2f–%(phi).2f)",
                "同分区内两个实测值相差倍数的中位数：最近两个位置与任意两个位置相近（校正后 p 为 %(plo).2f–%(phi).2f）"),
    "fig14.a.sub": ("Ratio: larger value divided by the smaller. n: %(nn)d nearest pairs (median spacing %(sp)d m), %(na)s pairs of any two locations in the same zone. "
                    "p: permutation test of the nearest pairs (measured values randomly permuted within each zone), Benjamini–Hochberg adjusted over %(nv)d indicators. "
                    "Total cyanide is not drawn: %(cn).1f%% of the locations are below the detection limit and both medians are ×%(cnr).1f.",
                    "倍数：两个值中较大者除以较小者。n：最近两个位置 %(nn)d 对（间距中位数 %(sp)d m），同分区任意两个位置 %(na)s 对。"
                    "p：最近点对的随机置换检验（在各分区内随机置换实测值），按 %(nv)d 项指标做 Benjamini–Hochberg 多重校正。"
                    "总氰化物未绘出：%(cn).1f%% 的位置低于检出限，两个中位数均为 ×%(cnr).1f。"),
    "fig14.near": ("Nearest two locations in the same zone (%(n)d pairs)", "同分区内最近的两个位置（%(n)d 对）"),
    "fig14.any": ("Any two locations in the same zone (%(n)s pairs)", "同分区内任意两个位置（%(n)s 对）"),
    "fig14.a.x": ("Median ratio of two measured values", "两个实测值相差倍数的中位数"),
    "fig14.p": ("Adjusted p", "校正后 p"),
    "fig14.b": ("Error reduction at test locations: both cellular automata are above the baseline on %(k)d of 7 indicators",
                "测试集误差降低比例：两种带图层/先验的元胞自动机均在 %(k)d/7 项指标上优于基准"),
    "fig14.c": ("Split-by-split comparison, neural CA vs rule-based CA: lower error in 9–12 splits on %(k)d indicators, %(olo)d–%(ohi)d on %(ok)d",
                "逐次划分比较（神经元胞自动机与规则型）：%(k)d 项指标在 9–12 次划分误差更低，其余 %(ok)d 项为 %(olo)d–%(ohi)d 次"),
    "fig14.bc.sub": ("5-fold cross-validation, random splits repeated %(r)d times (%(n)d splits). Marker: mean; line: lowest to highest split. "
                     "Error: mean absolute error of log10 concentrations, Brier score (asbestos), ranked probability score (contamination level).",
                     "5 折交叉验证，随机划分重复 %(r)d 次（共 %(n)d 次划分）。标记：平均；横线：最低到最高的一次划分。"
                     "误差：浓度为 log10 值的平均绝对误差，石棉为 Brier 分数，污染等级为分级概率评分（RPS）。"),
    "fig14.c.x": ("Number of splits (of %(n)d)", "划分次数（共 %(n)d 次）"),
    "fig14.c.nca": ("Neural CA has the lower error", "神经元胞自动机误差更低"),
    "fig14.c.rule": ("Rule-based CA has the lower error", "规则型元胞自动机误差更低"),

    # ---- figure 15: step 4
    "fig15.title": ("Fig. 15  Sources of the error reduction of the neural cellular automaton", "图 15　神经元胞自动机预测表现的来源分解"),
    "fig15.finding": ("Without layers, measured values alone propagate across 20–40 m (%(seed)s level error reduction); once site layers are supplied, layers-only (%(lay).2f) "
                      "matches the full model (%(both).2f), omitting measured values at prediction gives %(no_seed)s (mean change at most %(rm).4f; largest local shift %(mx).2f log10 within 20 m), "
                      "and retraining without neighbour exchange changes mean skill by at most %(nb).3f (main run lower error in %(nb_lo)d–%(nb_hi)d of %(n)d splits across the 7 indicators).",
                      "不输入图层时，仅凭取样位置实测值可将信息传播至 20–40 m（污染等级误差降低 %(seed)s）；输入场地图层后，“仅图层”（%(lay).2f）与完整模型（%(both).2f）重合，"
                      "预测时移除实测值后等级技能为 %(no_seed)s（均值变化不超过 %(rm).4f，20 m 内最大局部变化 %(mx).2f log10），关闭邻域信息交换重训的均值变化不超过 %(nb).3f（7 项指标中主设置误差更低的划分占 %(nb_lo)d–%(nb_hi)d/%(n)d 次）。"),
    "fig15.a": ("Error reduction by input: site layers supply the main gain and match the combined input",
                "不同输入源下的误差降低比例：场地图层提供主要增益，与完整输入表现一致"),
    "fig15.a.sub": ("Neural CA trained and tested with each input separately. Marker: mean of %(n)d random splits; line: lowest to highest split.",
                    "神经元胞自动机按每种输入源分别独立训练和检验。标记：%(n)d 次随机划分的平均；横线：最低到最高的一次划分。"),
    "fig15.b": ("Neighbour exchange switched off and retrained: mean error reduction changes by at most %(nb).3f",
                "关闭邻域信息交换后重新训练：平均误差降低比例的变化不超过 %(nb).3f"),
    "fig15.b.sub": ("Spatial diffusion and gradient operators (L, Gx, Gy) are set to 0; hyperparameters, splits and random seeds unchanged. Mean of %(n)d random splits.",
                    "将八邻域拉普拉斯与空间梯度算子（L、Gx、Gy）置为 0，其余超参数、划分和随机种子不变。%(n)d 次随机划分的平均。"),
    "fig15.b.on": ("With neighbour exchange (main run)", "开启邻域信息交换（主设置）"),
    "fig15.b.off": ("Neighbour exchange switched off", "关闭邻域信息交换"),
    "fig15.b.wins": ("Splits with the lower\nerror for the main run\n(of %(n)d)", "主设置误差更低\n的划分次数\n（共 %(n)d 次）"),
    "fig15.c": ("Measured values removed at prediction: local response within 20 m of holes; site-wide score sustained by layers",
                "预测时移除取样位置实测值：勘探孔 20 m 内呈局部响应，全场精度由图层稳定支撑"),
    "fig15.c.sub": ("The neural CA trained with layers and measured values predicts the test locations again with no measured values supplied. "
                    "Dot: largest change of a predicted log10 concentration at any test location in one split (%(n)d splits).",
                    "用图层 + 实测值训练的神经元胞自动机，在不输入取样位置实测值的情况下重新预测测试集位置。圆点：单次划分中测试集位置 log10 浓度预测值的最大变化（共 %(n)d 次划分）。"),
    "fig15.c.x": ("Largest change of a predicted log10 concentration (logarithmic scale)", "log10 浓度预测值的最大变化（对数刻度）"),
    "fig15.c.ref": ("Factor of 2 (%(v).2f)", "相差 2 倍（%(v).2f）"),
    "fig15.c.note": ("Median of the %(n)d splits %(med).4f, largest %(mx).2f. Change of the mean error reduction, largest of the 7 indicators: %(rm).4f.",
                     "%(n)d 次划分的中位数 %(med).4f，最大 %(mx).2f。平均误差降低比例的变化在 7 项指标中最大为 %(rm).4f。"),
    "fig15.d": ("Permutation importance for the contamination level: infilled land %(a).3f, zone %(b).3f, other %(k)d layers at most %(c).4f",
                "污染等级的置换特征重要性：回填范围 %(a).3f，分区 %(b).3f，其余 %(k)d 个图层不超过 %(c).4f"),
    "fig15.d.sub": ("Each layer randomly permuted across cells (5 times) and test locations predicted again with the trained model; mean of %(n)d random splits. "
                    "Error: ranked probability score. Number: splits (of %(n)d) in which the error of the neural CA increases.",
                    "对单个图层在网格单元间做随机置换（重复 5 次），用训练好的模型重新预测测试集位置；%(n)d 次随机划分的平均。误差采用分级概率评分（RPS）。"
                    "右侧数字：神经元胞自动机误差上升的划分次数（共 %(n)d 次）。"),
    "fig15.d.x": ("Increase of the error for the contamination level when the layer is randomly permuted", "单图层随机置换后污染等级误差的增加量"),
    "fig15.d.splits": ("Splits", "次数"),
    "fig15.x": ("Error reduction relative to the baseline (test locations)", "相对于基准的误差降低比例（测试集位置）"),

    # ---- figure 16: steps 5-6 and the random forest
    "fig16.title": ("Fig. 16  Limits set by the model and by the fill material", "图 16　模型结构与填土垂向异质性对平面预测的限制"),
    "fig16.finding": ("Three methods of different kinds reach similar error reduction for the contamination level (zone baseline %(z).2f, random forest %(rf).2f, "
                      "neural cellular automaton %(n).2f), and %(k)d alternative settings of the neural CA give %(lo).2f–%(hi).2f; between exploratory holes lies "
                      "%(a)d%% of the sample variance for arsenic and %(olo)d%%–%(ohi)d%% for lead, benzo(a)pyrene and petroleum hydrocarbons (estimate from %(h)d holes).",
                      "三种不同范式的方法在全深度污染等级上的误差降低比例相近（分区基线 %(z).2f，随机森林 %(rf).2f，神经元胞自动机 %(n).2f），"
                      "神经元胞自动机另测 %(k)d 组超参数设置为 %(lo).2f–%(hi).2f；样品对数浓度方差中位于勘探孔之间的部分，砷占 %(a)d%%，铅、苯并(a)芘、石油烃占 %(olo)d%%–%(ohi)d%%"
                      "（由 %(h)d 个勘探孔估计）。"),
    "fig16.a": ("Information used for one cell: the random forest has no neighbour exchange and no measured values as input",
                "每个元胞所用的信息：随机森林无邻域信息交换，也不输入取样位置实测值"),
    "fig16.row.layers": ("Layer values of the cell", "该元胞的图层值"),
    "fig16.row.meas": ("Measured values as input", "输入的取样实测值"),
    "fig16.row.neigh": ("Information from the\n8 neighbouring cells", "8 个邻域元胞\n的信息"),
    "fig16.row.rule": ("Rule", "规则"),
    "fig16.row.repeat": ("Repetition", "演化步数"),
    "fig16.row.fit": ("Sampled locations that\nset the rule", "确定规则所用的\n取样位置"),
    "fig16.zone_only": ("Zone + 3 source layers", "分区 + 3 个污染源层"),
    "fig16.all_layers": ("All %(l)d layers (%(c)d input channels)", "全部 %(l)d 个图层（%(c)d 个输入通道）"),
    "fig16.fit.rule_ca": ("None fitted; the training and validation locations (%(lo)d–%(hi)d) supply the zone baselines and measured values",
                          "无需拟合参数；训练集与验证集位置（%(lo)d–%(hi)d 个）提供分区基线与实测值"),
    "fig16.fit.nca": ("%(f1)d–%(f2)d training locations; %(v)s validation locations decide when training stops",
                      "训练集 %(f1)d–%(f2)d 个位置；验证集 %(v)s 个位置用于早停"),
    "fig16.fit.rf": ("%(lo)d–%(hi)d training and validation locations together", "合并训练集与验证集共 %(lo)d–%(hi)d 个位置"),
    "fig16.rf.feat": ("For the %(nc)d concentrations each question may use any of the %(ch)d input channels; for the %(nb)d binary variables each question "
                      "chooses from a random subset of %(sq)d channels (defaults of scikit-learn %(ver)s).",
                      "%(nc)d 项浓度的每个分裂节点可在全部 %(ch)d 个输入通道中选择；%(nb)d 个二值变量的每个节点在随机抽取的 %(sq)d 个通道中选择"
                      "（scikit-learn %(ver)s 默认设置）。"),
    "fig16.meas.ca": ("Yes, where the cell is a sampled location given to the model", "是（该元胞为输入模型的已知取样位置时）"),
    "fig16.meas.rf": ("No; used only as training targets", "否；仅作为训练目标"),
    "fig16.neigh.rule_ca": ("Yes: 8-neighbour state average in the same zone", "是：同分区内 8 个邻域元胞状态的加权平均"),
    "fig16.neigh.nca": ("Yes: 8-neighbour Laplacian & E/N directional gradients", "是：8 邻域零通量拉普拉斯与东/北方向梯度"),
    "fig16.neigh.rf": ("No", "否"),
    "fig16.rule.rule_ca": ("Preset: source-hazard prior + neighbour diffusion", "预设：档案污染源先验 + 邻域扩散平滑"),
    "fig16.rule.nca": ("Trained: reaction-diffusion network, %(w)s weights", "由数据训练：反应扩散网络，%(w)s 个权重"),
    "fig16.rule.rf": ("Trained: %(t)d decision trees", "由数据训练：%(t)d 棵决策树"),
    "fig16.rep.rule_ca": ("Fixed %(s)d diffusion steps", "固定 %(s)d 步邻域扩散"),
    "fig16.rep.nca": ("%(s)d steps", "%(s)d 步"),
    "fig16.rep.rf": ("None: independent single-cell prediction", "无：逐元胞独立预测一次"),
    "fig16.icon.cell": ("Cell", "该元胞"),
    "fig16.icon.used": ("Neighbour read", "读入的邻域元胞"),
    "fig16.icon.unused": ("Neighbour not read", "未读入的邻域元胞"),
    "fig16.rf": ("Random forest: each decision tree divides the training locations by a series of yes–no splits on the layer values (for example, inside the infilled "
                 "land or not; ground level above a threshold or not); a cell receives the mean (for binary variables, the share) of the training locations in the leaf it "
                 "falls into. The forest averages %(t)d trees, each built on a bootstrap sample of locations, reducing single-tree variance. "
                 "It fits on the training and validation locations together (%(lo)d–%(hi)d). %(t)d trees is fixed; minimum leaf size "
                 "was tested at %(leaves)s (panel b).",
                 "随机森林：每棵决策树按图层特征进行一系列二分分裂（例如是否位于回填范围内、地面高程是否高于阈值），将训练位置划分至叶节点；"
                 "每个元胞的预测值取其所属叶节点内训练位置的均值（二值变量取比例）。随机森林对基于自助抽样建立的 %(t)d 棵树取平均以降低单树方差，"
                 "合并使用训练集与验证集位置（%(lo)d–%(hi)d 个）。树数固定为 %(t)d；最小叶节点样本数测试了 %(leaves)s（见子图 b）。"),
    "fig16.logic": ("Comparison note: while cell-level layers supply most of the average error reduction across the sparse 133 locations, "
                    "8-neighbour reaction-diffusion in the neural CA suppresses isolated single-cell speckle when generating whole-site remediation maps.",
                    "对比说明：在稀疏的 133 个位置上，单元胞历史图层已提供主要的平均误差降幅；但在生成全场修复分布图时，神经元胞自动机的 8 邻域反应扩散机制能有效抑制逐元胞独立树模型的孤立碎斑噪声。"),
    "fig16.b": ("Error reduction for the contamination level by method and setting: three methods at %(a).2f–%(b).2f, neural CA settings at %(c).2f–%(d).2f",
                "各方法与超参数设置下污染等级的误差降低比例：三种方法为 %(a).2f–%(b).2f，神经元胞自动机各设置为 %(c).2f–%(d).2f"),
    "fig16.b.sub": ("Marker: mean of %(n)d random splits; line: lowest to highest split (main runs only; the other settings were recorded as means). "
                    "Rule-based CA: %(rule)s (Fig. 14b).",
                    "标记：%(n)d 次随机划分的平均；横线：最低到最高的一次划分（仅主设置；其他设置记录平均值）。规则型元胞自动机为 %(rule)s（图 14b）。"),
    "fig16.set.main": ("Main settings", "主设置"),
    "fig16.set.leaf": ("Leaf size %(v)s", "叶节点大小 %(v)s"),
    "fig16.set.leaf_used": ("Leaf size %(v)s (used)", "叶节点大小 %(v)s（采用）"),
    "fig16.set.learning rate": ("Learning rate %(v)s (main %(m)s)", "学习率 %(v)s（主设置 %(m)s）"),
    "fig16.set.hidden units": ("Hidden units %(v)s (main %(m)s)", "隐藏单元 %(v)s（主设置 %(m)s）"),
    "fig16.set.steps": ("Steps %(v)s (main %(m)s)", "步数 %(v)s（主设置 %(m)s）"),
    "fig16.set.weight decay": ("Weight decay %(v)s (main %(m)s)", "权重衰减 %(v)s（主设置 %(m)s）"),
    "fig16.set.hidden share": ("Share hidden per iteration %(v)s (main %(m)s)", "每次迭代遮蔽比例 %(v)s（主设置 %(m)s）"),
    "fig16.b.x": ("Error reduction for the contamination level", "污染等级的误差降低比例"),
    "fig16.b.mean": ("Mean", "平均"),
    "fig16.c": ("Share of the sample variance between exploratory holes: arsenic %(a)d%%, the other indicators at most %(mx)d%%",
                "样品方差中位于勘探孔之间的比例：砷 %(a)d%%，其余指标不超过 %(mx)d%%"),
    "fig16.c.sub": ("Random-effects analysis of variance of log10 concentrations, holes as groups: %(slo)d–%(shi)d Made Ground samples in %(h)d holes, %(h2)d of them with "
                    "two or more samples (2020 investigation). A map with one value per location can describe at most the part between holes. Total cyanide: %(bdl)d%% of "
                    "the samples below the detection limit; its share is not quoted alone.",
                    "log10 浓度的随机效应方差分解，以勘探孔为分组：%(h)d 个勘探孔的 %(slo)d–%(shi)d 个填土样品，其中 %(h2)d 个勘探孔含两个及以上样品（2020 年勘察）。"
                    "每个位置单一数值的二维图最多解释勘探孔之间的方差。总氰化物 %(bdl)d%% 的样品低于检出限，其比例不单独引用。"),
    "fig16.c.between": ("Between exploratory holes", "勘探孔之间"),
    "fig16.c.within": ("Within one exploratory hole (between depths)", "同一勘探孔内（不同深度之间）"),
    "fig16.c.x": ("Share of the variance of log10 concentration", "占 log10 浓度方差的比例"),
    "fig16.d": ("Black ash fill at the sampled locations by measured level: observed at %(a)d of %(b)d high locations", "按实测污染等级统计的黑色灰渣填土：高等级 %(b)d 个位置中 %(a)d 个检见"),
    "fig16.d.sub": ("Sampled locations of the 2020 investigation (n = %(n)d); observation in the top 0.8 m, read from Arup (2021) Figure 2. Spearman correlation with "
                    "the level %(r).2f across all locations, %(rw).2f within the zones (adjusted p %(pw).2f). Recorded only at the exploratory holes, so no site-wide "
                    "layer exists and the fill material did not enter the models.",
                    "2020 年勘察的取样位置（n = %(n)d）；顶部 0.8 m 内的现场岩性记录，提取自 Arup（2021）图 2。与污染等级的 Spearman 秩相关：全部位置 %(r).2f，"
                    "分区内部 %(rw).2f（校正后 p 为 %(pw).2f）。仅在勘探孔处有记录，无全场连续图层，故未输入模型。"),
    "fig16.c.cn": ("Not quoted alone", "不单独引用"),
    "fig16.d.yes": ("Black ash fill observed", "见到黑色灰渣填土"),
    "fig16.d.no": ("Not observed", "未见到"),
    "fig16.d.x": ("Share of the sampled locations", "取样位置的比例"),
    "fig16.d.row": ("%(name)s (n = %(n)d)", "%(name)s（n = %(n)d）"),

    # ---- figure 17: step 7
    "fig17.title": ("Fig. 17  Clean-cover area, out-of-fold recall and spatial cover share across the four methods",
                    "图 17　四种方法的洁净覆盖层面积、折外召回率与空间分布"),
    "fig17.finding": ("Across the 15 cross-validation splits with out-of-fold thresholds, 100%% target recall requires %(lo)d%%–%(hi)d%% of the soil; "
                      "at 90%% target recall under definition 1, mean cover areas span %(a).2f–%(b).2f ha of %(tot).2f ha with overlapping split ranges "
                      "(neural CA %(nca_m).2f ha, range %(nca_lo).2f–%(nca_hi).2f ha; zone baseline %(z_m).2f ha, median %(z_med).2f ha).",
                      "在 15 次交叉验证划分的折外标定阈值下，100%% 目标召回率需覆盖 %(lo)d%%–%(hi)d%% 的土体；按定义一在 90%% 目标召回率下，四种方法的平均覆盖面积为 %(a).2f–%(b).2f 公顷（全场土体 %(tot).2f 公顷），各次划分的范围彼此重叠（神经元胞自动机均值 %(nca_m).2f 公顷，范围 %(nca_lo).2f–%(nca_hi).2f；分区基线均值 %(z_m).2f、中位数 %(z_med).2f 公顷）。"),
    "fig17.a": ("Definition 1, park screening criteria (arsenic, lead or benzo(a)pyrene): mean cover area against out-of-fold recall",
                "定义一，公园用地筛选值（砷、铅或苯并(a)芘）：平均覆盖面积与折外召回率"),
    "fig17.b": ("Definition 2, park screening criteria or asbestos detected: %(lo)d%%–%(hi)d%% mean soil cover at 90%% target recall",
                "定义二，公园用地筛选值或检出石棉：90%% 目标召回率下平均需铺土体的 %(lo)d%%–%(hi)d%%"),
    "fig17.need": ("%(need)d of %(n)d sampled locations are measured exceedance locations",
                   "%(n)d 个取样位置中 %(need)d 个为实测超标位置"),
    "fig17.ab.note": ("Evaluated across the 15 random cross-validation splits (%(r)d rounds × 5 folds, %(tp)d test predictions). In each split, thresholds for 100%%, 90%% "
                      "and 80%% target recall are calibrated on the other four folds, scored on the held-out fold (horizontal axis), and applied "
                      "to that split's site-wide prediction map (vertical axis: marker = 15-split mean area; vertical bar at 90%% = lowest to highest split). In (b), the 90%% and 100%% targets coincide for the zone baseline.",
                      "由 15 次随机交叉验证划分评估（%(r)d 轮 × 5 折，共 %(tp)d 个测试集预测）。每次划分在同轮其余 4 折上标定 100%%、90%%、80%% 目标召回率的分类阈值，在测试折上计算召回率（横轴），并用于该次划分的全场预测图统计覆盖面积（纵轴：标记为 15 次划分的平均面积；90%% 处竖线为最低至最高一次划分）。在 (b) 中，分区基线在 90%% 与 100%% 目标下的结果重合。"),
    "fig17.x": ("Out-of-fold recall of measured exceedance locations",
                "实测超标位置的折外召回率"),
    "fig17.y": ("Mean clean-cover area across 15 splits (ha)", "15 次划分的平均洁净覆盖面积（公顷）"),
    "fig17.all": ("Every soil cell covered: %(ha).2f ha", "全部土体满铺覆盖层：%(ha).2f 公顷"),
    "fig17.c": ("Share of the 15 cross-validation splits assigning clean cover under definition 1 at 90%% target recall (mean %(a).2f–%(b).2f ha)",
                "定义一、90%% 目标召回率下，15 次交叉验证划分判定铺设洁净覆盖层的空间比例（平均 %(a).2f–%(b).2f 公顷）"),
    "fig17.c.sub": ("Each 5 m cell is shaded by the proportion of the 15 splits in which it receives 600 mm clean cover; summing cell proportions gives the 15-split mean area.",
                    "颜色深浅表示 15 次划分中该 5 m 网格单元被划入 600 mm 洁净覆盖层的比例；各元胞比例之和等于上方曲线的平均覆盖面积。"),
    "fig17.c.map": ("Mean %(ha).2f ha (%(lo).1f–%(hi).1f ha)\n%(c).1f%% OOF recall",
                    "均值 %(ha).2f 公顷（%(lo).1f–%(hi).1f）\n折外召回率 %(c).1f%%"),
    "fig17.c.bar": ("Proportion of the 15 cross-validation splits assigning clean cover", "15 次交叉验证划分中划入洁净覆盖层的比例"),
    "fig17.prov.head": ("Remediation definitions, threshold calibration and cover volumes", "修复覆盖定义、阈值标定与土方量"),
    "fig17.prov1": ("Measured exceedance locations: definition 1 = sampled locations where arsenic, lead or benzo(a)pyrene reaches or exceeds "
                    "public-park Category 4 Screening Levels (30 of 133 locations whole-column; 10 of 91 within 0–1.0 m; 24 of 69 below 1.0 m); definition 2 adds trace asbestos (78 of 133).",
                    "实测超标位置：定义一为砷、铅或苯并(a)芘达到或超过公共开放空间 C4SL 筛选值的位置（全深度 30/133 个；浅层 0–1.0 m 为 10/91 个；深层 >1.0 m 为 24/69 个）；定义二叠加上检出石棉的位置（全深度 78/133 个）。"),
    "fig17.prov2": ("Out-of-fold (OOF) threshold calibration: in each split, the classification threshold is calibrated on the four non-test folds and applied to unsampled cells of that split's fitted model (exploratory scenario); sampled cells follow their measured status. At the 100%% target in (a), the zone baseline covers all unsampled soil cells plus all 30 measured exceedances (16.81 ha).",
                    "折外（OOF）阈值标定：每次划分由同轮其余 4 折标定分类阈值并用于该折模型的未取样元胞（探索性情景估算），已取样元胞按其实测超标状态计入；在 (a) 的 100%% 目标下，分区基线将全部未取样土体元胞及 30 个实测超标元胞均划入覆盖（16.81 公顷）。"),
    "fig17.prov3": ("Cover specification: %(mm)d mm imported clean soil, %(m3)d m³ per 5 m cell; covering all 6,828 soil cells requires %(all)s m³ (17.07 ha).",
                    "覆盖规格：铺设 %(mm)d mm 洁净覆盖土，每个 5 m 网格单元 %(m3)d m³；全场 6,828 个土体元胞满铺共需 %(all)s m³（17.07 公顷）。"),
    "fig17.vol90": ("Mean cover volume across 15 splits at 90%% target recall (definition 1): RD-NCA %(nca)s m³ (%(nlo)s–%(nhi)s m³), rule-based CA %(rule)s m³, "
                    "zone baseline %(zone)s m³ (median %(zmed)s m³), random forest %(rf)s m³; below 1.0 m, mean delineated areas at 90%% target recall range from %(dlo).2f to %(dhi).2f ha across methods, pairing deep cut-free grading within mapped infill with shallow-sampled cover allocation.",
                    "定义一、90%% 目标召回率下的 15 次划分平均覆盖土体积：神经元胞自动机（RD-NCA）%(nca)s m³（范围 %(nlo)s–%(nhi)s m³）、规则型 %(rule)s m³、分区基线 %(zone)s m³（中位数 %(zmed)s m³）、随机森林 %(rf)s m³；在 1.0 m 以下深部填土层，四种方法在 90%% 目标召回率下划定的平均面积为 %(dlo).2f–%(dhi).2f 公顷，对应“深部回填区免深挖竖向比选 + 浅层取样配置覆土”的分层策略。"),
    "fig17.ab.need": ("Measured exceedance locations: %(need)d of %(n)d sampled locations.",
                      "实测超标位置：%(n)d 个取样位置中 %(need)d 个。"),
    "fig17.ab.need.park_asb": ("Measured exceedance or asbestos detected: %(need)d of %(n)d sampled locations.",
                              "实测超标或检出石棉的位置：%(n)d 个取样位置中 %(need)d 个。"),
}
