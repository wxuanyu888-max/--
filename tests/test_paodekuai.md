# 跑得快代码审查与测试用例

## 一、代码审查发现的问题

### 1. 连对生成逻辑bug (game.py:246-259)

**问题**：当手中有 33445566 时，当前代码在生成连对时会漏掉 445566 这种组合。

```python
# 当前有问题的代码
for i in range(start, len(unique_ranks)):
    if counter[unique_ranks[i]] >= 2:
        double_straight.append(unique_ranks[i])
    else:
        break  # ← 这里直接break会跳过可能的后续连续对子
```

**应该**：需要使用滑动窗口或者更智能的方式找出所有可能的连对。

---

### 2. 顺子生成逻辑不完整 (game.py:221-240)

**问题**：当前代码只能生成从某个起点开始的最长顺子，无法生成较短顺子（如手中有 3456789 时，只能生成 34567，无法生成 45678）。

---

### 3. 炸弹规则不完整 (game.py:213-219)

**问题**：缺少"炸弹可以炸炸弹"的规则。按照标准跑得快规则，更大的炸弹可以炸更小的炸弹。

---

### 4. 报单/报双规则缺失

**问题**：标准跑得快规则中：
- 报单：只剩1张牌时必须出最大的单张
- 报双：只剩2张牌时必须出最大的对子

当前代码只做了简单过滤，不完整。

---

### 5. 飞机牌型支持不完整

**问题**：
- 只支持2组三张的飞机（333444），不支持更长的飞机（333444555）
- 散翅膀飞机的处理逻辑不够完善

---

### 6. 得分计算问题 (game.py:508-543)

**问题**：
- 没有处理"春天"（赢家未受任何阻挡）的加倍
- "关一家"奖励规则计算有误

---

### 7. 游戏结束检查时机错误 (game.py:488-498)

**问题**：`_check_game_end`只在所有玩家都完成时才被调用，导致游戏要等3个玩家都出完才结束。

**修复**：在`next_player`中每次切换玩家时都检查是否满足结束条件。

**症状**：当2个玩家出完牌后，游戏继续进行，直到第3个玩家也出完才结束，导致得分计算错误。

---

### 8. 得分计算逻辑问题 (game.py:508-543)

**问题**：当前得分计算使用"向上取整"导致小牌数得分不正确，且未考虑特殊情况。

---

### 9. 牌型识别优先级错误 (card.py:226-360)

**问题**：`analyze_cards` 函数返回的牌型列表中，3带2被错误地排在连对/对子后面，导致识别时选错牌型。

**症状**：`J,J,J,Q,Q` 被识别为"连对"或"对子"而不是"3带2"。

**修复**：
1. 调整牌型识别顺序和优先级
2. 连对识别时排除已经有3张或更多的情况
3. 检查连对时验证牌值是否真正相邻

---

### 10. 连对识别逻辑bug (card.py:277-293)

**问题**：
1. 没有检查相邻牌值是否连续（如J和Q差值为1）
2. 没有排除有3张或4张的情况（这些应该是炸弹或3带2）

**修复**：增加相邻性检查，并排除非2张的情况。

---

## 二、测试用例

### 测试1：连对生成测试

```python
# 测试手牌: 3♠3♥ 4♠4♥ 5♠5♥ 6♠6♥ (33445566)
# 应该能生成以下连对:
# - 334455
# - 445566
# - 33445566

hand = [
    Card(Rank.THREE, Suit.SPADES),
    Card(Rank.THREE, Suit.HEARTS),
    Card(Rank.FOUR, Suit.SPADES),
    Card(Rank.FOUR, Suit.HEARTS),
    Card(Rank.FIVE, Suit.SPADES),
    Card(Rank.FIVE, Suit.HEARTS),
    Card(Rank.SIX, Suit.SPADES),
    Card(Rank.SIX, Suit.HEARTS),
]
# 预期：应生成3种连对组合
```

### 测试2：顺子生成测试

```python
# 测试手牌: 3♠4♥5♠6♥7♠8♠9♥ (3456789)
# 接上家34567时，应该可以出34567或45678或56789

hand = [
    Card(Rank.THREE, Suit.SPADES),
    Card(Rank.FOUR, Suit.HEARTS),
    Card(Rank.FIVE, Suit.SPADES),
    Card(Rank.SIX, Suit.HEARTS),
    Card(Rank.SEVEN, Suit.SPADES),
    Card(Rank.EIGHT, Suit.SPADES),
    Card(Rank.NINE, Suit.HEARTS),
]
# 预期：34567, 45678, 56789 都应该是合法动作
```

### 测试3：炸弹互炸测试

```python
# 测试炸弹互炸
# 玩家手牌: 9♠9♥9♠9♦ (炸弹9)
# 上家出了: 8♠8♥8♣8♦ (炸弹8)
# 应该可以炸

# 预期：9炸弹是合法动作
```

### 测试4：报单规则测试

```python
# 测试报单必须出最大单张
# 玩家手牌: [A♠] (报单)
# 玩家有: A♠, K♥, Q♣, J♦
# 出了: Q♣ (不是最大单张)

# 预期：应该过滤掉 Q♣, J♦ 等小单张，只保留 A♠, K♥
```

### 测试5：飞机牌型测试

```python
# 测试更长飞机
# 玩家手牌: 333444555 + 4张翅膀
# 应该识别为飞机

hand = [
    # 333444555
    Card(Rank.THREE, Suit.SPADES),
    Card(Rank.THREE, Suit.HEARTS),
    Card(Rank.THREE, Suit.CLUBS),
    Card(Rank.FOUR, Suit.SPADES),
    Card(Rank.FOUR, Suit.HEARTS),
    Card(Rank.FOUR, Suit.CLUBS),
    Card(Rank.FIVE, Suit.SPADES),
    Card(Rank.FIVE, Suit.HEARTS),
    Card(Rank.FIVE, Suit.CLUBS),
    # 翅膀
    Card(Rank.SEVEN, Suit.SPADES),
    Card(Rank.EIGHT, Suit.HEARTS),
    Card(Rank.NINE, Suit.SPADES),
    Card(Rank.TEN, Suit.HEARTS),
]
# 预期：应该能识别为飞机333444555
```

### 测试6：得分计算测试

```python
# 测试场景：玩家0赢，玩家1剩3张，玩家2剩5张且未出牌
# 玩家1: 剩3张 = -2分
# 玩家2: 剩5张 + 未出牌 = -3 + (-15) = -18分
# 玩家0: 赢得 2 + 18 = 20分

game = PaoDeKuaiGame()
game.reset()
# ... 模拟游戏过程 ...
result = game.get_game_result()
# 预期：winner=0, scores=[20, -2, -18]
```

---

## 三、修复建议优先级

| 优先级 | 问题 | 难度 | 影响 |
|--------|------|------|------|
| P0 | 连对生成bug | 中 | 高 |
| P0 | 炸弹互炸 | 低 | 高 |
| P1 | 顺子生成不完整 | 中 | 中 |
| P1 | 报单报双规则 | 低 | 高 |
| P2 | 飞机支持更长 | 中 | 中 |
| P1 | 游戏结束时机 | 低 | 高 |
| P0 | 牌型识别优先级 | 中 | 高 | 3带2被误识别为连对/对子 |
| P0 | 连对识别逻辑 | 中 | 高 | 未检查牌值是否相邻，未排除3张的情况 |
