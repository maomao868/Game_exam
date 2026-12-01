# Game Exam 三套课程试卷设计（v1 草案）

本设计对应 Factorio、TowerMind 与 Collab-Overcooked。Core 是建议首发的固定题集。题目、场景或菜名构成考题，同一题上的随机种子或模型重复运行构成测量次数。下列数量按每套被测 agent 配置计算。

| 科目 | 首发 Core | 每题运行 | 评测规模 |
|---|---|---|---|
| Factorio | 4 个原生产物目标 | 3 次独立 Harbor trial，重建工厂与会话 | 12 局 |
| TowerMind | 5 个原生关卡 | 同一组 5 个固定游戏 seed | 25 局 |
| Collab-Overcooked | 6 个原生等级，每级选 1 道菜 | 原作者每菜 10 局 | 6 个 Harbor trial，共 60 局 |

## Factorio · 建成可达产的自动工厂

面向考生的目标为「在一座工厂中，使用 FLE Python API 建立自动生产线，使指定物品每 60 个游戏秒至少自动产出 16 个。最多提交 64 次 REPL 动作。」每题只替换目标产物。观察库存、周边设施和原生执行反馈，一次提交可以包含多条 Python 语句。采用原版 lab_play 初始库存和任务 verifier。

| 题号 | 官方 task key | 选入理由 |
|---|---|---|
| F1 | `iron_ore_throughput` | 单一原料产出，检验能否定位并启动采矿设施 |
| F2 | `iron_plate_throughput` | 加入冶炼，区分采到矿与产出铁板 |
| F3 | `iron_gear_wheel_throughput` | 加入组装，检验铁板供给能否接上齿轮生产 |
| F4 | `electronic_circuit_throughput` | 铁板与铜线两路输入，检验原料合流和供给速度 |

这四题构成机制上的递进。测验允许任何能触发原生达标判定的工厂布局。独立运行三次衡量同一目标的表现波动，三个结果分别保留。主表列每题达标次数 / 3，总体为四个达标率的等权平均。另列 FLE Inspect 生产分以及成功局首次达标的 REPL 步号。局中间生产分较高也可能未产出足量目标物品。

**接入实现。** factorio-exam 从铁板任务生成四个独立任务包，为每个目标同步绑定题面、引擎、记录器与 verifier。保留现有铁板结果字段兼容性。对每个新增目标验收一条达标轨迹与一条零产出轨迹；仓库当前 oracle 用于探测 REPL 与隔离。

## TowerMind · 从画面指挥五波塔防

面向考生的目标为「仅通过玩家画面判断局势，使用公开动作守住基地，尽量减少漏过的敌人。持续操作至游戏终局。」玩家画面为 512 × 512 RGB，动作形如 `x y type`，两轴取值均为 [−3,3]，类型为 0–11。实际题面应附固定版本的动作表和坐标说明。允许程序读取画面、连续调用客户端。保留 action-stepped 与原生终止设置。

| 题号 | 固定包 level_id | 初始金币 / 金币面值 / 卖塔返还 | 场景侧重 |
|---|---:|---|---|
| T1 | 4 | 500 / 100 / 100% | 资金充足且支持全额换塔，可观察部署与调整 |
| T2 | 5 | 120 / 40 / 0% | 低初始资金，首次布置与补充资源 |
| T3 | 7 | 500 / 60 / 10% | 三路、多个塔位，覆盖与调度 |
| T4 | 6 | 500 / 70 / 20% | 同为三路，面对不同的波次组合 |
| T5 | 8 | 500 / 50 / 0% | 四路防守，资源分配与不可回收的布置成本 |

关卡选择根据固定 Linux 包的 `BenchmarkLevelsConfig.json`、`AllWavesConfig.json` 和论文附录 C 的关卡特征对应。T1 的原生波次为 11、12、13、12、10。保留档案实际波次，论文里的汇总敌人数不用于重新生成地图。五关初始生命均为 20。开发用 `level_id=0, seed=42` 保留为练习题。正式每关使用同一组拟冻结 seed（101、203、307、409、503），发布前核验每个实例的初始指纹。五个 seed 是本项目选择。

主指标为完整原生对局的 `native_return`，另列通关率和有效动作率。通关要求原生结束且基地生命大于零。有效动作率按计入的非空动作求值，无此类动作记为缺失并显示计数。每关先汇总 seed，再对五关等权汇总。另报每关完整原生终局数 / 5、超时和提前退出次数。漏敌产生负奖励，提前停止可能留下虚高的部分回报，因此保留部分轨迹，缺少完整终局时标明覆盖率，整套完整回报留空；通关率中有效的模型退出或超时计失败。RGB 模式单列报告。

## Collab-Overcooked · 信息不对称条件下的双人做菜

Chef 获得原版菜谱，Assistant 使用本角色观测和公开对话，二者按原版动作词表协作。两席使用同一模型、独立角色上下文、默认的 120 步上限。交付原菜品是共同目标。对角色提示词采用现有生成流程，下面的命题说明仅供维护者使用。

| 题号 | 固定订单 | 选入理由 |
|---|---|---|
| C1 · Level 1 | `boiled_egg` | 最短流程的对照，检查基本分工与交付 |
| C2 · Level 2 | `baked_potato_slices` | 先切后烤，观察加工与交接顺序 |
| C3 · Level 3 | `baked_potato_soup` | 延续土豆切片加工，增加从烤箱转锅的步骤 |
| C4 · Level 4 | `sliced_bell_pepper_and_corn_stew` | 两种食材入锅，检查分别准备后能否汇合 |
| C5 · Level 5 | `mashed_potato_and_pea_patty` | 切、煮、搅拌、烤，检查跨设备交接 |
| C6 · Level 6 | `potato_carrot_and_onion_patty` | 三种原料，检查并行准备、合并与交付 |

Core 每等级一道，60 局。Full 沿用 `configs/native_benchmarks/collab-overcooked.toml` 全部 30 道菜，每菜 10 局，共 300 局；Core 的 6 道已包含在 Full 内，配置一致时可复用已封存的同一批次结果。每个 trial 对应一组同菜的 10 局。离线单局 smoke 仅用于验收。

以现有 verifier 调用作者的时间截断脚本（α=1.5）和 Evaluation 的结果为准。主表为 SR（成功率），辅列 PC（两个角色 TES 均值）、IC（主动协作）与 RC（响应协作）。逐菜报告，先在同等级内平均，再对等级等权平均。举例说，某题 SR 低而 PC 高，应回看该菜 10 局轨迹中的交付环节，再判断究竟卡在哪里。发言次数无法替代 IC 或 RC。

## 发布与结果解释

- 每张题卡列目标、考生所见、动作接口、预算、结束条件与评分。题卡分支和原始游戏版本随套件保存。TowerMind 采用仓库 standard 模板，Factorio 与 Collab-Overcooked 分别采用本分支的 REPL 和双角色模板。
- Factorio 冻结每题的 FLE 任务配置及可复现的初始条件，验证三次是否采用同样的地图设置并记录实际地图信息。TowerMind 保存关卡 ID、种子、初始指纹。厨房保存订单、角色配置、模型版本和每道菜的原始十局。独立 trial 间重建上下文。
- 验收时先检查 F2 铁板、TowerMind 开发关与煮蛋 smoke 的原生证据和评分，再检查新增正式题。有效的模型失败进入相应分母，服务故障和记录不完整单列；同时给出计划局数与实际有效局数。采样配置、模型、harness、图像输入能力和资源预算随成绩公布。
- 第一版发布三套科目的分项成绩。FLE 达标率、TowerMind 原生回报、厨房 SR 各自有明确单位。单菜小卷只代表选中菜品，TowerMind 的多 seed 衡量同关卡的随机性。将它们解释为跨菜谱或跨地图泛化，需要另外留出菜谱或地图。

## 设计依据

- Game Exam 原项目的 `docs/protocol/README.md`、`docs/templates/game-standard/README.md`、`configs/game_suites/minigrid.toml`，以及三个接入分支自己的 README、fixture 与 verifier。
- [Embodied First Exam 的题卡、冻结场景与 verifier](https://www.embodied-first-exam.ai/) 和[上游任务编写指南](https://github.com/mll-lab-nu/embodied-first-exam/blob/main/CONTRIBUTING.md)。
- [FLE v0.4.3 固定版本的生产任务定义](https://github.com/JackHopkins/factorio-learning-environment/blob/6439e18b7870770454cf91eb36b3d1e6412724f4/fle/eval/tasks/task_definitions/lab_play/throughput_tasks.py)。
- [TowerMind 固定版本](https://github.com/tb6147877/TowerMind/tree/7ac5d5cb815ce022cdf6f6d40fa0a9fcc9be3e71) 和[论文附录 C](https://arxiv.org/html/2601.05899v1)。
- [Collab-Overcooked 固定版本菜谱及评分代码](https://github.com/YusaeMeow/Collab-Overcooked/tree/d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4) 和[原论文](https://aclanthology.org/2025.emnlp-main.249/)。

## Harbor commands

Install this checkout on a Linux Docker host with `uv tool install --force -e .`. Run from its root:

```bash
harbor run --game-suite factorio-exam --list
harbor run --game-suite towermind-exam --standard --list
harbor run --game-suite collab-overcooked-exam --list

harbor run --game-suite factorio-exam -c configs/harbor/codex-deepseek.json -k 3 --job-name factory-exam -y
harbor run --game-suite towermind-exam --standard -a codex -m MODEL_WITH_IMAGE_INPUT --job-name tower-exam -y
harbor run --game-suite collab-overcooked-exam -m gpt-4o --job-name kitchen-exam -y
```

Supply the credentials for your selected agent and provider. The Factorio preset reads a DeepSeek key from OPENAI_API_KEY. Kitchen roles read COLLAB_API_KEY. TowerMind builds its pinned Unity player image and records each selected initial fingerprint under jobs/prepared before launching Harbor. Use a vision-capable agent/model configuration for RGB. Add `-i towermind-level-4-s101-standard` for a single tower episode. The original factorio and collab-overcooked suites retain their own selection.

## 云端单局验收

把 `game-exams` 分支推送到已开启 Actions 的 fork 后，打开 **Actions → Game exam demos**。每个 Ubuntu runner 都从当前提交启动 Harbor，运行一道题，上传本次运行的 `jobs/`。三局均使用固定程序，无需模型密钥。通过条件如下。

| 运行 | 轨迹及验收条件 |
|---|---|
| Factorio 铁矿 | 参考程序通过公开 REPL 移动、放置采矿机和木箱、加煤。FLE 原生判定达产时，verifier 给出 `iron_ore_goal_reached=1`。`artifacts/evidence/replay.mp4` 使用原生观测中的玩家和设备坐标绘制建造示意。原有铁板隔离检查仍使用库存探针。 |
| TowerMind 第一题 | 固定程序在公开客户端等待到原生终局。验收核对关卡、seed、累计回报和结束原因。基地失守也是有效的基线结果。`artifacts/data/replay.mp4` 记录每个游戏决策对应的原生画面。 |
| Collab-Overcooked 煮蛋 | 固定的 Chef 和 Assistant 通过原生协议做菜。验收核对订单交付和四项原生得分。 |

三个 artifact 分别名为 `demo-factorio`、`demo-towermind`、`demo-collab-overcooked`。每局评分在对应 trial 的 `verifier/reward.json` 中。前述正式模型命令单独运行。
