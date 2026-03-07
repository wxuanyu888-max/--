"""
动作空间定义 - 管理合法动作与动作ID的映射
与RL框架解耦，可独立使用
"""

from typing import List, Dict, Tuple
from ..env.game import PaoDeKuaiGame
from ..env.card import Card


# 默认最大动作数
DEFAULT_MAX_ACTIONS = 500


class ActionSpace:
    """
    动作空间管理器
    
    负责：
    1. 将游戏引擎的合法出牌动作映射为连续的整数ID
    2. 将动作ID转换回实际出牌
    """
    
    def __init__(self, max_actions: int = DEFAULT_MAX_ACTIONS):
        self.max_actions = max_actions
        self._action_map: Dict[int, List[Card]] = {}  # action_id -> cards
        self._reverse_map: Dict[Tuple[frozenset, ...], int] = {}  # cards -> action_id
    
    def update_valid_actions(self, game: PaoDeKuaiGame, player_id: int) -> int:
        """
        根据当前游戏状态更新合法动作列表
        
        Returns:
            合法动作的数量
        """
        self._action_map.clear()
        self._reverse_map.clear()
        
        # 获取当前玩家的合法动作
        player = game.players[player_id]
        is_last = len(player.hand) == 0
        valid_actions = game.get_valid_actions(player_id, is_last)
        
        # 构建映射
        for idx, cards in enumerate(valid_actions):
            if idx >= self.max_actions:
                break
            self._action_map[idx] = cards
            
            # 使用牌的rank和数量作为key（忽略花色细节）
            card_key = frozenset((c.rank.value, len([x for x in cards if x.rank == c.rank])) for c in cards)
            # 更简单的key：直接用排序后的rank元组
            card_key = tuple(sorted((c.rank.value for c in cards)))
            self._reverse_map[card_key] = idx
        
        return len(self._action_map)
    
    def get_action_count(self) -> int:
        """获取当前合法动作数量"""
        return len(self._action_map)
    
    def get_cards(self, action_id: int) -> List[Card]:
        """将动作ID转换为实际出牌"""
        return self._action_map.get(action_id, [])
    
    def get_action_id(self, cards: List[Card]) -> int:
        """将实际出牌转换为动作ID"""
        # 尝试精确匹配
        for idx, c in self._action_map.items():
            if set(c) == set(cards):
                return idx
        
        # 如果没找到，返回0（通常意味着无效动作）
        return -1
    
    def sample(self) -> int:
        """随机选择一个合法动作"""
        import random
        if not self._action_map:
            return 0
        return random.choice(list(self._action_map.keys()))
    
    def is_valid(self, action_id: int) -> bool:
        """检查动作ID是否有效"""
        return action_id in self._action_map


# 便捷函数
def get_action_space_spec(max_actions: int = DEFAULT_MAX_ACTIONS) -> dict:
    """
    获取动作空间规格
    
    Returns:
        dict: 包含 action_space_type, n_actions
    """
    return {
        "type": "Discrete",
        "n": max_actions
    }
