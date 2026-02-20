"""
游戏测试脚本 - 展示游戏运行情况
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.env import PaoDeKuaiGame
from src.env.card import Card, Rank, Suit, analyze_hand, get_card_type_name


def print_hand(hand, title="手牌"):
    """打印手牌"""
    print(f"{title}: ", end="")
    if not hand:
        print("(空)")
        return

    from collections import Counter
    counter = Counter(c.rank for c in hand)
    parts = []
    for rank in sorted(counter.keys(), reverse=True):
        count = counter[rank]
        rank_str = {3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',10:'T',11:'J',12:'Q',13:'K',14:'A',15:'2'}
        parts.append(f"{rank_str[rank]}{count}张")
    print(" ".join(parts))


def print_card_type(cards):
    """识别并打印牌型"""
    if not cards:
        return "空"

    hand_type = analyze_hand(cards, is_last=True)
    if hand_type is None:
        return "未知牌型"

    return get_card_type_name(hand_type.card_type)


def test_game(n_games=1):
    """测试游戏运行"""
    for game_idx in range(n_games):
        print("\n" + "=" * 60)
        print(f"第 {game_idx + 1} 局游戏")
        print("=" * 60)

        game = PaoDeKuaiGame(seed=game_idx)
        hands, first_player = game.reset()

        print(f"率先出牌: 玩家 {first_player} (拥有♦3)")

        # 打印初始手牌
        for i, hand in enumerate(hands):
            print_hand(hand, f"玩家 {i} 初始手牌")

        print("\n" + "-" * 40)
        print("游戏过程:")
        print("-" * 40)

        step = 0
        round_num = 1

        while not game.game_done:
            player_id = game.current_player
            player = game.players[player_id]

            # 检测是否开启新一轮
            is_new_round = (player_id == game.turn_owner)
            if is_new_round and step > 0:
                round_num += 1

            # 获取合法动作
            is_last = len(player.hand) == 0
            valid_actions = game.get_valid_actions(player_id, is_last)

            # 如果没有合法动作，跳过
            if not valid_actions:
                print(f"\n玩家 {player_id} 跳过")
                print(f"  -> 剩余 {len(player.hand)} 张", end="")
                if len(player.hand) == 0:
                    print(" [出完!]", end="")
                print()
                game.skip(player_id)
                step += 1
                continue

            # 随机选择一个动作（模拟）
            action_idx = step % len(valid_actions)
            cards = valid_actions[action_idx]

            # 执行出牌
            success, error = game.play_cards(player_id, cards)

            # 始终显示结果
            from collections import Counter
            counter = Counter(c.rank for c in cards)
            card_desc = ""
            for rank in sorted(counter.keys(), reverse=True):
                count = counter[rank]
                rank_str = {3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',10:'T',11:'J',12:'Q',13:'K',14:'A',15:'2'}
                card_desc += f"{rank_str[rank]}{count}张 "

            if success:
                hand_type = analyze_hand(cards, is_last)
                card_type_name = get_card_type_name(hand_type.card_type) if hand_type else "未知"
                print(f"\n玩家 {player_id} 出: {card_desc}({card_type_name}) [合法]")
                print(f"  -> 剩余 {len(player.hand)} 张", end="")
                if len(player.hand) == 0:
                    print(" [出完!]", end="")
                print()
            else:
                print(f"\n玩家 {player_id} 出: {card_desc} [非法] 错误: {error}")

            # 切换玩家
            game.next_player()
            step += 1

            # 显示轮次信息
            if is_new_round and step > 1:
                print(f"\n----------------------------------------")
                print(f"第 {round_num} 轮 (出牌权: 玩家 {game.turn_owner})")
                print(f"----------------------------------------")

            # 每隔几步显示游戏进度
            if step % 6 == 0:
                print(f"  [游戏进行中... 桌面{len(game.played_cards)}张牌]")

        # 游戏结束
        print("\n" + "=" * 40)
        print("游戏结束!")
        print("=" * 40)

        result = game.get_game_result()
        print(f"赢家: 玩家 {result['winner']}")
        print(f"各玩家剩余牌数: {result['remaining_cards']}")
        print(f"各玩家得分: {result['scores']}")
        print(f"炸弹得分: {result.get('bomb_scores', {})}")


def test_card_types():
    """测试各种牌型识别"""
    print("\n" + "=" * 60)
    print("测试牌型识别")
    print("=" * 60)

    test_cases = [
        # 单张
        ([Card(Rank.SEVEN, Suit.HEARTS)], "单张7"),

        # 对子
        ([Card(Rank.KING, Suit.HEARTS), Card(Rank.KING, Suit.CLUBS)], "对K"),

        # 炸弹
        ([Card(Rank.QUEEN, Suit.HEARTS), Card(Rank.QUEEN, Suit.CLUBS),
          Card(Rank.QUEEN, Suit.DIAMONDS), Card(Rank.QUEEN, Suit.SPADES)], "炸弹Q"),

        # 顺子
        ([Card(Rank.THREE, Suit.HEARTS), Card(Rank.FOUR, Suit.HEARTS),
          Card(Rank.FIVE, Suit.HEARTS), Card(Rank.SIX, Suit.HEARTS),
          Card(Rank.SEVEN, Suit.HEARTS)], "顺子34567"),

        # 连对
        ([Card(Rank.THREE, Suit.HEARTS), Card(Rank.THREE, Suit.CLUBS),
          Card(Rank.FOUR, Suit.HEARTS), Card(Rank.FOUR, Suit.CLUBS),
          Card(Rank.FIVE, Suit.HEARTS), Card(Rank.FIVE, Suit.CLUBS)], "连对33-44-55"),

        # 3带2
        ([Card(Rank.TEN, Suit.HEARTS), Card(Rank.TEN, Suit.CLUBS), Card(Rank.TEN, Suit.DIAMONDS),
          Card(Rank.JACK, Suit.HEARTS), Card(Rank.JACK, Suit.CLUBS)], "3带2"),

        # 3带1 (仅最后一手)
        ([Card(Rank.TEN, Suit.HEARTS), Card(Rank.TEN, Suit.CLUBS), Card(Rank.TEN, Suit.DIAMONDS),
          Card(Rank.JACK, Suit.HEARTS)], "3带1(最后)"),

        # 飞机
        ([Card(Rank.THREE, Suit.HEARTS), Card(Rank.THREE, Suit.CLUBS), Card(Rank.THREE, Suit.DIAMONDS),
          Card(Rank.FOUR, Suit.HEARTS), Card(Rank.FOUR, Suit.CLUBS), Card(Rank.FOUR, Suit.DIAMONDS),
          Card(Rank.SEVEN, Suit.HEARTS), Card(Rank.SEVEN, Suit.CLUBS),
          Card(Rank.EIGHT, Suit.HEARTS), Card(Rank.EIGHT, Suit.CLUBS)], "飞机333444+78"),
    ]

    for cards, desc in test_cases:
        hand_type = analyze_hand(cards, is_last=True)
        if hand_type:
            type_name = get_card_type_name(hand_type.card_type)
            print(f"\n{desc}: {type_name}")
            print(f"  关注牌值: {hand_type.rank}, 牌数: {hand_type.num_cards}")
        else:
            print(f"\n{desc}: 识别失败!")


def test_compare():
    """测试比较器"""
    print("\n" + "=" * 60)
    print("测试比较器")
    print("=" * 60)

    from src.env.card import can_beat

    # 测试炸弹压制
    bomb_8 = analyze_hand([
        Card(Rank.EIGHT, Suit.SPADES), Card(Rank.EIGHT, Suit.HEARTS),
        Card(Rank.EIGHT, Suit.CLUBS), Card(Rank.EIGHT, Suit.DIAMONDS),
    ], is_last=False)

    bomb_9 = analyze_hand([
        Card(Rank.NINE, Suit.SPADES), Card(Rank.NINE, Suit.HEARTS),
        Card(Rank.NINE, Suit.CLUBS), Card(Rank.NINE, Suit.DIAMONDS),
    ], is_last=False)

    pair_8 = analyze_hand([
        Card(Rank.EIGHT, Suit.SPADES), Card(Rank.EIGHT, Suit.HEARTS),
    ], is_last=False)

    print(f"炸弹9 vs 炸弹8: {can_beat(bomb_9, bomb_8)} (应该True)")
    print(f"炸弹8 vs 对8: {can_beat(bomb_8, pair_8)} (应该True)")
    print(f"对8 vs 炸弹8: {can_beat(pair_8, bomb_8)} (应该False)")


if __name__ == "__main__":
    # 测试牌型识别
    test_card_types()

    # 测试比较器
    test_compare()

    # 测试完整游戏
    test_game(n_games=2)
