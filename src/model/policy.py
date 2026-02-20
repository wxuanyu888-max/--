"""
策略网络
"""

import torch
import torch.nn as nn
import numpy as np
from typing import Tuple


class PolicyNetwork(nn.Module):
    """策略网络：输入状态，输出动作 logits"""

    def __init__(self, state_dim: int = 200, action_dim: int = 500, hidden_dim: int = 256):
        super().__init__()

        self.network = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, action_dim)
        )

    def forward(self, state: torch.Tensor) -> torch.Tensor:
        return self.network(state)


class ValueNetwork(nn.Module):
    """价值网络：估计状态价值"""

    def __init__(self, state_dim: int = 200, hidden_dim: int = 256):
        super().__init__()

        self.network = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1)
        )

    def forward(self, state: torch.Tensor) -> torch.Tensor:
        return self.network(state)


class ActorCritic(nn.Module):
    """Actor-Critic 组合网络"""

    def __init__(self, state_dim: int = 200, action_dim: int = 500, hidden_dim: int = 256):
        super().__init__()

        # 共享特征提取层
        self.shared = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU()
        )

        # Actor: 策略头
        self.actor = nn.Linear(hidden_dim, action_dim)

        # Critic: 价值头
        self.critic = nn.Linear(hidden_dim, 1)

    def forward(self, state: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """返回 (action_logits, value)"""
        features = self.shared(state)
        action_logits = self.actor(features)
        value = self.critic(features)
        return action_logits, value


def get_device() -> torch.device:
    """获取可用的设备"""
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def state_to_tensor(state: np.ndarray, device: torch.device = None) -> torch.Tensor:
    """将numpy状态转换为torch张量"""
    if device is None:
        device = get_device()
    return torch.FloatTensor(state).to(device)


if __name__ == "__main__":
    # 测试网络
    policy = PolicyNetwork()
    value = ValueNetwork()
    ac = ActorCritic()

    dummy_state = torch.randn(4, 200)

    print("Policy output shape:", policy(dummy_state).shape)
    print("Value output shape:", value(dummy_state).shape)
    logits, v = ac(dummy_state)
    print("Actor output shape:", logits.shape)
    print("Critic output shape:", v.shape)
