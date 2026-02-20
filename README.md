# 跑得快强化学习AI训练项目

## 项目结构

```
paodekuai_rl/
├── src/
│   ├── env/           # 游戏环境
│   │   ├── card.py    # 扑克牌定义
│   │   ├── game.py    # 游戏逻辑
│   │   └── wrapper.py # Gymnasium环境封装
│   ├── model/         # 神经网络模型
│   │   └── policy.py  # 策略网络
│   └── utils/         # 工具函数
├── scripts/
│   ├── train.py       # 训练脚本
│   └── evaluate.py    # 评估脚本
├── tests/             # 单元测试
└── pyproject.toml
```

## 环境要求

- Python 3.9+
- PyTorch 2.0+
- Gymnasium
- Stable-Baselines3

## 训练

```bash
python scripts/train.py
```
