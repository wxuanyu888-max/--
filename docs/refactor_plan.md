# 跑得快强化学习项目重构方案 (第一阶段)

## 一、本阶段目标

优先搭建**跑得快游戏训练场**，实现以下目标：

1. ✅ 修复现有代码Bug
2. ✅ 游戏环境与RL模块解耦
3. ✅ 完善测试/调试模式（支持手动切换用户测试打牌）
4. ⏳ RL模块（后续讨论）

---

## 二、待解决问题清单

### 2.1 必须修复的Bug

| 优先级 | 问题 | 位置 | 修复方案 |
|--------|------|------|----------|
| P0 | 导入错误 | wrapper.py:8 | 删除不存在的 `PlayedCards` 引用 |

### 2.2 游戏与RL解耦

| 优先级 | 问题 | 描述 |
|--------|------|------|
| P1 | 模块耦合 | wrapper.py 依赖 game.py，需要明确接口 |
| P1 | 动作空间 | 将动作空间定义从wrapper中分离 |
| P2 | 状态表示 | 将状态编码逻辑独立出来 |

### 2.3 测试/调试模式增强

| 优先级 | 功能 | 描述 |
|--------|------|------|
| P0 | 多用户切换 | 允许任意玩家由人类控制 |
| P1 | 出牌验证 | 实时显示合法出牌提示 |
| P1 | 游戏回放 | 支持回看历史出牌 |
| P2 | 局面评估 | 显示当前各玩家优劣 |

---

## 三、重构实施计划

### 阶段1: Bug修复与模块清理

- [x] 分析项目结构
- [ ] 修复 wrapper.py 导入错误
- [ ] 清理空目录

### 阶段2: 游戏环境重构

- [ ] 重构游戏引擎接口
- [ ] 抽离RL相关代码到独立模块
- [ ] 完善配置管理

### 阶段3: 测试模式增强

- [ ] 优化GUI测试模式
- [ ] 添加出牌验证提示
- [ ] 添加游戏回放功能
- [ ] 局面评估功能

### 阶段4: 测试与文档

- [ ] 编写单元测试
- [ ] 更新README
- [ ] 添加API文档

---

## 四、RL模块接口设计（为后续预留）

游戏环境与RL模块通过以下接口交互：

```python
# 期望的RL接口（后续实现）
class RLInterface:
    """RL模块需要实现的接口"""
    
    def get_action(self, state: GameState) -> Action:
        """根据游戏状态返回动作"""
        pass
    
    def train(self, experiences: List[Experience]):
        """训练模型"""
        pass
    
    def save(self, path: str):
        """保存模型"""
        pass
    
    def load(self, path: str):
        """加载模型"""
        pass
```

游戏引擎暴露的接口：

```python
class GameEngine:
    """游戏引擎核心接口"""
    
    def reset() -> List[Hand]:
        """开始新游戏，返回各玩家手牌"""
        
    def get_valid_actions(player_id: int) -> List[Action]:
        """获取当前玩家的合法动作列表"""
        
    def play(player_id: int, action: Action) -> Result:
        """执行动作，返回结果"""
        
    def get_state(player_id: int) -> GameState:
        """获取指定玩家视角的游戏状态"""
        
    def get_game_result() -> GameResult:
        """游戏结束时获取结果"""
```

---

## 五、当前进度

- [x] 项目分析完成
- [ ] 修复wrapper.py导入错误
- [ ] ...
