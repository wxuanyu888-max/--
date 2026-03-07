"""
跑得快牌型定义与分析器
核心设计：牌型分析器 + 比较器
"""

from enum import IntEnum
from typing import List, Optional, Tuple
from collections import Counter


class Suit(IntEnum):
    """花色"""
    SPADES = 0      # 黑桃
    HEARTS = 1      # 红桃
    CLUBS = 2       # 梅花
    DIAMONDS = 3    # 方块


class Rank(IntEnum):
    """牌值 3-15 (3-2)"""
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13
    ACE = 14
    TWO = 15


# 牌值到索引的映射
RANK_TO_IDX = {r: r - 3 for r in range(3, 16)}  # 3->0, 4->1, ..., 2->12
NUM_RANKS = 13


class CardType(IntEnum):
    """牌型枚举"""
    SINGLE = 1        # 单张
    PAIR = 2          # 对子
    TRIPLE = 3        # 三张 (仅最后一手)
    BOMB = 4          # 炸弹
    STRAIGHT = 5      # 顺子
    DOUBLE_STRAIGHT = 6  # 连对
    TRIPLE_WITH_SINGLE = 7   # 3带1 (仅最后一手)
    TRIPLE_WITH_PAIR = 8    # 3带2 (仅最后一手)
    QUAD_WITH_SINGLE = 9     # 4带1
    QUAD_WITH_PAIR = 10     # 4带2
    QUAD_WITH_TRIPLE = 11   # 4带3
    PLANE = 12         # 飞机
    PLANE_INCOMPLETE = 13   # 散翅膀飞机


class Card:
    """一张扑克牌"""

    def __init__(self, rank: Rank, suit: Suit = Suit.SPADES):
        self.rank = rank
        self.suit = suit

    def __repr__(self):
        rank_str = {3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8', 9: '9',
                    10: 'T', 11: 'J', 12: 'Q', 13: 'K', 14: 'A', 15: '2'}
        suit_str = {0: '♠', 1: '♥', 2: '♣', 3: '♦'}
        return f"{suit_str[self.suit.value]}{rank_str[self.rank.value]}"

    def __eq__(self, other):
        return self.rank == other.rank and self.suit == other.suit

    def __hash__(self):
        return hash((self.rank, self.suit))

    @property
    def rank_index(self) -> int:
        return RANK_TO_IDX[self.rank.value]


class HandType:
    """
    一手牌的牌型表示
    - card_type: 牌型
    - rank: 关注牌值（用于比较）
    - num_cards: 牌数
    - num_straight: 顺子/连对/飞机的连续数量
    """

    def __init__(self, card_type: CardType, rank: Rank, num_cards: int, num_straight: int = 1):
        self.card_type = card_type
        self.rank = rank
        self.num_cards = num_cards
        self.num_straight = num_straight  # 顺子/连对/飞机的长度

    def __repr__(self):
        return f"HandType({CardType(self.card_type).name}, rank={self.rank}, num={self.num_cards})"

    def __eq__(self, other):
        return (self.card_type == other.card_type and
                self.rank == other.rank and
                self.num_straight == other.num_straight)


# 牌型名称映射
CARD_TYPE_NAMES = {
    CardType.SINGLE: "单张",
    CardType.PAIR: "对子",
    CardType.TRIPLE: "三张",
    CardType.BOMB: "炸弹",
    CardType.STRAIGHT: "顺子",
    CardType.DOUBLE_STRAIGHT: "连对",
    CardType.TRIPLE_WITH_SINGLE: "3带1",
    CardType.TRIPLE_WITH_PAIR: "3带2",
    CardType.QUAD_WITH_SINGLE: "4带1",
    CardType.QUAD_WITH_PAIR: "4带2",
    CardType.QUAD_WITH_TRIPLE: "4带3",
    CardType.PLANE: "飞机",
    CardType.PLANE_INCOMPLETE: "散翅膀飞机",
}


def get_card_type_name(card_type: CardType) -> str:
    return CARD_TYPE_NAMES.get(card_type, "未知")


# ==================== 牌型分析器 ====================

def analyze_hand(cards: List[Card], is_last: bool = False) -> Optional[HandType]:
    """
    分析一手牌，返回唯一的牌型
    """
    if not cards:
        return None

    counter = Counter(c.rank for c in cards)
    num_cards = len(cards)

    # 按牌值数量分组
    ranks_by_count = {}
    for rank, count in counter.items():
        if count not in ranks_by_count:
            ranks_by_count[count] = []
        ranks_by_count[count].append(rank)

    # 1. 炸弹 (4张)
    if 4 in ranks_by_count:
        rank = max(ranks_by_count[4])
        return HandType(CardType.BOMB, rank, 4)

    # 2. 顺子 (5+张)
    if num_cards >= 5:
        result = _analyze_straight(cards, counter)
        if result:
            return result

    # 3. 飞机 (6+张) - 必须在连对之前检查
    # 需要先检查是否有连续的三张牌
    if num_cards >= 6 and 3 in ranks_by_count:
        # 检查是否有至少2个连续的三张牌
        triple_ranks = sorted(ranks_by_count[3])
        has_consecutive = False
        for i in range(len(triple_ranks) - 1):
            if triple_ranks[i + 1] - triple_ranks[i] == 1:
                has_consecutive = True
                break
        if has_consecutive:
            result = _analyze_plane(cards, counter, is_last)
            if result:
                return result

    # 4. 连对 (4+张，每对2张)
    if num_cards >= 4:
        result = _analyze_double_straight(cards, counter)
        if result:
            return result

    # 5. 4带X (5-7张)
    if num_cards >= 5 and 4 in ranks_by_count:
        result = _analyze_quad_with(cards, counter, is_last)
        if result:
            return result

    # 6. 3带X (3-5张，仅最后一手)
    if is_last and 3 in ranks_by_count:
        result = _analyze_triple_with(cards, counter)
        if result:
            return result

    # 7. 三张 (3张，仅最后一手)
    if is_last and num_cards == 3 and 3 in ranks_by_count:
        rank = max(ranks_by_count[3])
        return HandType(CardType.TRIPLE, rank, 3)

    # 8. 对子 (2张)
    if num_cards == 2 and 2 in ranks_by_count:
        rank = max(ranks_by_count[2])
        return HandType(CardType.PAIR, rank, 2)

    # 9. 单张 (1张)
    if num_cards == 1:
        rank = cards[0].rank
        return HandType(CardType.SINGLE, rank, 1)

    return None


def _analyze_straight(cards: List[Card], counter: Counter) -> Optional[HandType]:
    """分析顺子"""
    unique_ranks = sorted(set(c.rank for c in cards if c.rank <= Rank.ACE))

    if len(unique_ranks) < 5:
        return None

    # 从小到大遍历，找所有连续5+的顺子
    for start in range(len(unique_ranks) - 4):
        straight = []
        for i in range(start, len(unique_ranks)):
            if counter[unique_ranks[i]] != 1:  # 顺子每张只能有1张
                break
            straight.append(unique_ranks[i])

            if len(straight) >= 5:
                # 检查是否真正连续
                if straight[-1] - straight[0] == len(straight) - 1:
                    # 返回最长的
                    return HandType(CardType.STRAIGHT, straight[-1], len(straight), len(straight))

    return None


def _analyze_double_straight(cards: List[Card], counter: Counter) -> Optional[HandType]:
    """分析连对 - 每对必须是恰好2张，且不能与>=3张的牌混合"""
    unique_ranks = sorted(set(c.rank for c in cards if c.rank <= Rank.ACE))

    if len(unique_ranks) < 2:
        return None

    # 排除有>=3张的牌（这些应该属于飞机或炸弹）
    ranks_with_3plus = set(r for r, c in counter.items() if c >= 3)
    unique_ranks = [r for r in unique_ranks if r not in ranks_with_3plus]

    if len(unique_ranks) < 2:
        return None

    # 找出所有恰好有2张的牌值
    double_ranks = [r for r in unique_ranks if counter[r] == 2]

    if len(double_ranks) < 2:
        return None

    # 找最长的连续对子
    best_start = 0
    best_len = 0

    for i in range(len(double_ranks)):
        straight = []
        for j in range(i, len(double_ranks)):
            # 检查与前一个是否连续
            if straight and double_ranks[j] - straight[-1] != 1:
                break
            straight.append(double_ranks[j])

        if len(straight) > best_len:
            best_len = len(straight)
            best_start = i

    if best_len >= 2:
        # 返回最小的那对作为关注牌值
        min_rank = double_ranks[best_start]
        return HandType(CardType.DOUBLE_STRAIGHT, min_rank, best_len * 2, best_len)

    return None


def _analyze_quad_with(cards: List[Card], counter: Counter, is_last: bool) -> Optional[HandType]:
    """分析4带X"""
    num_cards = len(cards)

    # 找4张的牌
    quad_ranks = [r for r, c in counter.items() if c == 4]
    if not quad_ranks:
        return None

    for quad_rank in quad_ranks:
        remaining = num_cards - 4
        if remaining == 1:
            return HandType(CardType.QUAD_WITH_SINGLE, quad_rank, 5)
        elif remaining == 2:
            return HandType(CardType.QUAD_WITH_PAIR, quad_rank, 6)
        elif remaining == 3:
            return HandType(CardType.QUAD_WITH_TRIPLE, quad_rank, 7)
        elif is_last and remaining > 0:
            # 最后一手可以带任意牌
            return HandType(CardType.QUAD_WITH_TRIPLE, quad_rank, num_cards)

    return None


def _analyze_triple_with(cards: List[Card], counter: Counter) -> Optional[HandType]:
    """分析3带X (仅最后一手)"""
    num_cards = len(cards)

    # 找3张的牌
    triple_ranks = [r for r, c in counter.items() if c == 3]
    if not triple_ranks:
        return None

    for triple_rank in triple_ranks:
        remaining = num_cards - 3
        if remaining == 0:
            return HandType(CardType.TRIPLE, triple_rank, 3)
        elif remaining == 1:
            return HandType(CardType.TRIPLE_WITH_SINGLE, triple_rank, 4)
        elif remaining == 2:
            return HandType(CardType.TRIPLE_WITH_PAIR, triple_rank, 5)

    return None


def _analyze_plane(cards: List[Card], counter: Counter, is_last: bool) -> Optional[HandType]:
    """分析飞机"""
    # 找所有3张的牌
    triple_ranks = sorted([r for r, c in counter.items() if c >= 3])

    if len(triple_ranks) < 2:
        return None

    # 找最长的连续三张
    best_start = 0
    best_len = 0

    for i in range(len(triple_ranks)):
        plane = []
        for j in range(i, len(triple_ranks)):
            if plane and triple_ranks[j] - plane[-1] != 1:
                break
            plane.append(triple_ranks[j])

        if len(plane) >= 2 and len(plane) > best_len:
            best_len = len(plane)
            best_start = i

    if best_len >= 2:
        # 计算翅膀数量
        num_triples = best_len
        wing_needed = num_triples * 2  # 完整飞机需要2*翅膀

        # 统计飞机需要的牌数
        plane_cards_count = 0
        for r in triple_ranks[best_start:best_start + best_len]:
            plane_cards_count += min(counter[r], 3)

        remaining = len(cards) - plane_cards_count

        if remaining >= wing_needed:
            # 完整翅膀
            min_rank = triple_ranks[best_start]
            return HandType(CardType.PLANE, min_rank, len(cards), best_len)
        elif is_last and remaining > 0:
            # 散翅膀，仅最后一手
            min_rank = triple_ranks[best_start]
            return HandType(CardType.PLANE_INCOMPLETE, min_rank, len(cards), best_len)

    return None


# ==================== 比较器 ====================

def can_beat(play: HandType, last: HandType) -> bool:
    """
    判断play能否压过last
    """
    # 炸弹最大
    if play.card_type == CardType.BOMB:
        if last.card_type != CardType.BOMB:
            return True
        # 炸弹压炸弹：比较牌值
        return play.rank > last.rank

    # 非炸弹不能压炸弹
    if last.card_type == CardType.BOMB:
        return False

    # 牌型必须相同
    if play.card_type != last.card_type:
        return False

    # 顺子/连对/飞机：牌数必须相同
    if play.num_straight != last.num_straight:
        return False

    # 同牌型比较关注牌值
    return play.rank > last.rank


def can_beat_cards(cards: List[Card], last_play: HandType, is_last: bool = False) -> bool:
    """判断一手牌能否压过上一手"""
    hand = analyze_hand(cards, is_last)
    if hand is None:
        return False
    return can_beat(hand, last_play)


# ==================== 辅助函数 ====================

def create_deck() -> List[Card]:
    """创建一副牌（去掉大小王、3个2、3个A、1张K）"""
    deck = []
    removed_ranks = [Rank.TWO, Rank.ACE, Rank.KING]

    for rank in Rank:
        if rank in removed_ranks:
            if rank == Rank.TWO:
                suits_to_remove = [Suit.SPADES, Suit.HEARTS, Suit.CLUBS]
            elif rank == Rank.ACE:
                suits_to_remove = [Suit.SPADES, Suit.HEARTS, Suit.CLUBS]
            elif rank == Rank.KING:
                suits_to_remove = [Suit.SPADES]
            else:
                suits_to_remove = []

            for suit in Suit:
                if suit not in suits_to_remove:
                    deck.append(Card(rank, suit))
        else:
            for suit in Suit:
                deck.append(Card(rank, suit))

    return deck


def has_diamond_three(cards: List[Card]) -> bool:
    """检查是否包含方块3"""
    return any(c.rank == Rank.THREE and c.suit == Suit.DIAMONDS for c in cards)


def cards_to_string(cards: List[Card]) -> str:
    """将牌列表转换为字符串"""
    if not cards:
        return ""
    sorted_cards = sorted(cards, key=lambda c: (c.rank, c.suit))
    return " ".join(str(c) for c in sorted_cards)
