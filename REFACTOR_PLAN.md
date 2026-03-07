# 跑得快强化学习项目重构计划书

## 一、项目现状分析

### 1.1 项目概述
这是一个跑得快（三人斗地主-减法版）纸牌游戏的强化学习AI训练项目，使用PPO算法训练AI。

### 1.2 当前项目结构
```
paodekuai-rl/
├── src/
│   ├── env/               # 游戏环境
│   │   ├── __init__.py    # 模块入口
│   │   ├── card.py        # 扑克牌定义和牌型分析
│   │   ├── game.py        # 游戏引擎核心逻辑
│   │   └── wrapper.py     # Gymnasium环境封装（RL接口）
│   ├── model/             # 神经网络模型
│   │   ├── __init__.py
│   │   └── policy.py      # 策略网络（PPO Actor-Critic）
│   └── utils/             # 工具函数（空目录）
├── scripts/
│   ├── train.py           # PPO训练脚本
│   ├── evaluate.py        # 评估脚本
│   ├── test_game.py       # 游戏测试脚本
│   ├── gui.py             # 图形界面v1
│   └── gui_v2.py          # 图形界面v2（全新设计）
├── tests/
│   └── test_paodekuai.md  # 测试文档
├── docs/
│   └── refactor_plan.md   # 现有重构计划（第一阶段）
├── pyproject.toml         # 项目配置
├── requirements.txt       # 依赖
└── README.md              # 项目说明
```

### 1.3 已知问题

| 优先级 | 问题 | 位置 | 影响 |
|--------|------|------|------|
| 🔴 P0 | 导入错误 - `PlayedCards` 不存在 | wrapper.py:8 | 无法导入模块，训练脚本会失败 |
| 🟡 P1 | 模块耦合 | wrapper.py 依赖 game.py | 难以独立使用游戏引擎 |
| 🟡 P1 | 动作空间硬编码 | wrapper.py:20 | 动作空间固定500，可能不够用 |
| 🟡 P2 | 状态编码未分离 | wrapper.py:70-120 | RL专用状态表示混在环境类中 |
| 🟡 P2 | utils目录为空 | src/utils/ | 缺少工具函数组织 |

---

## 二、重构目标

### 2.1 短期目标（Phase 1）
- [ ] 修复导入错误，使项目可运行
- [ ] 完善测试/调试模式
- [ ] 清理代码，移除冗余

### 2.2 中期目标（Phase 2）
- [ ] 模块化解耦：游戏引擎与RL接口分离
- [ ] 统一GUI版本，删除重复代码
- [ ] 添加配置管理
- [ ] 完善单元测试

### 2.3 长期目标（Phase 3）
- [ ] 优化RL训练效率
- [ ] 添加更多评估指标
- [ ] 支持自定义规则
- [ ] 完善文档和示例

---

## 三、详细重构计划

### Phase 1: Bug修复与基础清理

#### 1.1 修复导入错误
```
问题：wrapper.py 第8行引用不存在的 PlayedCards
修复：从 card.py 的导出中删除 PlayedCards
```

#### 1.2 统一GUI版本
- 当前有两个GUI：gui.py 和 gui_v2.py
- gui_v2.py 代码更规范，保留v2，删除gui.py或合并

#### 1.3 清理空目录
```
删除 src/utils/ 目录（或添加 __init__.py）
```

#### 1.4 测试模式增强（已在gui_v2.py部分实现）
- 多用户切换控制 ✅ (gui_v2.py已实现)
- 出牌验证提示 ✅
- 游戏回放功能 
- 局面评估功能

---

### Phase 2: 模块化解耦

#### 2.1 明确接口边界

```
游戏引擎核心接口（game.py）:
├── reset() -> (hands, first_player)
├── get_valid_actions(player_id, is_last) -> List[List[Card]]
├── play_cards(player_id, cards) -> (success, error)
├── skip(player_id) -> bool
├── next_player()
├── get_game_result() -> Dict
└── get_state(player_id) -> Dict

RL环境封装（wrapper.py）:
├── reset(seed) -> (obs, info)
├── step(action) -> (obs, reward, done, truncated, info)
├── render()
└── close()
```

#### 2.2 抽离状态编码
将 `_get_observation()` 方法中的状态编码逻辑独立出来：
- 创建 `src/utils/state_encoder.py`
- 提供 `encode_state(game, player_id)` 函数
- 可配置的状态编码方式

#### 2.3 动作空间优化
- 当前固定500维，可能不够用
- 建议：使用变长动作空间或动作映射表

---

### Phase 3: 完善测试与文档

#### 3.1 单元测试
- 测试牌型识别（card.py）
- 测试游戏逻辑（game.py）
- 测试状态编码（state_encoder.py）

#### 3.2 文档完善
- 更新 README.md
- 添加 API 文档
- 添加使用示例

---

## 四、重构实施顺序

```
Step 1: 修复Bug
├── 修复 wrapper.py 中的 PlayedCards 导入错误
└── 验证训练脚本可运行: python scripts/train.py --timesteps 1000

Step 2: 代码清理
├── 删除/合并重复的GUI代码
├── 清理空目录
└── 代码格式化 (black, ruff)

Step 3: 模块解耦
├── 抽离状态编码到独立模块
├── 优化动作空间设计
└── 添加配置管理

Step 4: 测试增强
├── 添加单元测试
├── 完善GUI测试模式
└── 添加游戏回放功能

Step 5: 文档与优化
├── 更新项目文档
├── 优化训练效率
└── 添加评估指标
```

---

## 五、预期收益

| 指标 | 当前状态 | 重构后目标 |
|------|----------|------------|
| 代码可运行性 | ❌ 导入错误 | ✅ 可正常训练 |
| 模块耦合度 | 高耦合 | 低耦合，可独立使用 |
| 代码重复 | 2个GUI版本 | 单一版本 |
| 可测试性 | 无单元测试 | 覆盖核心逻辑 |
| 文档完善 | 简单 | 完整文档 |

---

## 六、风险与注意事项

1. **兼容性风险**：修改接口可能影响现有训练脚本
   - 建议：保持核心接口兼容，只扩展新功能

2. **GUI选择**：gui.py 和 gui_v2.py 功能有差异
   - 建议：保留gui_v2.py，标记gui.py为deprecated

3. **RL训练**：修改状态编码可能影响模型收敛
   - 建议：渐进式修改，保持向后兼容

---

*文档版本: v1.0*
*创建日期: 2026-02-20*
