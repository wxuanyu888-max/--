"""
跑得快游戏引擎单元测试
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from src.env.game import PaoDeKuaiGame, Player
from src.env.card import Card, Rank, Suit, analyze_hand, can_beat, CardType


class TestPlayer:
    """玩家类测试"""
    
    def test_player_creation(self):
        """测试玩家创建"""
        player = Player(0)
        assert player.player_id == 0
        assert player.hand == []
        assert not player.is_done
        assert not player.has_played
    
    def test_is_bao_dan(self):
        """测试报单"""
        player = Player(0)
        assert not player.is_bao_dan
        
        player.hand = [Card(Rank.THREE, Suit.SPADES)]
        assert player.is_bao_dan
        
        player.hand.append(Card(Rank.FOUR, Suit.SPADES))
        assert not player.is_bao_dan
    
    def test_is_bao_shuang(self):
        """测试报双"""
        player = Player(0)
        assert not player.is_bao_shuang
        
        player.hand = [Card(Rank.THREE, Suit.SPADES), Card(Rank.FOUR, Suit.SPADES)]
        assert player.is_bao_shuang


class TestGame:
    """游戏引擎测试"""
    
    def test_game_creation(self):
        """测试游戏创建"""
        game = PaoDeKuaiGame(seed=42)
        assert len(game.players) == 3
        assert not game.game_done
    
    def test_reset(self):
        """测试游戏初始化"""
        game = PaoDeKuaiGame(seed=42)
        hands, first_player = game.reset()
        
        assert len(hands) == 3
        assert all(len(hand) == 15 for hand in hands)
        assert first_player in [0, 1, 2]
        
        # 检查首家是否有♦3
        first_player_hand = hands[first_player]
        has_diamond_three = any(
            c.rank == Rank.THREE and c.suit == Suit.DIAMONDS 
            for c in first_player_hand
        )
        assert has_diamond_three
    
    def test_deal(self):
        """测试发牌"""
        game = PaoDeKuaiGame()
        game.reset()
        
        total_cards = sum(len(p.hand) for p in game.players)
        # 3个玩家 * 15张 = 45张
        assert total_cards == 45


class TestCardTypes:
    """牌型测试"""
    
    def test_single(self):
        """测试单张"""
        cards = [Card(Rank.SEVEN, Suit.HEARTS)]
        hand_type = analyze_hand(cards)
        assert hand_type is not None
        assert hand_type.card_type == CardType.SINGLE
        assert hand_type.rank == Rank.SEVEN
    
    def test_pair(self):
        """测试对子"""
        cards = [Card(Rank.KING, Suit.HEARTS), Card(Rank.KING, Suit.CLUBS)]
        hand_type = analyze_hand(cards)
        assert hand_type is not None
        assert hand_type.card_type == CardType.PAIR
        assert hand_type.rank == Rank.KING
    
    def test_bomb(self):
        """测试炸弹"""
        cards = [
            Card(Rank.QUEEN, Suit.HEARTS), Card(Rank.QUEEN, Suit.CLUBS),
            Card(Rank.QUEEN, Suit.DIAMONDS), Card(Rank.QUEEN, Suit.SPADES)
        ]
        hand_type = analyze_hand(cards)
        assert hand_type is not None
        assert hand_type.card_type == CardType.BOMB
        assert hand_type.rank == Rank.QUEEN
    
    def test_straight(self):
        """测试顺子"""
        cards = [
            Card(Rank.THREE, Suit.HEARTS), Card(Rank.FOUR, Suit.HEARTS),
            Card(Rank.FIVE, Suit.HEARTS), Card(Rank.SIX, Suit.HEARTS),
            Card(Rank.SEVEN, Suit.HEARTS)
        ]
        hand_type = analyze_hand(cards)
        assert hand_type is not None
        assert hand_type.card_type == CardType.STRAIGHT
        assert hand_type.rank == Rank.SEVEN
    
    def test_double_straight(self):
        """测试连对"""
        cards = [
            Card(Rank.THREE, Suit.HEARTS), Card(Rank.THREE, Suit.CLUBS),
            Card(Rank.FOUR, Suit.HEARTS), Card(Rank.FOUR, Suit.CLUBS),
            Card(Rank.FIVE, Suit.HEARTS), Card(Rank.FIVE, Suit.CLUBS)
        ]
        hand_type = analyze_hand(cards)
        assert hand_type is not None
        assert hand_type.card_type == CardType.DOUBLE_STRAIGHT


class TestCompare:
    """比较器测试"""
    
    def test_bomb_beats_everything(self):
        """炸弹最大"""
        bomb_8 = analyze_hand([
            Card(Rank.EIGHT, Suit.SPADES), Card(Rank.EIGHT, Suit.HEARTS),
            Card(Rank.EIGHT, Suit.CLUBS), Card(Rank.EIGHT, Suit.DIAMONDS),
        ])
        
        pair_8 = analyze_hand([
            Card(Rank.EIGHT, Suit.SPADES), Card(Rank.EIGHT, Suit.HEARTS),
        ])
        
        assert can_beat(bomb_8, pair_8)
        assert not can_beat(pair_8, bomb_8)
    
    def test_same_type_compare(self):
        """同牌型比较"""
        pair_8 = analyze_hand([
            Card(Rank.EIGHT, Suit.SPADES), Card(Rank.EIGHT, Suit.HEARTS),
        ])
        pair_9 = analyze_hand([
            Card(Rank.NINE, Suit.SPADES), Card(Rank.NINE, Suit.HEARTS),
        ])
        
        assert can_beat(pair_9, pair_8)
        assert not can_beat(pair_8, pair_9)
    
    def test_bomb_compare(self):
        """炸弹比较"""
        bomb_8 = analyze_hand([
            Card(Rank.EIGHT, Suit.SPADES), Card(Rank.EIGHT, Suit.HEARTS),
            Card(Rank.EIGHT, Suit.CLUBS), Card(Rank.EIGHT, Suit.DIAMONDS),
        ])
        bomb_9 = analyze_hand([
            Card(Rank.NINE, Suit.SPADES), Card(Rank.NINE, Suit.HEARTS),
            Card(Rank.NINE, Suit.CLUBS), Card(Rank.NINE, Suit.DIAMONDS),
        ])
        
        assert can_beat(bomb_9, bomb_8)
        assert not can_beat(bomb_8, bomb_9)


class TestGameplay:
    """游戏流程测试"""
    
    def test_valid_actions_first_player(self):
        """测试首家合法动作"""
        game = PaoDeKuaiGame(seed=42)
        game.reset()
        
        # 首家应该有合法动作
        valid = game.get_valid_actions(game.current_player, is_last=False)
        assert len(valid) > 0
    
    def test_play_cards(self):
        """测试出牌"""
        game = PaoDeKuaiGame(seed=42)
        game.reset()
        
        # 获取首家合法动作
        valid = game.get_valid_actions(game.current_player, is_last=False)
        cards = valid[0]
        
        # 出牌
        success, error = game.play_cards(game.current_player, cards)
        assert success
        assert error == ""
        
        # 检查玩家状态
        player = game.players[game.current_player]
        assert player.has_played
    
    def test_game_end(self):
        """测试游戏结束"""
        game = PaoDeKuaiGame(seed=42)
        game.reset()
        
        # 模拟快速结束游戏（简化测试）
        # 直接让两个玩家完成
        game.players[0].is_done = True
        game.players[1].is_done = True
        game._check_game_end()
        
        assert game.game_done
    
    def test_get_game_result(self):
        """测试获取游戏结果"""
        game = PaoDeKuaiGame(seed=42)
        game.reset()
        
        # 游戏未结束时返回空
        result = game.get_game_result()
        assert result == {}


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
