"""
跑得快游戏引擎
核心设计：牌型分析器 + 比较器 + 合法动作生成
"""

import random
from typing import List, Optional, Tuple, Dict
from collections import Counter

from .card import (
    Card, Rank, Suit, create_deck, CardType, HandType,
    analyze_hand, can_beat, has_diamond_three
)


class Player:
    """
    玩家类
    
    Attributes:
        player_id: 玩家ID (0, 1, 2)
        hand: 当前手牌列表
        is_done: 是否已完成出牌（手牌已清空）
        has_played: 本局是否已出过牌
    """

    def __init__(self, player_id: int):
        self.player_id = player_id
        self.hand: List[Card] = []
        self.is_done = False       # 是否已出完
        self.has_played = False    # 本局是否已出牌

    def sort_hand(self):
        """整理手牌（按牌值排序）"""
        self.hand.sort(key=lambda c: (c.rank, c.suit))

    @property
    def num_cards(self) -> int:
        """手牌数量"""
        return len(self.hand)

    @property
    def is_bao_dan(self) -> bool:
        """是否报单（只剩1张牌）"""
        return len(self.hand) == 1

    @property
    def is_bao_shuang(self) -> bool:
        """是否报双（只剩2张牌）"""
        return len(self.hand) == 2


class PaoDeKuaiGame:
    """
    跑得快游戏引擎
    
    核心接口：
    - reset(): 初始化游戏
    - get_valid_actions(): 获取合法出牌
    - play_cards(): 执行出牌
    - skip(): 跳过不出牌
    - get_game_result(): 获取游戏结果
    
    Example:
        >>> game = PaoDeKuaiGame(seed=42)
        >>> hands, first_player = game.reset()
        >>> valid_actions = game.get_valid_actions(0, is_last=False)
        >>> success, error = game.play_cards(0, valid_actions[0])
        >>> if game.game_done:
        ...     result = game.get_game_result()
    """

    def __init__(self, seed: Optional[int] = None):
        self.seed = seed
        self.random = random.Random(seed)

        self.players: List[Player] = [Player(i) for i in range(3)]
        self.deck: List[Card] = []

        # 游戏状态
        self.current_player = 0       # 当前出牌玩家
        self.first_player = 0         # 首家（拥有♦3的玩家）
        self.turn_owner = 0           # 拥有出牌权的玩家
        self.last_play: Optional[HandType] = None  # 上一手牌型
        self.last_play_cards: List[Card] = []       # 上一手具体牌
        self.played_cards: List[Card] = []           # 桌上打出的牌
        self.round_num = 0            # 轮次
        self.game_done = False
        self.round_acted = [False, False, False]  # 本轮是否已操作（出牌或跳过）

        # 得分
        self.scores = [0, 0, 0]
        self.bomb_scores = {}  # 炸弹得分记录 {player_id: 炸弹数量}

    def reset(self, shuffle: bool = True) -> Tuple[List[List[Card]], int]:
        """
        初始化游戏
        Returns: (玩家手牌, 率先出牌玩家ID)
        """
        self.deck = create_deck()
        if shuffle:
            self.random.shuffle(self.deck)

        # 发牌，每人15张
        for i in range(3):
            self.players[i].hand = self.deck[i*15:(i+1)*15]
            self.players[i].sort_hand()
            self.players[i].is_done = False
            self.players[i].has_played = False

        # 重置游戏状态
        self.current_player = 0
        self.last_play = None
        self.last_play_cards = []
        self.played_cards = []
        self.round_num = 0
        self.game_done = False
        self.scores = [0, 0, 0]
        self.bomb_scores = {}
        self.round_acted = [False, False, False]

        # 找出拥有♦3的玩家，率先出牌
        first_player = 0
        for i, player in enumerate(self.players):
            if has_diamond_three(player.hand):
                first_player = i
                break

        self.first_player = first_player
        self.current_player = first_player
        self.turn_owner = first_player
        self.round_num = 1

        return [p.hand.copy() for p in self.players], first_player

    def get_valid_actions(self, player_id: int, is_last: bool = False) -> List[List[Card]]:
        """
        获取玩家的合法出牌列表
        """
        player = self.players[player_id]
        hand = player.hand

        if player.is_done:
            return []

        # 判断是否是新轮次的首家
        is_new_round = (player_id == self.turn_owner)

        # 收集所有可能的牌型
        all_plays = []

        if is_new_round:
            # 首家出牌：生成所有合法牌型
            all_plays = self._generate_all_plays(hand, is_last)

            # 首轮必须带♦3
            if self.round_num == 1:
                all_plays = [play for play in all_plays if has_diamond_three(play)]
        else:
            # 接牌：必须能压过上一手
            if self.last_play is not None:
                all_plays = self._generate_beating_plays(hand, self.last_play, is_last, player.is_bao_dan)
            else:
                # 没有上一手（异常情况），按首家处理
                all_plays = self._generate_all_plays(hand, is_last)

        # 过滤：去掉非法组合
        valid_plays = []
        for play in all_plays:
            if self._is_valid_play(play, player):
                valid_plays.append(play)

        # 报单必须出最大单张
        if player.is_bao_dan and valid_plays:
            max_rank = max(c.rank for c in hand)
            # 报单时只能出单张牌，且必须是手中最大的那张
            valid_plays = [play for play in valid_plays
                          if len(play) == 1 and play[0].rank == max_rank]

        return valid_plays

    def _generate_all_plays(self, hand: List[Card], is_last: bool) -> List[List[Card]]:
        """生成所有合法出牌"""
        plays = []
        counter = Counter(c.rank for c in hand)

        # 单张
        for card in hand:
            plays.append([card])

        # 对子
        for rank, count in counter.items():
            if count >= 2:
                cards = [c for c in hand if c.rank == rank][:2]
                plays.append(cards)

        # 三张 (仅最后一手)
        if is_last:
            for rank, count in counter.items():
                if count >= 3:
                    cards = [c for c in hand if c.rank == rank][:3]
                    plays.append(cards)

        # 炸弹
        for rank, count in counter.items():
            if count >= 4:
                cards = [c for c in hand if c.rank == rank][:4]
                plays.append(cards)

        # 顺子
        plays.extend(self._generate_straights(hand))

        # 连对
        plays.extend(self._generate_double_straights(hand))

        # 3带X (仅最后一手)
        if is_last:
            plays.extend(self._generate_triple_with(hand, is_last))

        # 4带X
        plays.extend(self._generate_quad_with(hand))

        # 飞机
        plays.extend(self._generate_planes(hand, is_last))

        return plays

    def _generate_straights(self, hand: List[Card]) -> List[List[Card]]:
        """生成所有顺子"""
        from .card import analyze_hand

        plays = []
        counter = Counter(c.rank for c in hand)
        unique_ranks = sorted(set(c.rank for c in hand if c.rank <= Rank.ACE))

        if len(unique_ranks) < 5:
            return plays

        # 遍历所有可能的顺子起始点
        for start in range(len(unique_ranks)):
            for end in range(start + 5, len(unique_ranks) + 1):
                straight_ranks = unique_ranks[start:end]
                # 检查是否连续且每张只有1张
                if straight_ranks[-1] - straight_ranks[0] != end - start - 1:
                    continue

                # 检查每张牌是否只有1张
                valid = True
                for r in straight_ranks:
                    if counter[r] != 1:
                        valid = False
                        break

                if valid:
                    cards = [c for c in hand if c.rank in straight_ranks]
                    plays.append(cards)

        return plays

    def _generate_double_straights(self, hand: List[Card]) -> List[List[Card]]:
        """生成所有连对"""
        plays = []
        counter = Counter(c.rank for c in hand)
        unique_ranks = sorted(set(c.rank for c in hand if c.rank <= Rank.ACE))

        # 找所有恰好有2张的牌
        double_ranks = [r for r in unique_ranks if counter[r] == 2]

        if len(double_ranks) < 2:
            return plays

        # 遍历所有可能的连对
        for start in range(len(double_ranks)):
            for end in range(start + 2, len(double_ranks) + 1):
                ds_ranks = double_ranks[start:end]
                # 检查是否连续
                if ds_ranks[-1] - ds_ranks[0] != end - start - 1:
                    continue

                cards = []
                for r in ds_ranks:
                    cards.extend([c for c in hand if c.rank == r][:2])
                plays.append(cards)

        return plays

    def _generate_triple_with(self, hand: List[Card], is_last: bool) -> List[List[Card]]:
        """生成3带X (仅最后一手)"""
        plays = []
        counter = Counter(c.rank for c in hand)

        triple_ranks = [r for r, c in counter.items() if c >= 3]

        for tr in triple_ranks:
            remaining = [c for c in hand if c.rank != tr]
            remaining_counter = Counter(c.rank for c in remaining)

            # 333 (仅最后一手)
            if is_last:
                plays.append([c for c in hand if c.rank == tr][:3])

            # 3334 (仅最后一手)
            if is_last and remaining:
                plays.append([c for c in hand if c.rank == tr][:3] + [remaining[0]])

            # 33344 (仅最后一手)
            if is_last:
                pair_ranks = [r for r, c in remaining_counter.items() if c >= 2]
                for pr in pair_ranks:
                    if pr != tr:
                        pair_cards = [c for c in remaining if c.rank == pr][:2]
                        plays.append([c for c in hand if c.rank == tr][:3] + pair_cards)

        return plays

    def _generate_quad_with(self, hand: List[Card]) -> List[List[Card]]:
        """生成4带X"""
        plays = []
        counter = Counter(c.rank for c in hand)

        quad_ranks = [r for r, c in counter.items() if c >= 4]

        for qr in quad_ranks:
            remaining = [c for c in hand if c.rank != qr]

            # 4444
            plays.append([c for c in hand if c.rank == qr][:4])

            # 44445
            if remaining:
                plays.append([c for c in hand if c.rank == qr][:4] + [remaining[0]])

            # 444455
            remaining_counter = Counter(c.rank for c in remaining)
            pair_ranks = [r for r, c in remaining_counter.items() if c >= 2]
            for pr in pair_ranks:
                pair_cards = [c for c in remaining if c.rank == pr][:2]
                plays.append([c for c in hand if c.rank == qr][:4] + pair_cards)

            # 4444556
            if len(remaining) >= 3:
                plays.append([c for c in hand if c.rank == qr][:4] + remaining[:3])

        return plays

    def _generate_planes(self, hand: List[Card], is_last: bool) -> List[List[Card]]:
        """生成飞机"""
        plays = []
        counter = Counter(c.rank for c in hand)

        triple_ranks = sorted([r for r, c in counter.items() if c >= 3])

        if len(triple_ranks) < 2:
            return plays

        # 遍历所有可能的飞机组合
        for start in range(len(triple_ranks) - 1):
            for end in range(start + 2, len(triple_ranks) + 1):
                plane_ranks = triple_ranks[start:end]
                # 检查是否连续
                if plane_ranks[-1] - plane_ranks[0] != end - start - 1:
                    continue

                # 提取飞机主体
                plane_cards = []
                for r in plane_ranks:
                    plane_cards.extend([c for c in hand if c.rank == r][:3])

                remaining = [c for c in hand if c.rank not in plane_ranks]
                wing_count = len(plane_ranks) * 2

                # 完整翅膀
                if len(remaining) >= wing_count:
                    plays.append(plane_cards + remaining[:wing_count])

                # 散翅膀 (仅最后一手)
                if is_last and remaining:
                    plays.append(plane_cards + remaining)

        return plays

    def _generate_beating_plays(
        self,
        hand: List[Card],
        last: HandType,
        is_last: bool,
        is_bao_dan: bool
    ) -> List[List[Card]]:
        """生成能压过上一手的牌"""
        plays = []
        counter = Counter(c.rank for c in hand)

        # 获取所有可能的炸弹
        bomb_ranks = [r for r, c in counter.items() if c >= 4]

        if last.card_type == CardType.SINGLE:
            # 单张
            for card in hand:
                if card.rank > last.rank:
                    plays.append([card])

        elif last.card_type == CardType.PAIR:
            # 对子
            if 2 in [counter.get(r, 0) for r in counter]:
                for rank, count in counter.items():
                    if count >= 2 and rank > last.rank:
                        cards = [c for c in hand if c.rank == rank][:2]
                        plays.append(cards)

        elif last.card_type == CardType.TRIPLE:
            # 三张
            if is_last:
                for rank, count in counter.items():
                    if count >= 3 and rank > last.rank:
                        cards = [c for c in hand if c.rank == rank][:3]
                        plays.append(cards)

        elif last.card_type == CardType.BOMB:
            # 炸弹
            for rank in bomb_ranks:
                if rank > last.rank:
                    cards = [c for c in hand if c.rank == rank][:4]
                    plays.append(cards)

        elif last.card_type == CardType.STRAIGHT:
            # 顺子
            unique_ranks = sorted(set(c.rank for c in hand if c.rank <= Rank.ACE))
            unique_ranks = [r for r in unique_ranks if r > last.rank]

            for r in unique_ranks:
                # 尝试生成相同长度的顺子
                straight_ranks = []
                for check_r in range(r, r + last.num_straight):
                    if check_r in unique_ranks and counter.get(check_r, 0) == 1:
                        straight_ranks.append(check_r)
                    else:
                        break

                if len(straight_ranks) == last.num_straight:
                    cards = [c for c in hand if c.rank in straight_ranks]
                    plays.append(cards)

        elif last.card_type == CardType.DOUBLE_STRAIGHT:
            # 连对
            unique_ranks = sorted(set(c.rank for c in hand if c.rank <= Rank.ACE))
            # 找所有恰好有2张的牌
            double_ranks = [r for r in unique_ranks if counter.get(r, 0) == 2]
            double_ranks = [r for r in double_ranks if r > last.rank]

            for r in double_ranks:
                ds = []
                for check_r in range(r, r + last.num_straight):
                    if check_r in double_ranks:
                        ds.append(check_r)
                    else:
                        break

                if len(ds) == last.num_straight:
                    cards = []
                    for dr in ds:
                        cards.extend([c for c in hand if c.rank == dr][:2])
                    plays.append(cards)

        elif last.card_type in [CardType.TRIPLE_WITH_SINGLE, CardType.TRIPLE_WITH_PAIR]:
            # 3带1/3带2
            if not is_last:
                return []

            triple_ranks = [r for r, c in counter.items() if c >= 3 and r > last.rank]
            for tr in triple_ranks:
                remaining = [c for c in hand if c.rank != tr]

                if last.card_type == CardType.TRIPLE_WITH_SINGLE and remaining:
                    plays.append([c for c in hand if c.rank == tr][:3] + [remaining[0]])

                if last.card_type == CardType.TRIPLE_WITH_PAIR:
                    remaining_counter = Counter(c.rank for c in remaining)
                    pair_ranks = [r for r, c in remaining_counter.items() if c >= 2 and r != tr]
                    for pr in pair_ranks:
                        pair_cards = [c for c in remaining if c.rank == pr][:2]
                        plays.append([c for c in hand if c.rank == tr][:3] + pair_cards)

        elif last.card_type == CardType.QUAD_WITH_SINGLE:
            # 4带1
            quad_ranks = [r for r in bomb_ranks if r > last.rank]
            for qr in quad_ranks:
                remaining = [c for c in hand if c.rank != qr]
                if remaining:
                    plays.append([c for c in hand if c.rank == qr][:4] + [remaining[0]])

        elif last.card_type == CardType.QUAD_WITH_PAIR:
            # 4带2
            quad_ranks = [r for r in bomb_ranks if r > last.rank]
            for qr in quad_ranks:
                remaining = [c for c in hand if c.rank != qr]
                remaining_counter = Counter(c.rank for c in remaining)
                pair_ranks = [r for r, c in remaining_counter.items() if c >= 2]
                for pr in pair_ranks:
                    pair_cards = [c for c in remaining if c.rank == pr][:2]
                    plays.append([c for c in hand if c.rank == qr][:4] + pair_cards)

        elif last.card_type == CardType.QUAD_WITH_TRIPLE:
            # 4带3
            quad_ranks = [r for r in bomb_ranks if r > last.rank]
            for qr in quad_ranks:
                remaining = [c for c in hand if c.rank != qr]
                if len(remaining) >= 3:
                    plays.append([c for c in hand if c.rank == qr][:4] + remaining[:3])

        elif last.card_type in [CardType.PLANE, CardType.PLANE_INCOMPLETE]:
            # 飞机
            triple_ranks = sorted([r for r, c in counter.items() if c >= 3 and r > last.rank])

            for i in range(len(triple_ranks) - last.num_straight + 1):
                plane_ranks = triple_ranks[i:i + last.num_straight]
                # 检查连续
                if plane_ranks[-1] - plane_ranks[0] != last.num_straight - 1:
                    continue

                plane_cards = []
                for r in plane_ranks:
                    plane_cards.extend([c for c in hand if c.rank == r][:3])

                remaining = [c for c in hand if c.rank not in plane_ranks]
                wing_count = len(plane_ranks) * 2

                if last.card_type == CardType.PLANE and len(remaining) >= wing_count:
                    plays.append(plane_cards + remaining[:wing_count])
                elif last.card_type == CardType.PLANE_INCOMPLETE and remaining:
                    plays.append(plane_cards + remaining)

        # 添加炸弹选项
        for rank in bomb_ranks:
            if last.card_type != CardType.BOMB:
                # 非炸弹可以被炸弹压
                cards = [c for c in hand if c.rank == rank][:4]
                if cards not in plays:
                    plays.append(cards)
            elif rank > last.rank:
                # 炸弹压炸弹
                cards = [c for c in hand if c.rank == rank][:4]
                plays.append(cards)

        return plays

    def _is_valid_play(self, play: List[Card], player: Player) -> bool:
        """检查出牌是否合法"""
        if not play:
            return False

        hand_counter = Counter(c.rank for c in player.hand)
        play_counter = Counter(c.rank for c in play)

        for rank, count in play_counter.items():
            if count > hand_counter.get(rank, 0):
                return False

        return True

    def play_cards(self, player_id: int, cards: List[Card]) -> Tuple[bool, str]:
        """
        玩家出牌
        Returns: (是否成功, 错误信息)
        """
        player = self.players[player_id]

        if player.is_done:
            return False, "玩家已完成出牌"

        # 检查是否是合法出牌
        is_last = len(player.hand) == len(cards)
        valid_plays = self.get_valid_actions(player_id, is_last)

        cards_set = set(cards)
        is_valid = False
        for valid_play in valid_plays:
            if set(valid_play) == cards_set:
                is_valid = True
                break

        if not is_valid:
            return False, "非法出牌"

        # 执行出牌
        for card in cards:
            for i, c in enumerate(player.hand):
                if c.rank == card.rank and c.suit == card.suit:
                    player.hand.pop(i)
                    break

        player.has_played = True
        self.played_cards.extend(cards)

        # 分析牌型
        analyzed = analyze_hand(cards, is_last)
        if analyzed:
            self.last_play = analyzed
            self.last_play_cards = cards

            # 记录炸弹
            if analyzed.card_type == CardType.BOMB:
                if player_id not in self.bomb_scores:
                    self.bomb_scores[player_id] = 0
                self.bomb_scores[player_id] += 1

        # 检查是否出完
        if len(player.hand) == 0:
            player.is_done = True
            # 检查游戏是否结束
            self._check_game_end()

        # 出牌后获得出牌权
        self.turn_owner = player_id

        # 重置本轮操作记录
        self.round_acted = [False, False, False]
        self.round_acted[player_id] = True

        return True, ""

    def skip(self, player_id: int) -> bool:
        """玩家跳过"""
        player = self.players[player_id]
        if player.is_done:
            return False

        # 标记该玩家已在本轮操作
        self.round_acted[player_id] = True

        # 先检查游戏是否已结束
        self._check_game_end()
        if self.game_done:
            return True

        # 检查是否所有未完成的玩家都操作过
        active_players = [i for i in range(3) if not self.players[i].is_done]

        # 如果只有一个或零个活跃玩家，游戏即将结束
        if len(active_players) <= 1:
            return True

        all_acted = all(self.round_acted[i] for i in active_players)

        if all_acted:
            # 所有未完成的玩家都操作过，新一轮
            # 出牌权回归 turn_owner
            self.round_acted = [False, False, False]
            self.round_acted[self.turn_owner] = True
            self.current_player = self.turn_owner
            self.round_num += 1
        else:
            # 继续寻找下一个未操作的玩家
            for i in range(1, 4):
                next_id = (player_id + i) % 3
                if not self.players[next_id].is_done and not self.round_acted[next_id]:
                    self.current_player = next_id
                    break

        return True

    def next_player(self):
        """切换到下一个玩家"""
        # 每次切换玩家时检查游戏是否结束
        self._check_game_end()

        if self.game_done:
            return

        # 找到下一个未操作且未完成的玩家
        for i in range(1, 4):
            next_id = (self.current_player + i) % 3
            if not self.players[next_id].is_done and not self.round_acted[next_id]:
                self.current_player = next_id
                return

        # 如果找不到未操作的玩家，找一个未完成的玩家
        for i in range(1, 4):
            next_id = (self.current_player + i) % 3
            if not self.players[next_id].is_done:
                self.current_player = next_id
                self.round_acted[next_id] = True
                return

        self._check_game_end()

    def _check_game_end(self):
        """检查游戏是否结束"""
        done_players = sum(1 for p in self.players if p.is_done)

        # 第2个玩家出完牌时游戏结束
        if done_players >= 2:
            self.game_done = True
            self._calculate_scores()

    def _calculate_scores(self):
        """计算得分"""
        # 找出赢家
        winner_id = None
        for i, player in enumerate(self.players):
            if player.is_done:
                winner_id = i
                break

        if winner_id is None:
            winner_id = 0

        # 剩余牌得分
        for i, player in enumerate(self.players):
            if i == winner_id:
                continue

            remaining = len(player.hand)
            if remaining > 0:
                # 剩余牌数即为扣分（剩1张扣1分，剩2张扣2分）
                penalty = remaining
                self.scores[winner_id] += penalty
                self.scores[i] -= penalty

        # 关一家奖励：非赢家中有人从未出过牌，则该玩家被关，赢家获得15分
        for i, player in enumerate(self.players):
            if i != winner_id and not player.has_played:
                self.scores[winner_id] += 15
                self.scores[i] -= 15

        # 炸弹得分：每个未被压制的炸弹，其他两家各给5分
        # 找出所有炸弹
        for player_id, bomb_count in self.bomb_scores.items():
            # 简化：假设炸弹都没被压制（实际应该跟踪是否被压制）
            self.scores[player_id] += bomb_count * 10  # 2家*5分

    def get_game_result(self) -> Dict:
        """获取游戏结果"""
        if not self.game_done:
            return {}

        winner_id = None
        for i, player in enumerate(self.players):
            if player.is_done:
                winner_id = i
                break

        return {
            "winner": winner_id,
            "scores": self.scores,
            "remaining_cards": [len(p.hand) for p in self.players],
            "played_cards": [p.has_played for p in self.players],
            "bomb_scores": self.bomb_scores,
        }

    def get_state(self, player_id: int) -> Dict:
        """获取指定玩家的视角的游戏状态"""
        player = self.players[player_id]

        other_remaining = []
        for i, p in enumerate(self.players):
            if i != player_id:
                other_remaining.append(len(p.hand))

        return {
            "player_id": player_id,
            "hand": player.hand.copy(),
            "hand_size": len(player.hand),
            "other_remaining": other_remaining,
            "current_player": self.current_player,
            "turn_owner": self.turn_owner,
            "last_play": self.last_play,
            "last_play_cards": self.last_play_cards,
            "played_cards": self.played_cards.copy(),
            "game_done": self.game_done,
            "round_num": self.round_num,
            "is_new_round": self.current_player == self.turn_owner,
        }
