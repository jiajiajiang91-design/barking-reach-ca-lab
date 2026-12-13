"""All text of figures 9-12: TEXT_TRAIN[key] = (English, Chinese). Fetched with t(key, *values) after figbase.py has merged it into the
text table of folder 09, which supplies the names shared with figures 1-8 (indicators, zones, 'Zone boundary').

Numbers are never written here: every %d and %s is filled by the figure script from the data or the settings."""

TEXT_TRAIN = {
    # ---- the methods: one name each, in every figure
    "m.site": ("Baseline", "基准"),
    "m.zone": ("Zone baseline", "分区基线"),
    "m.rule_ca": ("Rule-based CA", "规则型元胞自动机"),
    "m.rf": ("Random forest", "随机森林"),
    "m.nca": ("RD-NCA", "神经元胞自动机"),
    "k.struct": ("Structure (not soil)", "构筑物（非土体）"),

    # ---- figure 9
    "fig09.title": ("Fig. 9  Model inputs, cross-validation and methods compared", "图 9　模型输入、交叉验证与对比方法"),
    "fig09.finding": ("The models read %d site layers encoded as values from 0 to 1 and the measured values at %d sampled locations. In 5-fold cross-validation about one "
                     "fifth of the locations (%d–%d) forms the test set in turn and is predicted by the models. The two cellular automata (CA) differ in the update "
                     "rule: preset in one, trained from the data in the other.",
                     "模型读入编码为 0–1 的 %d 个场地图层和 %d 个取样位置的实测值。采用 5 折交叉验证，每次以约五分之一的位置（%d–%d 个）作为测试集，由模型预测其取值。"
                     "两种元胞自动机的差别在于更新规则：一种为预设，一种由数据训练得到。"),
    "fig09.a": ("Inputs: %d site layers on the 5 m grid (cleaned and encoded to 0–1)", "输入：5 m 网格上的 %d 个场地图层（清洗后编码为 0–1）"),
    "fig09.a.sub": ("Binary: yes = 1, no = 0. Categorical: one binary variable per class. Ordinal and continuous: min–max normalised. Each 5 m grid cell is one cell of the automata.",
                   "二值变量：是 = 1，否 = 0。分类变量：每一类编码为一个二值变量。有序分类变量和连续变量：归一化到 0–1。每个 5 m 网格单元对应一个元胞。"),
    "fig09.landuse": ("Historic land use (%d of 8 classes)", "历史用地（8 类中的 %d 类）"),
    "fig09.k.cont": ("Continuous or ordinal variable: normalised value (0–1)", "连续或有序分类变量：归一化值（0–1）"),
    "fig09.k.binary": ("Binary variable: yes", "二值变量：是"),
    "fig09.k.infilled": ("Infilled land: yes", "回填范围：是"),
    "fig09.k.zone": ("Zone", "分区"),
    "fig09.k.landuse": ("Land-use class", "历史用地的类"),
    "fig09.k.no": ("No, or nothing recorded", "否，或无记录"),
    "fig09.b": ("Data split in 5-fold cross-validation", "5 折交叉验证的数据划分"),
    "fig09.b.sub": ("The %d sampled locations in three groups;\none of %d splits is shown", "%d 个取样位置分为三组\n（图示为 %d 次划分之一）"),
    "fig09.fit": ("Training (%d): used to\nadjust the model", "训练集（%d）：用于\n拟合模型"),
    "fig09.val": ("Validation (%d): decides\nwhen training stops", "验证集（%d）：用于确定\n停止训练的迭代"),
    "fig09.test": ("Test (%d): withheld,\nthen predicted and scored", "测试集（%d）：不参与训练，\n用于盲测与评分"),
    "fig09.b.note": ("%d = %d + %d + %d. 20 splits: random 5-fold repeated 3 times and 5 spatial-block folds; in each round every location is in the test set once. The baseline, the zone baseline, the rule-based CA and the random forest need no validation set and use the training and validation locations together.",
                    "%d = %d + %d + %d。共 20 次划分：随机 5 折重复 3 次，空间分块 5 折 1 次；每轮中各位置作为测试集一次。基准、分区基线、规则型元胞自动机和随机森林不需要验证集，合并使用训练集与验证集位置。"),
    "fig09.outcomes": ("Predicted at each location (highest value of its Made Ground samples): %d concentrations (log10) of arsenic, lead, total cyanide, "
                      "benzo(a)pyrene and petroleum hydrocarbons; %d binary variables: asbestos detected, contamination level medium or high, level high.",
                      "各位置的预测目标（取该位置填土样品的最高值）：砷、铅、总氰化物、苯并(a)芘、石油烃 %d 项浓度（取 log10）；"
                      "%d 个二值变量：是否检出石棉、污染等级是否为中或高、是否为高。"),
    "fig09.c": ("Baseline and the four methods compared", "基准与四种对比方法"),
    "fig09.c.rule": ("Rule", "规则的来源"),
    "fig09.c.layers": ("Layers used", "用到的图层"),
    "fig09.c.neigh": ("Neighbour\nexchange", "邻域\n信息交换"),
    "fig09.c.value": ("Derivation of the cell value", "每个元胞取值的方式"),
    "fig09.preset": ("Preset", "预设"),
    "fig09.trained": ("Trained", "由数据训练"),
    "fig09.zone_only": ("Zone only", "仅分区"),
    "fig09.preset_layers": ("Zone +\n3 layers", "分区 +\n3 图层"),
    "fig09.no_layers": ("None", "无"),
    "fig09.value.site": ("Median (or proportion) of all sampled locations outside the test set", "测试集以外全部取样位置的中位数（或比例）"),
    "fig09.all_layers": ("All %d", "全部 %d 个"),
    "fig09.yes": ("Yes", "是"),
    "fig09.no": ("No", "否"),
    "fig09.value.zone": ("Median (or proportion) of the sampled locations in its zone", "取所在分区取样位置的中位数（或比例）"),
    "fig09.value.rule_ca": ("Preset source-hazard prior + 8-neighbour diffusion in zone", "预设污染源先验 + 同分区 8 邻域扩散平滑"),
    "fig09.value.rf": ("%d decision trees on the layer values of the cell itself", "%d 棵决策树，仅使用该元胞的图层值"),
    "fig09.value.nca": ("Reaction-diffusion neural network update rule, run for %d steps", "反应扩散神经网络更新规则，运行 %d 步"),
    "fig09.d": ("Comparison of the two cellular automata", "两种元胞自动机的对照"),
    "fig09.d.head.rule_ca": (": preset rule, no training", "：规则预设，不经训练"),
    "fig09.d.head.nca": (": rule trained from the data", "：规则由数据训练"),
    "fig09.d.state": ("State of\na cell", "每个元胞的\n状态"),
    "fig09.d.read": ("Read by a cell\nat each step", "每步读入\n的信息"),
    "fig09.d.rule": ("Update\nrule", "更新规则"),
    "fig09.d.out": ("Repetition\nand output", "重复与\n输出"),
    "fig09.d.state.rule_ca": ("8 predicted quantities, starting from the preset recorded-source prior and measured values at sampled cells.",
                             "8 项预测目标，起始为预设历史污染源先验值（取样元胞置为实测值）。"),
    "fig09.d.state.nca": ("%d state channels: set to the standardised measured values at shown sampled cells (0 elsewhere), evolving into the %d predicted quantities.",
                         "%d 维状态通道：已知取样元胞起始置为标准化实测值（其余为 0），演化后输出 %d 项预测目标。"),
    "fig09.d.read.rule_ca": ("Mean state of its 8 neighbours in the same zone and its preset source prior.", "同分区内 8 个邻域元胞的平均状态与该元胞的预设先验值。"),
    "fig09.d.read.nca": ("(1) its own state; (2) 8-neighbour Laplacian and E/N gradients; (3) projection of the %d layers; (4) measured anchor at shown sampled cells.",
                        "① 自身状态；② 8 邻域拉普拉斯差值与东/北方向梯度；③ %d 个图层的投影特征；④ 已知取样元胞的实测值约束。"),
    "fig09.d.rule.rule_ca": ("Preset: fixed weighted average of neighbour mean and source prior, anchored to measured values at sampled cells (0 trained weights).",
                            "预设：按固定权重融合邻域均值与污染源先验，并在取样元胞处保持实测值约束（0 个训练权重）。"),
    "fig09.d.rule.nca": ("Trained: reaction-diffusion network (%d hidden units, %s weights, shared by all cells) updates each cell's state.",
                        "由数据训练：反应扩散网络（%d 个隐藏单元，%s 个权重，各元胞共用）更新状态。"),
    "fig09.d.out.rule_ca": ("Repeated %d steps to form a smooth preset risk & concentration field in each zone.",
                           "重复运行 %d 步，在各分区内形成平滑的预设浓度与风险场。"),
    "fig09.d.out.nca": ("Repeated %d steps. The %d state channels are then read directly as the %d predicted quantities.",
                       "重复 %d 步。此后 %d 维状态通道直接作为 %d 项预测目标输出。"),
    "fig09.train": ("Training of the neural CA: in each iteration %d%% of the training locations are hidden, the automaton runs its %d steps from the other "
                   "locations and the layers, and the weights are adjusted to reduce the error at the hidden locations. Training stops where the error at "
                   "the validation locations is lowest.",
                   "神经元胞自动机的训练：每次迭代遮蔽 %d%% 的训练集位置，元胞自动机根据其余位置的实测值和图层运行 %d 步，"
                   "再按被遮蔽位置上的误差调整权重。训练在验证集位置上误差最低的迭代处早停。"),
    # ---- shared by figures 10-12
    "k.none": ("No value yet", "尚无取值"),
    "as.bar": ("Arsenic (mg/kg, log scale)", "砷（mg/kg，对数刻度）"),
    "lev.ge": ("Level medium or high", "等级为中或高"),
    "lev.high": ("Level high", "等级为高"),
    "skill.def": ("Error reduction = 1 − error / error of the baseline. Baseline: every location is given the median (concentrations) or the proportion "
                  "(binary variables) of all sampled locations outside the test set. 0: same error as the baseline; below 0: larger error; 1: no error.",
                  "误差降低比例（技能得分）= 1 − 误差 / 基准的误差。基准：每个位置都取测试集以外全部取样位置的中位数（浓度）或比例（二值变量）。"
                  "0：与基准的误差相同；低于 0：误差更大；1：无误差。"),
    "skill.x": ("Error reduction relative to the baseline\n(test locations)", "相对于基准的误差降低比例\n（测试集位置）"),
    "skill.range": ("Lowest to highest split", "最低到最高的一次划分"),

    # ---- figure 10
    "fig10.title": ("Fig. 10  Training and prediction of the neural cellular automaton", "图 10　神经元胞自动机：训练过程与预测演化过程"),
    "fig10.finding": ("Across %d training runs, the median kept iteration with lowest validation loss is %d (range %d–%d). "
                      "At prediction the neural cellular automaton (neural CA) starts from the measured locations and forms its map with the site layers "
                      "in %d steps; the rule-based CA smooths its recorded-source prior and measured values across neighbours in each zone over %d steps.",
                      "%d 次训练中，验证集损失最低而保留的中位迭代为第 %d 次（范围 %d–%d）。预测时，神经元胞自动机由已知取样位置出发，"
                      "%d 步内结合场地图层与邻域反应扩散形成分布；规则型元胞自动机由历史污染源先验与实测值出发，经 %d 步在同分区邻域内平滑。"),
    "fig10.a": ("Loss during training: validation loss lowest around iterations %d–%d", "训练过程中的损失：验证集损失在第 %d–%d 次迭代区间达低点"),
    "fig10.a.sub": ("Median and interquartile range of %d training runs", "%d 次训练的中位数与四分位距"),
    "fig10.fit": ("Training locations (the %d%% hidden in each iteration)", "训练集位置（每次迭代遮蔽的 %d%%）"),
    "fig10.val": ("Validation locations", "验证集位置"),
    "fig10.test": ("Test locations", "测试集位置"),
    "fig10.x": ("Training iteration", "训练迭代次数"),
    "fig10.y": ("Loss", "损失"),
    "fig10.kept": ("iteration kept:\nmedian %d", "保留的迭代：\n中位数第 %d 次"),
    "fig10.a.note": ("Loss: mean squared error of the standardised log10 concentrations plus cross-entropy of the binary variables. Each split has %d–%d training, "
                     "%d validation and %d–%d test locations (Fig. 9b). Beyond the median kept iteration (%d), training loss keeps falling while individual validation "
                     "losses flatten or rise (overfitting); runs stop after 80 iterations without improvement, and curves end where fewer than half remain active.",
                     "损失：标准化 log10 浓度的均方误差加二值变量的交叉熵。每次划分有 %d–%d 个训练集位置、%d 个验证集位置、%d–%d 个测试集位置（图 9b）。"
                     "超过中位保留迭代（第 %d 次）后，训练集损失继续下降而单次验证集损失趋平或回升（过拟合）；连续 80 次迭代无改善即早停，曲线绘至仍有半数以上运行在继续的迭代。"),
    "fig10.b": ("Arsenic maps over one training run (iteration %d, with the lowest validation loss, is kept)",
                "一次训练中各迭代的砷预测分布图（保留验证集损失最低的第 %d 次迭代）"),
    "fig10.b.sub": ("Iteration 0: before weight training (initial measured-value diffusion only). Points: measured arsenic at the %d test locations of this run. "
                    "Over the %d runs the iteration kept ranges from %d to %d.",
                    "第 0 次迭代：尚未训练权重（仅实测起始场扩散）。圆点：本次训练的 %d 个测试集位置的实测砷。%d 次训练各自保留的迭代在第 %d 到第 %d 次之间。"),
    "fig10.iter": ("iteration %d", "第 %d 次迭代"),
    "fig10.iter.kept": ("iteration %d\n(kept)", "第 %d 次迭代\n（保留）"),
    "fig10.c": ("Prediction by the two cellular automata: same inputs, stepwise update of all cells",
                "两种元胞自动机的空间预测过程：输入相同，逐步更新全场"),
    "fig10.c.sub": ("A step is one update of all cells at prediction; it is not a training iteration. Shown for arsenic, with all %d sampled locations given to both.",
                    "“步”指预测时全场同步更新一次，区别于训练迭代。以砷为例，%d 个取样位置全部输入两种元胞自动机。"),
    "fig10.in": ("Input to both", "两者的共同输入"),
    "fig10.in.note": ("Measured arsenic at the %d sampled locations. The neural CA also reads the %d layers (Fig. 9a).",
                      "%d 个取样位置的实测砷。神经元胞自动机另外读入 %d 个图层（图 9a）。"),
    "fig10.row.nca": (": starts from the measured values at sampled cells (baseline elsewhere). At each step a cell reads its 8-neighbour Laplacian/gradients and the "
                      "layers; the map forms within %d steps.",
                      "：取样元胞起始为实测值（其余为基准值）。每一步各元胞读入 8 邻域拉普拉斯/方向梯度与图层，%d 步内演化成型。"),
    "fig10.row.rule_ca": (": starts from the preset recorded-source prior and measured values, diffusing across 8 neighbours in the same zone over %d steps.",
                          "：起始为预设档案污染源先验与实测值，每一步在同分区 8 邻域内加权扩散平滑（共 %d 步）。"),
    "fig10.step": ("step %d", "第 %d 步"),
    "fig10.steps.note": ("%d steps × 5 m = %d m maximum reach (farthest cell from the %d locations: %d m); measured-value influence decays within 20 m, so site layers govern the pattern beyond.",
                         "%d 步 × 5 m 的最大传播距离为 %d m（距 %d 个取样位置最远为 %d m）；实测值的影响在 20 m 内衰减，更远处由场地图层决定。"),

    # ---- figure 11
    "fig11.title": ("Fig. 11  5-fold cross-validation: performance of the four methods at the test locations", "图 11　5 折交叉验证：四种方法在测试集位置上的预测表现"),
    "fig11.finding": ("With recorded-source priors and site layers, both cellular automata and the random forest improve on the baseline: the neural CA has lower error than "
                      "the random forest on contamination level in %d and than the rule-based CA on lead in %d of %d splits (level error reduction: neural CA %s, rule-based CA %s, "
                      "zone baseline %s, random forest %s). The neural CA separates locations at level medium or high (AUC %.2f) and partially orders concentrations (Spearman ρ %.2f–%.2f).",
                      "结合场地图层与历史污染源先验后，两种元胞自动机与随机森林在主要指标上均优于基准：神经元胞自动机在污染等级上于 %d 次划分误差低于随机森林、在铅浓度上于 %d 次划分低于规则型元胞自动机（共 %d 次；"
                      "污染等级误差降低比例依次为神经元胞自动机 %s、规则型 %s、分区基线 %s、随机森林 %s）。神经元胞自动机可区分中或高等级位置（AUC %.2f），浓度秩次部分一致（Spearman ρ %.2f–%.2f）。"),
    "fig11.a": ("Error reduction of the four methods at the test locations: rule-based CA above the baseline on %d of 7 indicators; both CAs lead on level",
                "四种方法在测试集位置上的误差降低比例：规则型元胞自动机 %d/7 项指标优于基准，两类元胞自动机在污染等级上表现领先"),
    "fig11.wins": ("Splits (of %d) in which the\nneural CA has the lower error than", "神经元胞自动机误差更低的\n划分次数（共 %d 次），对比"),
    "fig11.a.note": ("Marker: mean of %d random splits; line: lowest to highest split (rule-based CA split values range from %s to %s). "
                     "Error: mean absolute error in log10 units (concentrations), Brier score (asbestos), ranked probability score (contamination level). Total cyanide is the exception: the zone baseline has the lower error than the neural CA in %d of %d splits.",
                     "标记：%d 次随机划分的平均；横线：最低到最高的一次划分（规则型元胞自动机单次划分范围为 %s 到 %s）。"
                     "误差：浓度用 log10 单位的平均绝对误差，石棉用 Brier 分数，污染等级用分级概率评分（RPS）。总氰化物例外：%d 次划分（共 %d 次）中分区基线的误差低于神经元胞自动机。"),
    "fig11.b": ("Neural CA, predicted against measured at the test locations: partial agreement in rank (ρ %.2f–%.2f)",
                "神经元胞自动机在测试集位置上的预测值与实测值：秩次部分一致（ρ %.2f–%.2f）"),
    "fig11.b.sub": ("One round of 5 splits, each location in the test set once (n = %d). Filled: detected; open: below the detection limit (drawn at the limit); line: predicted = measured. "
                    "ρ: Spearman rank correlation, also given for two other methods.",
                    "一轮 5 次划分，每个位置作为测试集一次（n = %d）。实心：检出；空心：低于检出限（绘于检出限处）；斜线：预测值 = 实测值。ρ：Spearman 秩相关系数，另两种方法的 ρ 一并列出。"),
    "fig11.b.x": ("Measured (mg/kg)", "实测值（mg/kg）"),
    "fig11.b.y": ("Predicted at test locations (mg/kg)", "作为测试集时的预测值（mg/kg）"),
    "fig11.c": ("Binary variables at the test locations: contamination level separated (AUC %.2f); asbestos close to chance (AUC %.2f)",
                "二值变量在测试集位置上的预测表现：污染等级可区分（AUC %.2f），石棉接近随机水平（AUC %.2f）"),
    "fig11.c.sub": ("Left: predicted probability against the share measured as yes, in groups of 10 or more test predictions; grey line: share = predicted.",
                    "左：按预测概率分组（每组不少于 10 个测试集样本），比较四种方法的预测概率与实测为“是”的比例；灰线：两者相等。"),
    "fig11.c.x": ("Predicted probability", "预测概率"),
    "fig11.c.y": ("Share measured as yes", "实测为“是”的比例"),
    "fig11.auc": ("AUC (mean of %d splits)", "AUC（%d 次划分的平均）"),
    "fig11.auc.note": ("AUC: probability that a positive location receives a higher score than a negative one (0.5 = chance). Pooled across all 133 locations per round (level medium or high): neural CA %.2f, rule-based CA %.2f, zone baseline %.2f, random forest %.2f.",
                       "AUC：实测为“是”的位置获得更高预测概率的比例（0.5 为随机）。按每轮全部 133 个位置合并计算（中或高等级）：神经元胞自动机 %.2f，规则型 %.2f，分区基线 %.2f，随机森林 %.2f。"),

    # ---- figure 12
    "fig12.title": ("Fig. 12  Site-wide maps of the four methods and basis of the neural cellular automaton's predictions", "图 12　四种方法的全场预测分布图及神经元胞自动机的预测依据"),
    "fig12.finding": ("The four methods place the highest probability of level medium or high in the infilled land of Dagenham Breach. The zone baseline and the neural cellular automaton (neural CA) "
                      "differ most in the %d cells of that zone outside the infilled land (%.2f against %.2f; all %d sampled locations there are at level low). "
                      "Without layers, measured values alone give %s level error reduction; once layers are supplied, layers-only and the full model coincide (difference at most %.2f). "
                      "Infilled land and zone dominate; the other %d layers change the error by at most %.3f.",
                      "四种方法都在 Dagenham Breach 的回填范围给出最高的中或高等级概率。分区基线与神经元胞自动机差别最大的是该分区回填范围以外的 %d 个元胞"
                      "（%.2f 对 %.2f；该处 %d 个取样位置实测全为低）。不输入图层时仅凭实测值可降低污染等级误差 %s；输入图层后，“仅图层”与完整模型重合（差别不超过 %.2f）。"
                      "模型主要依靠回填范围和分区，其余 %d 个图层对误差的影响不超过 %.3f。"),
    "fig12.a": ("Whole-column park exceedance probabilities (fitted to all %d sampled locations): highest in Dagenham Breach infill (%.2f–%.2f)",
                "全深度公园筛选值超标预测概率（由全部 %d 个取样位置拟合）：Dagenham Breach 回填范围最高（%.2f–%.2f）"),
    "fig12.a.sub": ("Site-wide predictions averaged across the models fitted to all sampled locations; measured exceedance status shown as points.",
                    "由全部取样位置拟合的全场平均预测概率；圆点标示各取样位置的实测超标状态。"),
    "fig12.p": ("Park exceedance probability", "公园超标预测概率"),
    "fig12.k.high": ("At or above park criteria", "达到公园筛选值（中或高）"),
    "fig12.k.low": ("Below park criteria", "低于公园筛选值（低）"),
    "fig12.b": ("Model disagreement, RD-NCA minus zone baseline: largest in Dagenham Breach outside mapped infill",
                "神经元胞自动机与分区基线的预测概率之差：Dagenham Breach 回填范围以外分歧最大"),
    "fig12.b.bar": ("RD-NCA minus zone baseline\n(sampled cells left blank)", "预测概率之差\n（取样位置所在的元胞留白）"),
    "fig12.b.note": ("Across these %d unsampled cells, the zone baseline gives %.2f and RD-NCA %.2f; none of the %d sampled locations there reached park criteria "
                     "(4 had deep measurements below 1.0 m). "
                     "The zone baseline assigns %.2f across the whole zone; RD-NCA gives %.2f inside mapped infill.",
                     "在这 %d 个未取样元胞中，分区基线给出 %.2f，神经元胞自动机给出 %.2f；该处 %d 个取样位置均未达公园筛选值（其中 4 个含 1.0 m 以下深层样品）。"
                     "分区基线对全区赋同一概率（%.2f）；神经元胞自动机在回填范围内给出 %.2f。"),
    "fig12.c": ("Error reduction by input: site layers supply the main gain and match the combined input",
                "不同输入源的误差降低比例：\n场地图层提供主要增益，与完整输入表现一致"),
    "fig12.c.both": ("Layers and measured values", "图层 + 实测值"),
    "fig12.c.layers": ("Layers only", "仅图层"),
    "fig12.c.samples": ("Measured values only", "仅实测值"),
    "fig12.d": ("Permutation importance of the layers: infilled land and zone dominate; the other %d layers change the error by at most %.3f",
                "各图层的置换特征重要性：主要依据为回填范围和分区，其余 %d 个图层的影响不超过 %.3f"),
    "fig12.d.x": ("Increase in the error of the contamination level when the layer\nis randomly permuted across cells (test locations)",
                  "将该图层在各元胞间随机置换后，\n污染等级误差的增加量（测试集位置）"),
    "fig12.d.sq": ("Indicators associated\nwith the layer (of 7)", "与该图层显著相关的\n指标数（共 7 项）"),
    "fig12.d.note": ("Dark squares: indicators associated with the layer at adjusted p < 0.05 in univariate rank-correlation screening. These results were not supplied to the models.",
                     "深色方块：在单变量秩相关预筛查中与该图层显著相关的指标（多重校正后 p < 0.05）。预筛查结果未输入模型。"),

    # ---- figure 18 (depth stratification & spatial-block generalisation)
    "fig18.title": ("Fig. 18  Depth-stratified exceedances relative to mapped infill and cross-validation performance across horizons",
                    "图 18　不同深度层的超标分布与四种方法在随机验证及 100 m 空间分块下的区分表现"),
    "fig18.finding": ("Below 1.0 m, %d of %d locations (%.1f%%) inside mapped infill exceed public-park C4SL criteria against %d of %d (%.1f%%) outside; within 0–1.0 m, rates are %.1f%% (%d/%d) and %.1f%% (%d/%d). "
                      "All four methods perform near chance at 0–1.0 m (pooled AUC %.2f–%.2f) and reach %.2f–%.2f below 1.0 m under random cross-validation; across 100 m spatial blocks below 1.0 m, "
                      "preset-prior CA (%.2f) and random forest (%.2f) retain higher stability than the 732-parameter neural CA (%.2f).",
                      "在 1.0 m 以下，回填范围内 %d/%d 个位置（%.1f%%）达到公园筛选值，范围外为 %d/%d（%.1f%%）；而在 0–1.0 m 浅层，范围内外分别为 %.1f%%（%d/%d）与 %.1f%%（%d/%d）。"
                      "四种方法在 0–1.0 m 均接近随机水平（合并 AUC %.2f–%.2f），在 1.0 m 以下随机验证达 %.2f–%.2f；在 1.0 m 以下 100 m 空间分块中，先验规则型 CA（%.2f）与随机森林（%.2f）较 732 参数神经元胞自动机（%.2f）更稳定。"),
    "fig18.a": ("Observed park-criteria exceedances by depth interval and priority verification strip",
                "按深度分层的公园筛选值实测超标分布与优先钻孔核验条带"),
    "fig18.a.sub": ("Arsenic, lead, or benzo(a)pyrene at or above public-park Category 4 Screening Levels (C4SL; 2020 and 2022 investigations; %d of %d locations sampled in both depth intervals).",
                    "砷、铅或苯并(a)芘达到或超过公共开放空间第 4 类筛选值（C4SL；2020 与 2022 年勘察；%d/%d 个位置在两个深度层均有样品）。"),
    "fig18.m1": ("Upper 0–1.0 m", "浅层 0–1.0 m"),
    "fig18.m1.s": ("%d / %d exceed (%.1f%%)", "%d / %d 超标（%.1f%%）"),
    "fig18.m2": ("Below 1.0 m", "深层 >1.0 m"),
    "fig18.m3": ("Verification margin", "优先核验边缘带"),
    "fig18.m3.s": ("%d unsampled cells (0 / %d)", "%d 个未取样元胞（0 / %d 超标）"),
    "fig18.k.exc": ("At or above park C4SL", "达到或超过公园筛选值"),
    "fig18.k.ok": ("Below park C4SL", "低于公园筛选值"),
    "fig18.k.inf": ("Mapped historical infill", "档案历史回填范围"),
    "fig18.k.chk": ("Dagenham Breach margin (213 cells)", "Dagenham Breach 非回填边缘（213 元胞）"),
    "fig18.b": ("Exceedance rate inside vs outside mapped infill: 5× contrast below 1.0 m, no contrast at 0–1.0 m",
                "回填范围内外超标率对比：1.0 m 以下相差近 5 倍，0–1.0 m 浅层无差异"),
    "fig18.b.in": ("Inside mapped infill", "历史回填范围内"),
    "fig18.b.out": ("Outside mapped infill", "历史回填范围外"),
    "fig18.b.x": ("Share of sampled locations reaching park C4SL (%)", "达到公园用地筛选值的取样位置比例（%）"),
    "fig18.b.h1": ("Upper 0–1.0 m\n(n = 91)", "浅层 0–1.0 m\n（n = 91）"),
    "fig18.b.h2": ("Below 1.0 m\n(n = 69)", "深层 >1.0 m\n（n = 69）"),
    "fig18.b.h3": ("All depths\n(n = 133)", "全深度最大值\n（n = 133）"),
    "fig18.b.note": ("Only %d locations have samples in both depth intervals, so spatial coverage differs between 0–1.0 m and below 1.0 m. "
                     "Along the %d unsampled Dagenham Breach margin cells outside mapped infill, mean whole-column exceedance probability is %.2f under the zone baseline versus %.2f under the reaction-diffusion neural cellular automaton (RD-NCA).",
                     "仅 %d 个取样位置在两个深度层均有样品，故浅层与深层的空间覆盖不完全重合。在 Dagenham Breach 回填范围外的 %d 个未取样边缘元胞上，分区基线与反应扩散神经元胞自动机（RD-NCA）预测的全深度平均超标概率分别为 %.2f 与 %.2f。"),
    "fig18.c": ("Pooled area under the receiver operating characteristic curve (ROC-AUC): random cross-validation (CV) vs 100 m spatial-block CV",
                "三个深度层下四种方法的受试者工作特征曲线下面积（ROC-AUC）：分层随机交叉验证对比 100 m 空间分块 5 折验证"),
    "fig18.c.rand": ("Stratified random CV (15 splits, pooled)", "分层随机交叉验证（15 次划分合并）"),
    "fig18.c.blk": ("100 m spatial-block CV (5 folds, pooled)", "100 m 空间分块验证（5 折合并）"),
    "fig18.c.ch": ("Chance (0.50)", "随机水平（0.50）"),
    "fig18.c.x": ("Pooled ROC-AUC (park C4SL exceedance)", "合并 ROC-AUC（公园筛选值超标区分度）"),
}
