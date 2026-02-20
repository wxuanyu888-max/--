"""
跑得快游戏环境
"""

from .card import (
    Card, Rank, Suit, create_deck, CardType, HandType,
    analyze_hand, can_beat, has_diamond_three,
    NUM_RANKS, RANK_TO_IDX, get_card_type_name
)
from .game import PaoDeKuaiGame, Player

# wrapper需要gymnasium，可选导入
try:
    from .wrapper import PaoDeKuaiEnv, make_env, get_vec_env
    __all__ = [
        "Card", "Rank", "Suit", "create_deck",
        "CardType", "HandType", "analyze_hand", "can_beat", "has_diamond_three",
        "NUM_RANKS", "RANK_TO_IDX", "get_card_type_name",
        "PaoDeKuaiGame", "Player",
        "PaoDeKuaiEnv", "make_env", "get_vec_env"
    ]
except ImportError:
    __all__ = [
        "Card", "Rank", "Suit", "create_deck",
        "CardType", "HandType", "analyze_hand", "can_beat", "has_diamond_three",
        "NUM_RANKS", "RANK_TO_IDX", "get_card_type_name",
        "PaoDeKuaiGame", "Player"
    ]
