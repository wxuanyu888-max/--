"""
状态编码器 - 将游戏状态编码为神经网络输入
与RL框架解耦，可独立使用
"""

import numpy as np
from typing import List, Optional
from ..env.game import PaoDeKuaiGame
from ..env.card import Card, NUM_RANKS


# 默认状态维度
DEFAULT_STATE_DIM = 200


def encode_state(game: PaoDeKuaiGame, player_id: int, state_dim: int = DEFAULT_STATE_DIM) -> np.ndarray:
    """
    将游戏状态编码为神经网络可用的向量
    
    Args:
        game: 游戏引擎实例
        player_id: 当前玩家ID
        state_dim: 状态向量维度
        
    Returns:
        numpy数组，形状为 (state_dim,)
    """
    obs = np.zeros(state_dim, dtype=np.float32)
    player = game.players[player_id]
    hand = player.hand

    # ===== 1. 我方手牌 (13 * 4 = 52维) =====
    for card in hand:
        idx = card.rank_index * 4 + card.suit.value
        if idx < 52:
            obs[idx] = 1.0

    # ===== 2. 各家剩余牌数 (3维) =====
    offset = 52
    for i, p in enumerate(game.players):
        obs[offset + i] = len(p.hand) / 15.0  # 归一化

    # ===== 3. 当前玩家 (3维 one-hot) =====
    offset = 55
    obs[offset + player_id] = 1.0

    # ===== 4. 桌上打出的牌 (52维) =====
    offset = 58
    for card in game.played_cards[-20:]:  # 只取最后20张
        idx = card.rank_index * 4 + card.suit.value
        if idx < 52:
            obs[offset + idx] += 0.1

    # ===== 5. 上一次出的牌型 (约20维) =====
    offset = 110
    if game.last_play:
        # 牌型类型
        obs[offset + game.last_play.card_type.value] = 1.0

        # 主牌值
        offset2 = offset + 15
        if game.last_play.rank:
            obs[offset2 + game.last_play.rank_index] = 1.0 if game.last_play.rank else 0

        # 牌数
        offset3 = offset + 30
        obs[offset3] = game.last_play.num_cards / 15.0

    # ===== 6. 其他信息 (约20维) =====
    offset = 130

    # 是否首轮
    is_first_round = all(
        p.has_played or p.is_done
        for p in game.players
    )
    obs[offset] = 1.0 if game.last_play is None or is_first_round else 0.0

    # 我是否报单
    obs[offset + 1] = 1.0 if player.is_bao_dan else 0.0

    # 我是否首家
    obs[offset + 2] = 1.0 if game.first_player == player_id else 0.0

    # 各家是否已出牌
    for i, p in enumerate(game.players):
        obs[offset + 3 + i] = 1.0 if p.has_played else 0.0

    return obs


def get_observation_space(state_dim: int = DEFAULT_STATE_DIM) -> dict:
    """
    获取观察空间的规格
    
    Returns:
        dict: 包含 shape, low, high
    """
    return {
        "shape": (state_dim,),
        "low": -1.0,
        "high": 1.0,
        "dtype": np.float32
    }


# 便捷函数：快速获取当前玩家的观察
def get_current_observation(game: PaoDeKuaiGame) -> np.ndarray:
    """获取当前出牌玩家的观察"""
    return encode_state(game, game.current_player)
