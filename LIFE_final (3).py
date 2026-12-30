# -*- coding: utf-8 -*-
"""LIFE - 예측과 전술의 카드 대결
Python 3.9+ / 외부 라이브러리 불필요
실행: python LIFE_FINAL_v2.py

핵심 규칙
- 양쪽은 1~7 중 서로 다른 숫자 3장을 가진다.
- 실제로 겹치는 숫자 개수(0~3)를 예측한다.
- 기본 규칙: 한쪽만 맞히면 그쪽이 공격 성공, 둘 다 맞히거나 둘 다 틀리면 공격 없음.
- 동시 돌파는 가면의 복제 능력보다 우선하며, 거울만 고유 규칙으로 기본 동률 판정을 변경한다.
"""

import os
import random
import sys
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

# -----------------------------------------------------------------------------
# 화면 / 입력
# -----------------------------------------------------------------------------

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def pause(message="[Enter] 계속..."):
    input("\n" + message)


def line(char="─", width=64):
    print(char * width)


def ask_int(prompt: str, low: int, high: int) -> int:
    while True:
        raw = input(prompt).strip()
        try:
            value = int(raw)
            if low <= value <= high:
                return value
        except ValueError:
            pass
        print(f"{low}부터 {high} 사이의 숫자를 입력해 주세요.")


def title_screen():
    clear_screen()
    print(r"""
  ██╗     ██╗███████╗███████╗
  ██║     ██║██╔════╝██╔════╝
  ██║     ██║█████╗  █████╗
  ██║     ██║██╔══╝  ██╔══╝
  ███████╗██║██║     ███████╗
  ╚══════╝╚═╝╚═╝     ╚══════╝

                 THE CARD TABLE
          PREDICT. CHOOSE. OUTPLAY YOURSELF.
""")
    line("═")
    print("당신의 인생을 걸고 도박하러 왔다.")
    print("\n[이곳의 규칙]")
    print("이 세계에서는 돈이 아니라 예측과 선택을 걸고 대결한다.")
    print("나와 상대는 1부터 7까지의 숫자 중 서로 다른 카드 세 장을 가진다.")
    print("두 사람의 카드에 같은 숫자가 몇 개 있는지 예측하고, 정답을 맞혀 공격을 성공시켜라.")
    print("상대의 예측과 전투 방식은 모두 같지 않다. 카드와 행동을 관찰하며 각자의 습관을 찾아내야 한다.")
    print("아이템은 상대의 정보를 알아내거나 카드와 판정을 바꾸고, 전술 카드는 전투의 흐름을 뒤집는다.")
    print("각 상대와의 대결은 최대 세 라운드로 이어진다. 패배해도 얻은 아이템과 전술은 사라지지 않는다.")
    print("\n[이 세계에 온 이유]")
    print("당신에게 상처를 남긴 사람들이 이곳에서 기다리고 있다.")
    print("그들은 저마다 다른 방식으로 당신을 몰아붙인다. 그들의 규칙을 읽고, 그들이 준 고통을 되돌려 주어라.")
    print("고통을 준 이들에게, 더 큰 고통을!")
    print("\n[시작 전 반드시 확인할 추가 규칙]")
    print("1. 아이템 카드는 사용하면 소모된다. 여러 아이템을 조합해 정보·방어·예측·공격 전략을 만들 수 있다.")
    print("2. 전술카드는 소모되지 않지만, 한 번 사용하면 다음 2턴 동안 재사용할 수 없다. 3턴 뒤 다시 사용할 수 있다.")
    print("3. 시간의 조각은 아이템 카드다. 사용하면 현재 라운드의 최대 턴 수가 1턴 늘어나며, 여러 장 사용하면 중첩된다.")
    print("4. 시간의 조각으로 늘어난 턴 수는 현재 라운드에만 적용되고, 다음 라운드에서는 기본 제한으로 초기화된다.")
    print("5. 보스별 라운드 최대 턴 수: 과장·남자친구·부장 8턴 / 아빠 10턴 / 엄마 12턴 / 거울 15턴.")
    print("6. 한 라운드 안에 승패가 나지 않으면 무승부로 처리하고 다음 라운드로 넘어간다.")
    print("7. 각 보스는 서로 다른 고유 패턴과 약점을 가진다. 관찰하고 아이템 조합을 바꾸어 공략하라.")
    line("═")
    pause("[Enter] LIFE 시작")

# -----------------------------------------------------------------------------
# 데이터
# -----------------------------------------------------------------------------

@dataclass
class Item:
    name: str
    description: str


ITEMS: Dict[str, Item] = {
    "기억의 렌즈": Item("기억의 렌즈", "상대 카드 3장을 모두 확인한다."),
    "운명의 실": Item("운명의 실", "상대의 예측을 실제 겹침 수와 다른 숫자로 바꿔 적의 일반 공격을 빗나가게 한다."),
    "작은 단서": Item("작은 단서", "상대 카드 중 무작위 2장을 확인한다."),
    "예감의 조각": Item("예감의 조각", "상대가 이번에 예측한 겹침 개수를 확인한다."),
    "시간 되감기": Item("시간 되감기", "이번 예측이 빗나가면 한 번 더 예측한다."),
    "보호의 문장": Item("보호의 문장", "이번 판 적의 공격 성공을 한 번 막는다."),
    "높은 숫자의 단서": Item("높은 숫자의 단서", "상대 카드 중 가장 높은 숫자 한 장을 공개한다."),
    "겹침 지우개": Item("겹침 지우개", "상대 카드 중 겹치는 숫자 하나를 겹치지 않는 숫자로 바꾼다."),
    "집중의 표식": Item("집중의 표식", "이번 판에 내 예측이 맞으면 공격 효과가 강화된다."),
    "동시 돌파": Item("동시 돌파", "나와 상대가 같은 숫자를 예측하고 그 숫자가 정답이면, 상쇄되지 않고 내 공격이 성공한다."),
    "시간의 조각": Item("시간의 조각", "사용하면 현재 라운드의 최대 턴 수가 1턴 늘어난다. 여러 장 사용하면 효과가 중첩된다."),
}

@dataclass
class Tactic:
    name: str
    description: str


TACTICS: Dict[str, Tactic] = {
    "정밀 분석": Tactic("정밀 분석", "상대 카드 세 장을 전부 공개하고, 이번 턴 정답 공격을 강화한다."),
    "패턴 차단": Tactic("패턴 차단", "보스의 예측을 실제 정답과 다른 숫자로 강제하고, 이번 턴 특수 예측 능력을 차단한다. 정답 공격 성공 시 공격 진행도 +1을 추가한다."),
    "방어 태세": Tactic("방어 태세", "이번 턴 적의 공격을 확실히 막고, 방어에 성공하면 공격 진행도 +1을 얻는다."),
    "허위 정보": Tactic("허위 정보", "보스의 특수 예측을 무력화하고 예측을 반드시 오답으로 만들며, 적의 공격도 한 번 막는다. 정답 공격은 +1 강화된다."),
    "역이용": Tactic("역이용", "적의 공격을 막고 그 힘을 되돌려 공격 진행도 +2를 얻는다."),
    "약점 공략": Tactic("약점 공략", "보스의 고유 약점을 공략한다. 조건을 만족하면 공격 진행도 +2를 얻는다."),
}

@dataclass
class Boss:
    name: str
    epithet: str
    intro: str
    quote: str
    mechanic: str
    weakness: str
    reward_tactic: str

BOSSES: List[Boss] = [
    Boss("과장", "사이렌", "고지식하고 완고하다. 자기 생각이 틀렸다는 말을 가장 싫어하며, 한 번 정한 기준을 좀처럼 바꾸지 않는다.",
         "하나야! 무조건 하나라고!", "자신이 정한 숫자를 고집한다. 플레이 중 그 고집이 어떤 결과를 만드는지 살펴보자.",
         "실제 겹침 수를 1이 아닌 값으로 바꾸면 과장의 예측을 빗나가게 할 수 있다.", "정밀 분석"),
    Boss("남자친구", "분노의 가면", "상대의 행동에 예민하게 반응한다. 특히 누군가 자신보다 먼저 주도권을 잡는 것을 견디지 못한다.",
         "네가 먼저 움직이면, 난 그다음에 움직일 거야.", "직전 턴 네 예측을 따라 한다. 네 공격이 성공하면 다음 턴 반격을 준비하지만, 자신의 예측까지 맞혀야 반격에 성공한다.",
         "공격을 서두르지 않고 방어·교란을 섞으면 반격 준비를 무너뜨릴 수 있다.", "패턴 차단"),
    Boss("부장", "양말 괴물", "모든 것을 규칙과 순서대로 처리해야 직성이 풀린다. 눈앞의 선택지를 하나씩 제한하는 데 익숙하다.",
         "규칙은 규칙이야. 이 카드는 사용할 수 없어.", "전투가 이어지면 네 카드 중 일부를 일시적으로 통제한다. 잠긴 카드도 숫자 계산에는 포함된다.",
         "잠긴 카드도 겹침 계산에는 포함되므로, 남은 카드만 보지 말고 전체 조합을 읽어라.", "방어 태세"),
    Boss("아빠", "금 간 거인", "말보다 압박이 먼저 다가온다. 행동하기 전 주변의 공기가 무겁게 가라앉고, 한 번 움직이기 시작하면 쉽게 멈추지 않는다.",
         "이번에는 피할 수 없을 거다.", "강한 공격을 미리 알린 뒤 다음 행동에서 실행한다. 예고가 보이면 방어 수단을 생각하자.",
         "공격 예고가 나온 다음 턴에 방어 전술을 준비하라.", "허위 정보"),
    Boss("엄마", "빈 병 인형", "빈 병들이 바닥을 구른다. 인형은 이미 모든 일이 정해졌다는 듯 말하지만, 눈앞의 변화에는 무심하다.",
         "이미 다 알고 있어... 모든 건 정해져 있으니까.", "처음 정해진 카드의 흐름을 믿고 예측한다. 카드가 바뀌었을 때 어떤 일이 생기는지 확인하자.",
         "예언을 들은 뒤 실제 카드 구성을 바꾸면 엄마의 예측을 무너뜨릴 수 있다.", "역이용"),
    Boss("거울 속 자신", "완벽한 반사", "거울 속 모습은 네 선택을 가로막고, 빈틈을 노려 반격할 기회를 엿본다.",
         "네 선택을 쉽게 끝낼 수 있을 거라 생각하지 마.", "초반 4턴 동안 카드 하나를 잠그고, 3턴마다 강한 공격을 예고한 뒤 다음 턴에 실행한다. 네 공격이 성공하면 다음 턴 예측이 맞을 경우 고유 반격을 가한다.",
         "초반에는 잠긴 카드까지 포함해 겹침 수를 계산하고, 강한 공격 예고와 반격이 겹치는 턴에는 방어 수단을 아껴 활용하라.", "약점 공략"),
]


# -----------------------------------------------------------------------------
# 게임 상태 / 카드
# -----------------------------------------------------------------------------

@dataclass
class BattleFlags:
    retry: bool = False
    shield: bool = False
    boost: bool = False
    extra_hit: bool = False
    bonus_hits: int = 0
    disrupt: bool = False
    counter: bool = False
    weakness_tactic: bool = False
    defense_bonus: bool = False
    force_wrong: bool = False
    same_guess_attack: bool = False
    tactic_used: Optional[str] = None
    fate_thread: bool = False
    mirror_shield: bool = False
    mirror_counter: bool = False
    mirror_bonus: bool = False
    mirror_copy_bonus: bool = False
    items_used: List[str] = field(default_factory=list)

@dataclass
class GameState:
    inventory: List[str] = field(default_factory=list)
    tactics: List[str] = field(default_factory=list)
    encounter_guess_history: List[int] = field(default_factory=list)
    player_tactic_history: List[str] = field(default_factory=list)
    mirror_final_used: bool = False
    mirror_items_used_round: int = 0
    mirror_tactics_copied_round: int = 0
    wins: int = 0
    tactic_unlocked: Set[int] = field(default_factory=set)
    coupon_available: bool = False
    same_guess_streak: int = 0
    inventory_capacity: int = 5
    round_turn_limit: int = 0
    encounter_turn_serial: int = 0
    last_tactic_turn_serial: int = 0


def draw_cards() -> List[int]:
    return random.sample(range(1, 8), 3)


def overlap_count(player: List[int], enemy: List[int]) -> int:
    return len(set(player) & set(enemy))


def show_card_row(label: str, cards: List[Optional[int]], hidden=False):
    rendered = []
    for card in cards:
        rendered.append(" ?? " if card is None or hidden else f"[{card:02d}]")
    print(f"{label:<12}: " + "  ".join(rendered))


def show_board(player: List[int], enemy: List[int], revealed: Set[int], locked: Optional[int] = None):
    print("\n              ┌────── 상대 카드 ──────┐")
    row = [enemy[i] if i in revealed else None for i in range(3)]
    print("              " + "   ".join("[??]" if x is None else f"[{x:02d}]" for x in row))
    print("              └─────────────────────┘")
    print("              ┌────── 내 카드 ───────┐")
    labels = []
    for i, n in enumerate(player):
        suffix = "잠김" if locked == i else str(n)
        labels.append(f"[{suffix:^4}]")
    print("              " + "   ".join(labels))
    print("              └─────────────────────┘")


def inventory_menu(state: GameState):
    print("\n[보유 아이템]")
    if not state.inventory:
        print("  없음")
    else:
        for i, name in enumerate(state.inventory, 1):
            print(f"  {i}. {name} - {ITEMS[name].description}")
    print("[보유 전술 카드]")
    if not state.tactics:
        print("  없음")
    else:
        for name in state.tactics:
            print(f"  - {name}: {TACTICS[name].description}")


def gain_item(state: GameState, message="아이템을 획득했다!", boss_index: Optional[int] = None):
    # 가면·거울과 대결할 때는 예측을 빗나가게 하는 '운명의 실'이 더 자주 나온다.
    names = list(ITEMS)
    weights = []
    for name in names:
        if name == "운명의 실" and boss_index in (1, 4, 5):
            weights.append(7)
        elif name in ("기억의 렌즈", "작은 단서"):
            weights.append(2)
        else:
            weights.append(1)
    name = random.choices(names, weights=weights, k=1)[0]
    print(f"\n[{message}] {name} - {ITEMS[name].description}")
    if len(state.inventory) < state.inventory_capacity:
        state.inventory.append(name)
        print(f"가방에 보관했다. ({len(state.inventory)}/{state.inventory_capacity})")
        return
    print("가방이 가득 찼다. 교체할 아이템을 고르거나 포기할 수 있다.")
    inventory_menu(state)
    choice = ask_int("교체할 번호 (0은 포기): ", 0, len(state.inventory))
    if choice:
        old = state.inventory.pop(choice - 1)
        state.inventory.append(name)
        print(f"{old} 대신 {name}을(를) 보관했다.")
    else:
        print(f"{name}을(를) 포기했다.")


def gain_specific_item(state: GameState, name: str, message="아이템을 획득했다!"):
    """지정된 아이템을 확정 지급한다. 가방이 가득 차면 교체할 카드를 고르게 한다."""
    print(f"\n[{message}] {name} - {ITEMS[name].description}")
    if len(state.inventory) < state.inventory_capacity:
        state.inventory.append(name)
        print(f"가방에 보관했다. ({len(state.inventory)}/{state.inventory_capacity})")
        return
    print("가방이 가득 찼다. 동시 돌파를 보관하려면 교체할 아이템을 선택해 주세요.")
    inventory_menu(state)
    choice = ask_int("교체할 번호 (0은 이번 보상 포기): ", 0, len(state.inventory))
    if choice:
        old = state.inventory.pop(choice - 1)
        state.inventory.append(name)
        print(f"{old} 대신 {name}을(를) 보관했다.")
    else:
        print(f"{name} 보상을 포기했다.")


def grant_final_round_cards(state: GameState, count: int, round_no: int):
    """마지막 보스 라운드 진입 보급. 일반 아이템 카드만 지급한다."""
    print(f"\n[마지막 결전 보급] {round_no}라운드 보급으로 일반 카드 {count}장을 받는다.")
    for _ in range(count):
        gain_item(state, f"마지막 보스 {round_no}라운드 보급")


def gain_tactic(state: GameState, name: str):
    if name in state.tactics:
        print(f"전술 카드 [{name}]은 이미 보유하고 있다.")
        return
    state.tactics.append(name)
    print(f"\n<전술 카드 획득> {name}")
    print(TACTICS[name].description)
    print("이 카드는 소모되지 않는다. 어떤 전술이든 한 번 사용하면 3턴 뒤 다시 사용할 수 있다.")

# -----------------------------------------------------------------------------
# 보스 AI
# -----------------------------------------------------------------------------

def boss_guess(state: GameState, boss_index: int, actual: int,
               player_guess: Optional[int] = None, disrupt=False, copy_bonus=False) -> Tuple[int, str]:
    boss = BOSSES[boss_index]
    if boss_index == 0:
        return 1, "과장은 언제나 1을 예측한다."
    if boss_index == 1:
        if state.encounter_guess_history:
            last = state.encounter_guess_history[-1]
            return last, "가면은 네가 직전에 고른 숫자를 따라 했다."
        return 1, "가면은 네 반응을 살피며 1을 골랐다."
    if boss_index == 2:
        # 부장은 플레이어가 자주 고른 숫자의 반대쪽을 택한다.
        if state.encounter_guess_history:
            recent = state.encounter_guess_history[-3:]
            common = max(set(recent), key=recent.count)
            return (common + 1) % 4, "부장은 네가 자주 고른 숫자를 피했다."
        return 2, "부장은 규칙적으로 2를 예측했다."
    if boss_index == 3:
        # 아빠는 실제 수를 정확히 읽는 대신 2턴마다 강한 공격 예고를 갖는다.
        return actual if random.random() < 0.55 else (actual + 1) % 4, "거인은 카드의 흐름을 무겁게 읽었다."
    if boss_index == 4:
        if random.random() < 0.75:
            return actual, "엄마는 카드의 흐름을 읽어 예언했다."
        wrong = random.choice([n for n in range(4) if n != actual])
        return wrong, "엄마의 예언에 작은 빈틈이 생겼다."
    if boss_index == 5:
        # 마지막 보스는 플레이어 예측을 복제하지 않는다.
        if not disrupt and random.random() < 0.60:
            return actual, "거울은 카드의 흐름을 정확히 읽었다."
        wrong = random.choice([n for n in range(4) if n != actual])
        return wrong, "거울의 예측에 빈틈이 생겼다."
    return 1, "상대가 예측했다."


def boss_intro(boss: Boss, state: GameState):
    print("\n" + "╔" + "═" * 60 + "╗")
    print(f"║  {boss.name} - {boss.epithet}")
    print("╚" + "═" * 60 + "╝")
    print(boss.intro)
    print(f"\n\"{boss.quote}\"")
    print("상대의 말과 행동을 잘 살펴보자. 전투 중 반복되는 습관이 드러날 수 있다.")

# -----------------------------------------------------------------------------
# 아이템 / 전술 사용
# -----------------------------------------------------------------------------

def item_shop(state: GameState) -> bool:
    """아이템 카드 3장을 희생해 원하는 아이템 1장을 구매한다."""
    if len(state.inventory) < 3:
        print(f"[상점] 아이템 카드가 3장 필요하다. 현재 {len(state.inventory)}장 보유 중.")
        return False
    print("\n[아이템 상점] 구매할 아이템 카드 3장을 선택하세요.")
    inventory_menu(state)
    selected: List[int] = []
    while len(selected) < 3:
        choices = [i for i in range(1, len(state.inventory) + 1) if i not in selected]
        print(f"희생할 카드 선택 ({len(selected) + 1}/3). 남은 선택지: {choices}")
        pick = ask_int("번호: ", 1, len(state.inventory))
        if pick in selected:
            print("이미 선택한 카드다. 다른 카드를 선택하세요.")
            continue
        selected.append(pick)
    sacrificed = [state.inventory[i-1] for i in selected]
    for i in sorted(selected, reverse=True):
        state.inventory.pop(i-1)
    names = list(ITEMS)
    print("\n구매할 아이템을 선택하세요.")
    for i, name in enumerate(names, 1):
        print(f"{i}. {name} - {ITEMS[name].description}")
    choice = ask_int("구매: ", 1, len(names))
    bought = names[choice-1]
    state.inventory.append(bought)
    print("희생한 카드: " + ", ".join(sacrificed))
    print(f"[상점 구매 완료] {bought}를 획득했다.")
    return True


def use_item(state: GameState, player: List[int], enemy: List[int],
             revealed: Set[int], enemy_guess: int, flags: BattleFlags,
             locked: Optional[int] = None, boss_index: int = -1) -> Tuple[List[int], List[int], int]:
    while state.inventory or (boss_index == 0 and state.coupon_available):
        shop_option = len(state.inventory) + 1
        coupon_option = shop_option + 1 if boss_index == 0 and state.coupon_available else None
        max_option = coupon_option if coupon_option is not None else shop_option
        print("\n사용할 아이템을 선택하세요. 0은 사용 종료입니다.")
        for i, name in enumerate(state.inventory, 1):
            print(f"{i}. {name} - {ITEMS[name].description}")
        print(f"{shop_option}. [상점] 아이템 카드 3장을 희생해 원하는 아이템 1장 구매")
        if coupon_option is not None:
            print(f"{coupon_option}. [과장 전용 쿠폰] 카드 희생 없이 아이템 1장 무료 구매")
        choice = ask_int("선택: ", 0, max_option)
        if choice == 0:
            break
        if choice == shop_option:
            item_shop(state)
            continue
        if coupon_option is not None and choice == coupon_option:
            names = list(ITEMS)
            print("\n[과장 전용 쿠폰] 무료로 구매할 아이템을 선택하세요.")
            for i, item_name in enumerate(names, 1):
                print(f"{i}. {item_name} - {ITEMS[item_name].description}")
            pick = ask_int("구매: ", 1, len(names))
            bought = names[pick - 1]
            if len(state.inventory) >= state.inventory_capacity:
                inventory_menu(state)
                replace = ask_int("가방이 가득 찼다. 교체할 카드 번호 (0은 쿠폰 취소): ", 0, len(state.inventory))
                if replace == 0:
                    print("쿠폰을 사용하지 않았다.")
                    continue
                removed = state.inventory.pop(replace - 1)
                print(f"{removed} 대신 {bought}를 보관했다.")
            else:
                state.inventory.append(bought)
                print(f"[쿠폰 사용 완료] {bought}를 무료로 획득했다.")
            state.coupon_available = False
            continue
        name = state.inventory.pop(choice - 1)
        flags.items_used.append(name)
        print(f"\n[{name}] 사용!")
        if name == "기억의 렌즈":
            revealed.update(range(3))
            print("상대 카드 세 장을 모두 확인했다.")
        elif name == "운명의 실":
            actual = overlap_count(player, enemy)
            alternatives = [n for n in range(4) if n != actual]
            enemy_guess = random.choice(alternatives)
            flags.fate_thread = True
            print(f"상대의 판정용 예측을 {enemy_guess}로 뒤틀었다. 실제 겹침 수는 바뀌지 않는다.")
        elif name == "작은 단서":
            hidden = [i for i in range(3) if i not in revealed]
            count = min(2, len(hidden))
            picked = random.sample(hidden, count)
            revealed.update(picked)
            print("공개된 상대 카드:", ", ".join(f"{i+1}번={enemy[i]}" for i in picked))
        elif name == "예감의 조각":
            if enemy_guess < 0:
                print("거울은 네 예측을 확인한 뒤 숫자를 정한다. 아직 읽을 수 없다.")
            else:
                print(f"상대의 현재 예측은 {enemy_guess}개다.")
        elif name == "시간 되감기":
            flags.retry = True
            print("예측이 틀리면 한 번 더 선택할 수 있다.")
        elif name == "보호의 문장":
            flags.shield = True
            print("적의 공격 성공을 한 번 막는다.")
        elif name == "높은 숫자의 단서":
            highest = max(enemy)
            idx = enemy.index(highest)
            revealed.add(idx)
            print(f"상대 카드 {idx+1}번이 공개되었다: {highest}")
        elif name == "겹침 지우개":
            # 겹치는 카드가 여러 장이면 그중 하나를 자동으로 골라 바꾼다.
            candidates = [i for i, value in enumerate(enemy) if value in player]
            choices = [n for n in range(1, 8) if n not in enemy and n not in player]
            if candidates and choices:
                selected = random.choice(candidates)
                old_value = enemy[selected]
                new_value = random.choice(choices)
                enemy[selected] = new_value
                revealed.discard(selected)
                print(f"상대 {selected+1}번 카드의 {old_value}가 {new_value}로 바뀌었다!")
            else:
                print("카드에 변화가 일어나지 않았다.")
        elif name == "집중의 표식":
            flags.boost = True
            flags.bonus_hits += 1
            print("이번 판 예측이 맞으면 공격 진행도가 1회 추가된다. 다른 강화 효과와 중첩된다.")
        elif name == "동시 돌파":
            flags.same_guess_attack = True
            print("이번 턴에는 같은 정답을 예측해도 내 공격이 상쇄되지 않는다.")
        elif name == "시간의 조각":
            if state.round_turn_limit <= 0:
                print("현재 라운드의 턴 제한 정보가 없어 시간의 조각을 사용할 수 없다.")
                state.inventory.append(name)
                flags.items_used.remove(name)
            else:
                state.round_turn_limit += 1
                print(f"이번 라운드의 최대 턴 수가 1턴 늘어났다! (현재 최대 {state.round_turn_limit}턴)")
        print("카드 상태가 갱신되었다. 정확한 겹침 수는 예측으로 확인해야 한다.")
        print("\n[아이템 사용 직후 카드 상태]")
        show_board(player, enemy, revealed, locked)
    return player, enemy, enemy_guess


def use_tactic(state: GameState, boss_index: int, round_no: int, turn_no: int,
               player: List[int], enemy: List[int], revealed: Set[int],
               used_this_round: Dict[str, int], flags: BattleFlags) -> bool:
    # 전술 종류와 관계없이 공통 재사용 대기시간을 적용한다.
    # 한 번 사용하면 두 턴을 쉬고, 세 번째 턴부터 다시 사용할 수 있다.
    last_tactic_turn = state.last_tactic_turn_serial
    if last_tactic_turn and state.encounter_turn_serial - last_tactic_turn < 3:
        wait = 3 - (state.encounter_turn_serial - last_tactic_turn)
        print(f"\n[전술 재사용 대기] 전술카드는 3턴에 한 번 사용할 수 있다. {wait}턴 뒤 다시 사용할 수 있다.")
        return False
    available = list(state.tactics)
    if not available:
        return False
    print("\n[전술 카드] 이번 턴에 사용할 카드를 고를 수 있다.")
    for i, name in enumerate(available, 1):
        print(f"{i}. {name} - {TACTICS[name].description}")
    print("0. 사용하지 않기")
    choice = ask_int("선택: ", 0, len(available))
    if choice == 0:
        return False
    name = available[choice - 1]
    state.last_tactic_turn_serial = state.encounter_turn_serial
    flags.tactic_used = name
    state.player_tactic_history.append(name)
    print(f"\n<전술 발동: {name}>")
    if name == "정밀 분석":
        revealed.update(range(3))
        flags.boost = True
        flags.bonus_hits += 1
        print("상대 카드 세 장을 모두 간파했다! 이번 턴 정답 공격 진행도가 +1 강화된다. 다른 강화 효과와 중첩된다.")
    elif name == "패턴 차단":
        flags.disrupt = True
        flags.force_wrong = True
        flags.boost = True
        flags.bonus_hits += 1
        print("상대의 반복 패턴을 끊었다! 예측 복제를 봉쇄하고, 정답 공격의 진행도를 +1 추가한다.")
    elif name == "방어 태세":
        flags.shield = True
        flags.defense_bonus = True
        print("완전 방어 태세! 이번 턴 적의 공격을 막고, 막아내면 공격 진행도 +1.")
    elif name == "허위 정보":
        flags.disrupt = True
        flags.force_wrong = True
        flags.shield = True
        flags.boost = True
        flags.bonus_hits += 1
        print("허위 정보가 퍼졌다! 특수 예측을 무력화하고, 오답을 유도하며 적의 공격을 막는다. 정답 공격은 +1 강화된다.")
    elif name == "역이용":
        flags.shield = True
        flags.counter = True
        print("적의 공격을 흡수해 되돌릴 준비를 마쳤다. 방어 성공 시 공격 진행도 +2!")
    elif name == "약점 공략":
        flags.weakness_tactic = True
        print(f"약점 조건: {BOSSES[boss_index].weakness}")
        print("조건을 만족하면 공격 진행도 +2를 얻는다.")
    return True

# -----------------------------------------------------------------------------
# 한 턴 진행
# -----------------------------------------------------------------------------

def enemy_card_lock(boss_index: int, turn_no: int, round_no: int) -> Optional[int]:
    if boss_index == 2 and turn_no >= 2:
        return (turn_no - 2) % 3
    if boss_index == 5 and 1 <= turn_no <= 4:
        return (turn_no - 1) % 3
    return None


def enemy_special_state(boss_index: int, turn_no: int, previous_player_hit: bool = False,
                        turn_limit: int = 15) -> Tuple[bool, str]:
    if boss_index == 3:
        if turn_no % 2 == 0:
            return True, "거인이 다음 턴에 강한 공격을 예고한다!"
        if turn_no % 2 == 1 and turn_no > 1:
            return False, "거인의 예고된 공격이 지금 들어온다!"
    if boss_index == 5:
        # 마지막 턴에는 다음 턴이 없으므로 강한 공격을 예고하지 않는다.
        if turn_no % 3 == 0 and turn_no < turn_limit:
            return True, "거울 속 자신이 다음 턴에 강한 공격을 예고한다!"
        if turn_no > 3 and turn_no % 3 == 1:
            return False, "거울 속 자신의 예고된 강한 공격이 지금 들어온다!"
        if previous_player_hit:
            return True, "거울 속 자신이 네 직전 공격에 대한 반격을 준비하고 있다!"
    if boss_index == 1 and turn_no > 1 and previous_player_hit:
        return True, "가면이 네 직전 공격을 기억했다. 이번 턴에는 그 공격을 되받아치려 한다."
    return False, ""


def ask_player_guess(state: GameState, boss_index: int) -> int:
    """현재 보스의 공략 힌트. 아이템 카드 3장을 소모해야 한다."""
    boss = BOSSES[boss_index]
    while True:
        raw = input("겹치는 숫자는 몇 개일까? (0~3, 힌트): ").strip()
        if raw.lower() in ("힌트", "hint"):
            if len(state.inventory) < 3:
                print(f"[힌트 잠김] 아이템 카드가 3장 필요하다. 현재 {len(state.inventory)}장 보유 중.")
                continue
            paid = random.sample(state.inventory, 3)
            for card in paid:
                state.inventory.remove(card)
            print("\n[공략 힌트 해금] 아이템 카드 3장을 바쳤다.")
            print("바친 카드: " + ", ".join(paid))
            print(f"[{boss.name} 공략법]")
            print(boss.mechanic)
            print("핵심 공략: " + boss.weakness)
            print("이 힌트는 현재 보스의 정보만 알려 준다. 다른 보스의 공략은 공개하지 않는다.")
            continue
        try:
            value = int(raw)
            if 0 <= value <= 3:
                return value
        except ValueError:
            pass
        print("0~3 중 하나를 입력하거나, 아이템 카드 3장으로 '힌트'를 확인하세요.")


def duel(state: GameState, boss_index: int, round_no: int, turn_no: int,
         player_hits: int, enemy_hits: int, player_required: int, enemy_required: int,
         used_tactics: Dict[str, int], previous_player_hit: bool) -> Tuple[str, int, int, bool]:
    boss = BOSSES[boss_index]
    player = draw_cards()
    enemy = draw_cards()
    revealed: Set[int] = set()
    locked = enemy_card_lock(boss_index, turn_no, round_no)
    flags = BattleFlags()
    actual_start = overlap_count(player, enemy)

    print("\n" + "═" * 64)
    print(f"{boss.name} | ROUND {round_no}/3 | TURN {turn_no}")
    print(f"공격 진행도  나 {player_hits}/{player_required}  |  상대 {enemy_hits}/{enemy_required}")
    show_board(player, enemy, revealed, locked)
    if locked is not None:
        print(f"[카드 통제] 내 {locked+1}번 카드가 이번 턴 잠겼다. 숫자 계산에는 포함된다.")

    special, special_text = enemy_special_state(boss_index, turn_no, previous_player_hit, state.round_turn_limit)
    if special_text:
        print("[기믹] " + special_text)

    # 엄마의 예언은 카드 조작 전에 공개된다. 플레이어는 이후 아이템으로 예언을 바꿀 수 있다.
    announced_prophecy = None
    if boss_index == 4:
        # 예언은 강력하지만 완벽하지 않다. 카드 조작으로도 예언을 무너뜨릴 수 있다.
        announced_prophecy = actual_start
        if random.random() >= 0.88:
            announced_prophecy = random.choice([n for n in range(4) if n != actual_start])
        print(f"[예언] 엄마: 이번 겹침 수는 {announced_prophecy}개야...")

    # 거인의 확정 공격 턴에는 예측하지 않고 강한 공격만 실행한다.
    dad_guaranteed_turn = boss_index == 3 and turn_no > 1 and turn_no % 2 == 1
    mirror_strong_turn = boss_index == 5 and turn_no > 3 and turn_no % 3 == 1
    if dad_guaranteed_turn:
        enemy_guess, guess_note = -1, "거인은 예측하지 않고 예고한 강한 공격을 실행한다."
    elif mirror_strong_turn:
        enemy_guess, guess_note = -1, "거울 속 자신은 예측하지 않고 예고한 강한 공격을 실행한다."
    else:
        # 보스의 1차 예측. 거울은 플레이어가 숫자를 고른 뒤 결정한다.
        enemy_guess, guess_note = boss_guess(state, boss_index, actual_start,
                                             disrupt=False if flags.disrupt else False)
    if boss_index == 5:
        enemy_guess = -1
    elif boss_index == 4:
        enemy_guess = announced_prophecy

    player, enemy, enemy_guess = use_item(state, player, enemy, revealed, enemy_guess, flags, locked, boss_index)
    use_tactic(state, boss_index, round_no, turn_no, player, enemy, revealed, used_tactics, flags)

    actual = overlap_count(player, enemy)
    show_board(player, enemy, revealed, locked)
    print("상대 카드의 공개된 숫자는 그대로 표시된다. 나머지는 아직 비공개다.")
    guess = ask_player_guess(state, boss_index)

    if flags.retry and guess != actual:
        print("시간이 되감겼다. 한 번 더 예측할 수 있다.")
        guess = ask_player_guess(state, boss_index)

    # 한 턴에 최종 확정된 예측만 기록한다. 재시도 전의 오답은 연속 예측 횟수에 포함하지 않는다.
    if state.encounter_guess_history and state.encounter_guess_history[-1] == guess:
        state.same_guess_streak += 1
    else:
        state.same_guess_streak = 1
    state.encounter_guess_history.append(guess)
    if state.same_guess_streak == 3:
        print("\n[연속 예측 보상] 같은 숫자를 3턴 연속 예측했다! 동시 돌파 카드 1장을 획득한다.")
        gain_specific_item(state, "동시 돌파", "연속 예측 보상")

    # 거울은 플레이어가 고른 예측을 확인한 뒤 같은 예측을 복제할 수 있다.
    if boss_index == 5 and not mirror_strong_turn:
        enemy_guess, guess_note = boss_guess(state, boss_index, actual, guess, flags.disrupt)
    elif flags.disrupt and boss_index in (1, 2, 3, 4) and not dad_guaranteed_turn:
        # 허위 정보는 보스의 특수 예측을 방해한다. 기본 고정 예측인 과장에게는 적용하지 않는다.
        enemy_guess = (enemy_guess + 1) % 4
        guess_note = "허위 정보가 보스의 예측을 한 칸 비틀었다."
    elif boss_index == 4 and actual != announced_prophecy:
        # 예언이 무너지면 엄마의 예측은 이전 예언에 고정되어 빗나간다.
        enemy_guess = announced_prophecy

    if flags.force_wrong and not dad_guaranteed_turn and not mirror_strong_turn:
        enemy_guess = random.choice([n for n in range(4) if n != actual])
        print("[허위 정보] 보스의 예측이 정답에서 벗어났다!")

    if flags.fate_thread and not dad_guaranteed_turn and not mirror_strong_turn and enemy_guess == actual:
        # 이후 카드 조작으로 겹침 수가 달라졌더라도 운명의 실 효과를 보장한다.
        enemy_guess = (actual + 1) % 4
        print("[운명의 실] 최종 판정에서도 상대의 예측이 빗나가도록 고정했다.")

    if dad_guaranteed_turn or mirror_strong_turn:
        print("\n상대의 예측: 없음 (확정 강한 공격)")
    else:
        print(f"\n상대의 예측: {enemy_guess}개")
    if guess_note:
        print("[상대 행동] " + guess_note)
    print(f"나의 예측: {guess}개")
    player_correct = guess == actual
    enemy_correct = False if (dad_guaranteed_turn or mirror_strong_turn) else enemy_guess == actual

    if flags.weakness_tactic:
        if boss_index == 0:
            weakness_met = actual != 1
        elif boss_index == 1:
            weakness_met = not previous_player_hit
        elif boss_index == 2:
            weakness_met = locked is not None
        elif boss_index == 3:
            weakness_met = turn_no > 1 and turn_no % 2 == 1
        elif boss_index == 4:
            weakness_met = actual != announced_prophecy
        else:
            weakness_met = len(state.encounter_guess_history) < 2 or guess != state.encounter_guess_history[-2]
        if weakness_met:
            flags.boost = True
            flags.extra_hit = True
            flags.bonus_hits += 2
            print("[약점 공략 성공] 보스의 약점을 찔렀다. 공격 진행도 +2!")
        else:
            print("[약점 공략 실패] 이번 턴에는 보스의 약점 조건을 만족하지 못했다.")

    player_attack = False
    enemy_attack = False
    same = guess == enemy_guess

    if boss_index == 5:
        # 마지막 보스는 일반 예측 규칙을 따르며, 직전 턴 플레이어 공격 성공 시 고유 반격을 시도한다.
        if player_correct and not enemy_correct:
            player_attack = True
        elif enemy_correct and not player_correct:
            enemy_attack = True
        elif player_correct and enemy_correct:
            print("두 예측이 모두 정답이다. 기본 규칙에 따라 공격은 서로 취소된다.")
        if previous_player_hit and not mirror_strong_turn:
            if flags.shield or flags.disrupt:
                enemy_attack = False
                print("[거울의 반격 차단] 방어 또는 교란으로 반격을 막았다.")
            elif enemy_correct:
                enemy_attack = True
                print("[거울의 고유 반격] 직전 공격을 받아쳤다!")
            else:
                enemy_attack = False
                print("[거울의 반격 실패] 예측이 빗나가 반격하지 못했다.")
        if mirror_strong_turn:
            enemy_attack = True
    else:
        if player_correct and not enemy_correct:
            player_attack = True
        elif enemy_correct and not player_correct:
            enemy_attack = True
        elif player_correct and enemy_correct:
            if flags.same_guess_attack and same:
                player_attack = True
                print("[동시 돌파] 같은 정답 예측이 상쇄되지 않았다. 내 공격 성공!")
            else:
                print("두 예측이 모두 정답이다. 기본 규칙에 따라 공격은 서로 취소된다.")

    # 가면은 직전 턴의 플레이어 예측을 복제한다.
    # 복제한 예측이 정답이고 현재 플레이어 예측과도 같으면, 동률 취소 대신 가면이 공격한다.
    if (boss_index == 1 and same and enemy_correct
            and not (flags.shield or flags.disrupt)
            and not (flags.same_guess_attack and player_correct)):
        # 동시 돌파가 발동한 경우에는 가면의 복제 능력보다 우선한다.
        # 따라서 플레이어의 공격을 다시 취소하거나 가면의 공격으로 바꾸지 않는다.
        player_attack = False
        enemy_attack = True
        print("[가면의 복제] 네가 전에 고른 예측을 따라 했고 정답이었다. 같은 예측이어도 가면의 공격이 성공한다!")
    # 직전 턴 플레이어 공격 성공에 대한 별도 반격 기믹
    if boss_index == 1 and previous_player_hit and not (same and enemy_correct):
        if flags.shield or flags.disrupt:
            enemy_attack = False
            print("[반격 차단] 방어 또는 패턴 교란으로 가면의 되받아치기를 막았다.")
        elif enemy_correct:
            enemy_attack = True
            if flags.tactic_used == "약점 공략":
                print("[강화 반격] 가면이 네 공격 전술을 읽고 강하게 되받아쳤다!")
            else:
                print("[가면의 반격] 직전 턴 네가 성공시킨 공격에 대응했다. 이번 예측도 맞아 반격이 성공한다!")
        else:
            enemy_attack = False
            print("[반격 실패] 가면이 되받아치려 했지만 이번 예측이 빗나갔다!")

    # 아빠: 예고 턴 다음 턴에는 확정 공격. 방어/교란으로 대응 가능.
    # 확정 공격을 미리 차단한 경우에도 방어 성공 보상을 별도로 처리한다.
    defense_success = False
    if dad_guaranteed_turn:
        # 역이용은 공격을 먼저 "없애는" 방어가 아니라, 들어온 공격을
        # 아래의 공통 반격 처리에서 차단하고 +2를 돌려받아야 한다.
        # 따라서 counter가 있으면 enemy_attack=True를 유지한다.
        if flags.counter:
            enemy_attack = True
            print("[거인의 확정타] 역이용이 거인의 강한 공격을 되돌릴 준비를 했다.")
        elif flags.shield or flags.disrupt:
            enemy_attack = False
            defense_success = bool(flags.shield and flags.defense_bonus)
            print("[강한 공격 방어] 준비한 대응으로 거인의 확정 공격을 막았다.")
        else:
            enemy_attack = True
            print("[거인의 확정타] 예측 없이 강한 공격이 들어왔다!")
        gain_item(state, "거인의 확정타 보급", boss_index)

    # 마지막 보스의 예고된 강한 공격은 방어 수단으로 막을 수 있다.
    if mirror_strong_turn:
        if flags.counter:
            enemy_attack = True
            print("[거울의 강한 공격] 역이용이 공격을 되돌릴 준비를 했다.")
        elif flags.shield or flags.disrupt:
            enemy_attack = False
            defense_success = bool(flags.shield and flags.defense_bonus)
            print("[거울의 강한 공격 방어] 준비한 대응으로 강한 공격을 막았다.")
        else:
            enemy_attack = True
            print("[거울의 강한 공격] 예고된 강한 공격이 들어왔다!")

    # 부장 카드 잠금은 계산에는 포함되지만 전술 사용에 제약이 있다는 시각적 압박만 준다.
    # 잠긴 카드 자체를 버리거나 겹침 계산에서 제외하지 않는다.

    if player_attack:
        # 모든 강화 효과는 bonus_hits에 누적한다.
        # boost/extra_hit은 발동 여부 표시용이며, 수치 계산을 덮어쓰지 않는다.
        gained = 1 + flags.bonus_hits
        player_hits += gained
        print(f"\n★ 내 공격 성공! +{gained}")
    elif player_correct and boss_index != 5:
        print("내 예측은 맞았지만 상대의 판정도 성립해 공격 기회가 상쇄되었다.")
    else:
        print("내 공격은 성공하지 못했다.")

    if flags.counter and enemy_attack:
        # 역이용은 실제로 들어오는 적의 공격을 막았을 때만 힘을 되돌린다.
        enemy_attack = False
        player_hits += 2
        print("[역이용] 적의 공격을 실제로 차단하고 되돌렸다! 내 공격 진행도 +2!")
    elif flags.counter and not enemy_attack:
        print("[역이용] 되돌릴 적의 공격이 들어오지 않았다. 공격 진행도는 증가하지 않았다.")
    elif defense_success:
        player_hits += 1
        print("[방어 성공] 방어의 반동으로 내 공격 진행도 +1!")
    elif enemy_attack:
        if flags.shield:
            print("[방어] 아이템 또는 전술이 적의 공격을 막았다.")
            if flags.defense_bonus:
                player_hits += 1
                print("[방어 성공] 방어의 반동으로 내 공격 진행도 +1!")
        else:
            gained_enemy = 2 if (boss_index == 5 and flags.mirror_bonus) else 1
            if boss_index == 1 and previous_player_hit and flags.tactic_used == "약점 공략":
                gained_enemy = 2
            enemy_hits += gained_enemy
            print(f"상대의 공격 성공! 적의 공격 진행도 +{gained_enemy}")

    # 과장의 경우 양쪽 정답이면 양쪽 모두 공격 성공 가능. 일반적으로는 서로 다른 규칙.
    if boss_index == 0 and player_attack and enemy_attack:
        print("과장도 1을 맞혔다. 서로 공격이 동시에 성공했다!")

    print("\n[카드 공개]")
    show_card_row("나의 카드", player)
    show_card_row("상대 카드", enemy)
    print(f"실제 겹침 수: {actual}개")
    print(f"공격 진행도  나 {player_hits}/{player_required}  |  상대 {enemy_hits}/{enemy_required}")

    if same:
        gain_item(state, "같은 예측 보상", boss_index)
        if random.random() < 0.60:
            print("[보너스 카드] 60% 확률 보너스 획득에 성공했다!")
            gain_item(state, "같은 예측 보너스", boss_index)
        else:
            print("[보너스 카드] 추가 보상은 나오지 않았다.")
    result = "continue"
    if player_hits >= player_required:
        result = "win"
        print(f"\n[{boss.name}]을(를) 이겼다!")
    elif enemy_hits >= enemy_required:
        result = "lose"
        print(f"\n[{boss.name}]의 공격을 버티지 못했다.")

    return result, player_hits, enemy_hits, player_attack

# -----------------------------------------------------------------------------
# 보스전 / 전체 진행
# -----------------------------------------------------------------------------

def requirements(state: GameState, boss_index: int, round_no: int) -> Tuple[int, int]:
    # 보스가 뒤로 갈수록 플레이어가 더 많은 공격을 성공시켜야 하고,
    # 상대의 승리 조건은 조금씩 낮아진다. 라운드가 올라가면 전투도 길어진다.
    player_targets = (2, 3, 4, 5, 6, 7)
    enemy_targets = (4, 4, 4, 3, 3, 3)
    player_required = player_targets[boss_index] + (round_no - 1)
    if boss_index == 3:
        player_required = 5
    enemy_required = enemy_targets[boss_index] + (1 if round_no == 3 and boss_index < 3 else 0)
    return player_required, enemy_required


def turn_limit_for_boss(boss_index: int) -> int:
    """보스별 한 라운드 최대 턴 수."""
    return (8, 8, 8, 10, 10, 15)[boss_index]


def fight_boss(state: GameState, boss_index: int) -> bool:
    """보스전 성공이면 True, 3라운드 소진으로 실패하면 False를 반환한다."""
    boss = BOSSES[boss_index]
    boss_intro(boss, state)
    max_turns_per_round = turn_limit_for_boss(boss_index)
    print(f"\n[라운드 진행 규칙] 한 라운드는 최대 {max_turns_per_round}턴까지 진행한다.")
    print("시간의 조각을 사용하면 현재 라운드의 제한이 1턴 늘어난다.")
    print(f"{max_turns_per_round}턴 안에 승패가 결정되지 않으면 무승부로 처리하고 다음 라운드로 넘어간다.")
    if boss_index == 0:
        state.coupon_available = True
        print("\n[과장 전용 쿠폰] 과장과 싸우는 동안에만 무료 아이템 구매권을 한 번 사용할 수 있다.")
    used_tactics: Dict[str, int] = {}
    state.encounter_guess_history.clear()
    state.same_guess_streak = 0
    state.encounter_turn_serial = 0
    state.last_tactic_turn_serial = 0
    if boss_index == 5:
        state.mirror_final_used = False
    round_no = 1
    while True:
        player_required, enemy_required = requirements(state, boss_index, round_no)
        if boss_index == 5:
            # 마지막 보스 전용 난이도: 라운드별 공격 목표와 플레이어 생존 한도
            player_required = (7, 7, 8)[round_no - 1]
            enemy_required = (3, 3, 2)[round_no - 1]
            state.inventory_capacity = 10 if round_no == 3 else 8
            grant_final_round_cards(state, (3, 3, 4)[round_no - 1], round_no)
        player_hits = 0
        enemy_hits = 0
        turn_no = 0
        # 시간의 조각 효과는 라운드마다 초기화된다.
        state.round_turn_limit = max_turns_per_round
        previous_player_hit = False
        used_tactics.clear()
        state.mirror_items_used_round = 0
        state.mirror_tactics_copied_round = 0
        print(f"\nROUND {round_no}/3 시작")
        objective_text = [
            "빠르게 정답을 찾아 과장의 고집을 꺾어라.",
            "가면의 반격을 피하면서 먼저 공격을 누적하라.",
            "잠기는 카드까지 계산해 제한된 선택 속에서 버텨라.",
            "강한 공격 예고를 읽고 방어와 공격의 균형을 잡아라.",
            "예언을 무너뜨리고 긴 전투에서 아이템을 아껴라.",
            "초반 카드 잠금과 강한 공격 예고에 대응하고, 반격 기회를 노려라.",
        ]
        print(f"승리 조건: 내 공격 {player_required}회 성공")
        print(f"패배 조건: 상대 공격 {enemy_required}회 성공")
        print("특수 목표: " + objective_text[boss_index])
        if boss_index == 5 and round_no < 3:
            print("\n[선택]")
            print("1. 계속 싸운다")
            print("2. 자포자기 - 이번 라운드를 포기하고 다음 라운드로 넘어간다.")
            give_up = ask_int("선택: ", 1, 2)
            if give_up == 2:
                round_no += 1
                print(f"\n[자포자기] 현재 라운드를 포기하고 {round_no}라운드로 넘어간다.")
                print("다음 라운드의 보급과 규칙이 적용된다.")
                pause()
                continue
        pause()
        while player_hits < player_required and enemy_hits < enemy_required and turn_no < state.round_turn_limit:
            turn_no += 1
            state.encounter_turn_serial += 1
            result, player_hits, enemy_hits, player_attack = duel(
                state, boss_index, round_no, turn_no, player_hits, enemy_hits,
                player_required, enemy_required, used_tactics, previous_player_hit
            )
            previous_player_hit = player_attack
            # 플레이어가 해당 보스전에서 절반가량 피해를 입으면 그 보스의 전술을 해금한다.
            damage_threshold = max(1, (enemy_required + 1) // 2)
            if (boss_index == 0 and enemy_hits >= damage_threshold
                    and boss_index not in state.tactic_unlocked):
                state.tactic_unlocked.add(boss_index)
                print("\n[위기 돌파] 피해가 누적되어 정밀 분석 전술의 사용법을 깨달았다!")
                gain_tactic(state, "정밀 분석")
            pause()
            if result == "win":
                break
            if result == "lose":
                break
        if player_hits >= player_required:
            state.wins += 1
            print(f"\n{boss.name}을(를) 쓰러뜨렸다!")
            print("보상으로 아이템 카드 두 장을 얻는다!")
            gain_item(state, "보스 격파 보상 1/2", boss_index)
            gain_item(state, "보스 격파 보상 2/2", boss_index)
            inventory_menu(state)
            state.coupon_available = False
            pause()
            return True
        if enemy_hits >= enemy_required:
            if round_no < 3:
                if round_no == 1 and boss_index != 0:
                    print(f"\n[전술 보급] 1라운드가 끝났다. {boss.reward_tactic} 전술 카드를 획득했다.")
                    gain_tactic(state, boss.reward_tactic)
                round_no += 1
                print(f"\nROUND {round_no - 1} 패배. 다음 라운드로 넘어간다.")
                print("아이템과 획득한 전술 카드는 유지된다. 공격 진행도는 초기화된다.")
            else:
                print("\n3라운드 모두 패배했다. 이번 보스전은 실패했다.")
                print("보유 아이템과 전술 카드는 유지된다.")
                gain_item(state, "재도전 보상", boss_index)
                state.coupon_available = False
                pause()
                return False
            pause()
        elif turn_no >= state.round_turn_limit:
            print(f"\n{state.round_turn_limit}턴 동안 승부가 나지 않아 이번 라운드는 무승부가 되었다.")
            print("이번 라운드의 공격 진행도는 초기화되고, 다음 라운드로 넘어간다.")
            print("아이템과 전술 카드는 유지된다.")
            gain_item(state, "교착 상태 재정비 보상", boss_index)
            if round_no < 3:
                if round_no == 1 and boss_index != 0:
                    print(f"[전술 보급] 1라운드가 끝났다. {boss.reward_tactic} 전술 카드를 획득했다.")
                    gain_tactic(state, boss.reward_tactic)
                round_no += 1
                pause()
            else:
                print("3라운드에서도 승부가 나지 않았다. 이번 보스전은 실패로 처리한다.")
                state.coupon_available = False
                pause()
                return False


def ending(state: GameState):
    clear_screen()
    line("═")
    print("모든 대결이 끝났다.")
    print("거울은 더 이상 너를 따라 하지 않는다.")
    print("그 안에는 패배와 승리, 수많은 선택을 지나온 네 모습이 서 있다.")
    print("\n당신은 과거를 지우지 않았다.")
    print("다만 과거가 다음 선택까지 대신하게 두지 않았다.")
    line("═")
    print(f"격파한 상대: {state.wins}/6")
    print("LIFE - THE END")


def choose_starting_tactic(state: GameState):
    """실전 시작 시 전술 카드 한 장을 직접 선택한다."""
    print("\n[초기 전술 선택]")
    print("난이도 완화를 위해 시작 전술 카드 한 장을 선택할 수 있다.")
    names = list(TACTICS)
    for i, name in enumerate(names, 1):
        print(f"{i}. {name} - {TACTICS[name].description}")
    choice = ask_int("시작 전술 선택: ", 1, len(names))
    gain_tactic(state, names[choice - 1])


def main():
    """정식 전체 게임 진행: 과장부터 거울까지 순서대로 도전한다."""
    state = GameState()
    title_screen()
    print("\n게임 시작 아이템을 하나 받는다.")
    gain_item(state, "시작 보상")
    choose_starting_tactic(state)
    inventory_menu(state)
    pause()

    # 정식 진행에서는 테스트용 보스 선택 메뉴 없이 순서대로 진행한다.
    # 보스전 3라운드 소진 시 직전 보스부터 다시 통과해야 다음 보스로 진행할 수 있다.
    boss_index = 0
    while boss_index < len(BOSSES):
        cleared = fight_boss(state, boss_index)
        if cleared:
            boss_index += 1
        else:
            previous_boss_index = max(0, boss_index - 1)
            if boss_index == 0:
                print("\n첫 보스에서 실패했다. 과장에게 다시 도전한다.")
            else:
                state.wins = max(0, state.wins - 1)
                print(f"\n[체크포인트 후퇴] {BOSSES[boss_index].name}에게 패배했다.")
                print(f"{BOSSES[previous_boss_index].name} 단계부터 다시 통과해야 한다.")
            boss_index = previous_boss_index
            pause()

    ending(state)
    input("\n[Enter] 종료")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n게임을 종료합니다.")
        sys.exit(0)
