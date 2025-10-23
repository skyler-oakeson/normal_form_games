from typing import override
from functools import reduce
from dataclasses import dataclass
from typing import Callable
from enum import Enum
import random
import sys

def main():
    nfg = read_game('prog4A.txt')
    print("--------- prog4A.txt ----------")
    print(nfg)
    print("strongly dominated", find_strongly_dominated(nfg))
    print("weakly dominated", find_weakly_dominated(nfg))
    print("pure nash", find_pure_nash_equilibria(nfg))
    print("pareto optimal", find_pareto_optimal(nfg))
    print("minimax", find_minimax(nfg))
    print("maximin", find_maximin(nfg))

    print("--------- repeated_play ----------")
    split = read_game('split_steal.txt')
    print(split)
    repeated_play(split, 12, tit_for_tat, jester)


Rewards = tuple[int, int]
Moves = tuple[str, str]

class PlayerType(Enum):
    ROW = "Row Player"
    COL = "Column Player"

"""
This program is in a functional style. I treat the NormalFormGame as immutable. 
"""
@dataclass
class NormalFormGame:
    def __init__(self, rows: list[str], cols: list[str], rewards: list[Rewards]):
        if len(rewards) % len(rows):
            raise ValueError(f"Length of rows is incompatible with number of rewards.")
        if len(rewards) % len(cols):
            raise ValueError(f"Length of cols is incompatible with number of rewards.")

        # I'm pretty proud of this bit. 
        # This is enumerating all the possible rows and columns 
        # starting from the top left down to the bottom right using 
        # only math and list comprehension
        self.game: dict[Moves, Rewards] = {(rows[(i // len(cols)) % len(rows)], cols[i % len(cols)]): reward for i, reward in enumerate(rewards)}

        # this is for displaying the rows and columns in the correct order
        self.__rows = rows
        self.__cols = cols

        self.rows: set[str] = set(rows)
        self.cols: set[str] = set(cols)


    @override
    def __repr__(self) -> str:
        game_board = " "
        for i, col in enumerate(self.__cols):
            game_board += f"{col}" + " " * 5

        game_board += f"\n" 
        for row in self.__rows:
            game_board += row
            for col in self.__cols:
                game_board += self.game[(row, col)].__str__();
            game_board += f"\n" 
        return game_board


def filter_for_rows(nfg: NormalFormGame, strats: set[str]) -> set[str]:
    return set([strat for strat in strats if strat in nfg.rows])


def filter_for_cols(nfg: NormalFormGame, strats: set[str]) -> set[str]:
    return set([strat for strat in strats if strat in nfg.cols])


def optimal_res_to(nfg: NormalFormGame, strat: str) -> set[str]:
    """
    returns the optimal moves to make in response to any other move
    """
    assert(strat in nfg.rows or strat in nfg.cols)

    if strat in nfg.rows:
        strats = [(col, nfg.game[(strat, col)][1]) for col in nfg.cols]
    else:
        strats = [(row, nfg.game[(row, strat)][0]) for row in nfg.rows]

    max_points = max(score for _, score in strats)
    best_res = set([strat for strat, _ in filter(lambda x: x[1] == max_points, strats)])
    return best_res


def optimal_res_while_ignoring(nfg: NormalFormGame, ignored: set[str], strat: str) -> set[str]:
    """
    returns the optimal moves to make in response to any other move
    """
    assert(strat in nfg.rows or strat in nfg.cols)
    if strat not in nfg.rows and strat not in nfg.cols:
        return set()

    if strat in nfg.rows:
        strats = [(col, nfg.game[(strat, col)][1]) for col in nfg.cols if col not in ignored]
    else:
        strats = [(row, nfg.game[(row, strat)][0]) for row in nfg.rows if row not in ignored]

    max_points = max(score for _, score in strats)
    best_res = set([strat for strat, _ in filter(lambda x: x[1] == max_points, strats)])
    return best_res


def greatest_response_util(nfg: NormalFormGame, strat: str) -> int:
    assert(strat in nfg.rows or strat in nfg.cols)
    if strat in nfg.rows:
        strats = [(strat, nfg.game[(strat, col)][1]) for col in nfg.cols]
    else:
        strats = [(strat, nfg.game[(row, strat)][0]) for row in nfg.rows]

    max_util = max(score for _, score in strats)
    return max_util


def greatest_res_util_while_ignoring(nfg: NormalFormGame, ignored: set[str], strat: str) -> int:
    assert(strat in nfg.rows or strat in nfg.cols)
    if strat in nfg.rows:
        strats = [(strat, nfg.game[(strat, col)][1]) for col in nfg.cols if col not in ignored]
    else:
        strats = [(strat, nfg.game[(row, strat)][0]) for row in nfg.rows if row not in ignored]

    max_util = max(score for _, score in strats)
    return max_util


def worst_res_to(nfg: NormalFormGame, strat: str) -> set[tuple[str, int]]:
    assert(strat in nfg.rows or strat in nfg.cols)

    if strat in nfg.rows:
        strats = [(col, nfg.game[(strat, col)][1]) for col in nfg.cols]
    else:
        strats = [(row, nfg.game[(row, strat)][0]) for row in nfg.rows]

    min_points = min(score for _, score in strats)
    worst_res = set([(strat, min_points) for strat, _ in filter(lambda x: x[1] == min_points, strats)])
    return worst_res


def least_potential_util(nfg: NormalFormGame, strat: str) -> int:
    assert(strat in nfg.rows or strat in nfg.cols)

    if strat in nfg.rows:
        strats = [(col, nfg.game[(strat, col)][0]) for col in nfg.cols]
    else:
        strats = [(row, nfg.game[(row, strat)][1]) for row in nfg.rows]

    min_points = min(score for _, score in strats)
    return min_points


def total_util_possible(nfg: NormalFormGame, strat: str) -> int:
    assert(strat in nfg.rows or strat in nfg.cols)

    if strat in nfg.rows:
        utils = [nfg.game[(strat, col)][1] for col in nfg.cols]
    else:
        utils = [nfg.game[(row, strat)][0] for row in nfg.rows]

    total_util = sum(utils)
    return total_util


def is_pure_nash_equilibria(nfg:NormalFormGame, moves: Moves) -> bool:
    row_move, col_move = moves
    optimal_col_res = optimal_res_to(nfg, row_move)
    optimal_row_res = optimal_res_to(nfg, col_move)
    return row_move in optimal_row_res and col_move in optimal_col_res


def find_pure_nash_equilibria(nfg: NormalFormGame) -> set[Moves]:
    nash_equilibria: set[Moves] = set()

    for row_move in nfg.rows:
        for col_move in nfg.cols:
            moves = (row_move, col_move)
            if is_pure_nash_equilibria(nfg, moves):
                nash_equilibria.add(moves)

    return nash_equilibria


def is_pareto_optimal(nfg: NormalFormGame, moves: Moves) -> bool:
    row, col = moves
    row_reward, col_reward = nfg.game[moves]

    if row_reward > col_reward:
        for row_proposed in nfg.rows:
            row_proposition, col_proposition = nfg.game[(row_proposed, col)] 
            if row_proposition >= row_reward and col_proposition > col_reward:
                return False
    else:
        for col_proposed in nfg.cols:
            row_proposition, col_proposition = nfg.game[(row, col_proposed)] 
            if col_proposition >= col_reward and row_proposition > row_reward:
                return False

    return True


def find_pareto_optimal(nfg: NormalFormGame) -> set[Moves]:
    pareto_optimal: set[Moves] = set()

    for moves in nfg.game.keys():
        if is_pareto_optimal(nfg, moves):
            pareto_optimal.add(moves)

    return pareto_optimal


def find_strongly_dominated(nfg: NormalFormGame) -> set[str]:
    all_strats = nfg.rows.union(nfg.cols)
    strongly_dominated = all_strats.copy()

    for strat in all_strats:
        if optimal := optimal_res_to(nfg, strat):
            strongly_dominated.difference_update(optimal)

    return strongly_dominated


def find_minimax(nfg: NormalFormGame) -> set[str]:
    minimax: set[str] = set()
    row_regrets: dict[str, int] = { row: -sys.maxsize + 1 for row in nfg.rows }
    for col in nfg.cols:
        max_util = greatest_response_util(nfg, col)
        for row in nfg.rows:
            row_reward, _ = nfg.game[(row, col)]
            regret = max_util - row_reward
            row_regrets[row] = regret if row_regrets[row] < regret else row_regrets[row]


    col_regrets: dict[str, int] = { col: -sys.maxsize + 1 for col in nfg.cols }
    for row in nfg.rows:
        max_util = greatest_response_util(nfg, row)
        for col in nfg.cols:
            _, col_reward = nfg.game[(row, col)]
            regret = max_util - col_reward
            col_regrets[col] = regret if col_regrets[col] < regret else col_regrets[col]


    for regrets in [col_regrets, row_regrets]:
        min_max_util = sys.maxsize
        for _, util in regrets.items():
            min_max_util = util if util < min_max_util else min_max_util
        minimax = minimax.union(set([strat for strat, _ in filter(lambda x: x[1] == min_max_util, regrets.items())]))

    return minimax



def find_maximin(nfg: NormalFormGame) -> set[str]:
    maximin: set[str] = set()
    row_minimums: set[tuple[str, int]] = set()
    for row in nfg.rows:
        util = least_potential_util(nfg, row)
        row_minimums.add((row, util))

    col_minimums: set[tuple[str, int]] = set()
    for col in nfg.cols:
        util = least_potential_util(nfg, col)
        col_minimums.add((col, util))

    for mins in [row_minimums, col_minimums]:
        max_min_util = -sys.maxsize + 1
        for strat, util in mins:
            max_min_util = util if util > max_min_util else max_min_util
        maximin = maximin.union(set([strat for strat, _ in filter(lambda x: x[1] == max_min_util, mins)]))

    return maximin


def find_weakly_dominated(nfg: NormalFormGame) -> set[str]:
    all_strats = nfg.rows.union(nfg.cols)
    weakly_dominated: set[str] = find_strongly_dominated(nfg)

    while True:
        possibly_dominated = all_strats.difference(weakly_dominated)
        non_dominated: set[str] = set()
        for strat in possibly_dominated:
            if optimal := optimal_res_to(nfg, strat):

               # ignore the previous weakly dominated strats from best response
               optimal = reduce(lambda x, y: x 
                                if greatest_res_util_while_ignoring(nfg, weakly_dominated, x) > greatest_res_util_while_ignoring(nfg, weakly_dominated, y) 
                                else y, optimal)
               non_dominated.add(optimal)

        possibly_dominated.difference_update(non_dominated)

        if len(possibly_dominated) == 0:
            break

        weakly_dominated = weakly_dominated.union(possibly_dominated)

    return weakly_dominated


def calculate_expected_reward(nfg: NormalFormGame, strat: str) -> float:
    if strat in nfg.rows:
        rewards = [nfg.game[(strat, col)][0] for col in nfg.cols]
    else:
        rewards = [nfg.game[(row, strat)][1] for row in nfg.rows]

    return sum(rewards) / len(rewards)


def read_game(source: str) -> NormalFormGame:
    with open(source, "r") as file:
        header = file.readline().strip().split(" ")
        if len(header) != 2:
            raise ValueError(f"Malformed header in file: {source}")
        row = int(header[0])
        col = int(header[1])

        body = file.readlines()
        if len(body) != row:
            raise ValueError(f"Incorrect number of rows in file: {source}")

        players: list[list[int]] = []
        for line in body:
            values = [ int(i) for i in line.strip().split(" ") ]

            if len(values) / 2 != col:
                raise ValueError(f"Incorrect number of cols in file: {source}")

            players.append(values)

        rewards = list(zip(*players))

        row_names = [chr(i) for i in range(65, (65 + row))]
        col_names = [chr(i) for i in range(90, (90 - col), -1)]
        col_names.reverse()

        ng = NormalFormGame(row_names, col_names, rewards)
        return ng


def find_most_equal_pareto(nfg: NormalFormGame) -> Moves:
    pareto_optimal_moves = find_pareto_optimal(nfg)

    # assign an equality score to each pareto optimal choice
    equality_scores: dict[Moves, int] = { move: tuple_product(nfg.game[move]) for move in pareto_optimal_moves}
    return max(equality_scores, key=lambda k: equality_scores[k])


def row_or_col_strat(move: Moves, player_type: PlayerType) -> str:
    return move[0] if player_type is PlayerType.ROW else move[1]


def tuple_difference(t: tuple[int, int]) -> int:
    x, y = t
    return abs(x - y)


def tuple_product(t: tuple[int, int]) -> int:
    x, y = t
    return x * y


PlayerStrategy = Callable[[ Moves | None ], str]
Player = Callable[[NormalFormGame, PlayerType], PlayerStrategy] 
def repeated_play(nfg: NormalFormGame, iter: int, row_player: Player, col_player: Player):
    row_player_score, col_player_score = 0, 0
    prev_move = None

    # Setup the players and get their strategies
    row_strat = row_player(nfg, PlayerType.ROW)
    col_strat = col_player(nfg, PlayerType.COL)

    for i in range(iter):
        row_choice = row_strat(prev_move)
        col_choice = col_strat(prev_move)
        curr_move = (row_choice, col_choice)
        row_reward, col_reward = nfg.game[curr_move]
        # print(curr_move, (row_reward, col_reward), "\n")
        row_player_score += row_reward
        col_player_score += col_reward
        prev_move = curr_move

    print(f"Final Scores: row->{row_player_score}, col->{col_player_score}")


def greatest_potential_util(nfg: NormalFormGame, player_type: PlayerType) -> str:
    rewards: list[tuple[str, int]] = []
    for ((row, col), (row_r, col_r)) in nfg.game.items():
        if player_type is PlayerType.ROW:
            rewards.append((row, row_r))
        else:
            rewards.append((col, col_r))

    return reduce(lambda x, y: x if x[1] >= y[1] else y, rewards)[0]


def grim_trigger(nfg: NormalFormGame, player_type: PlayerType) -> PlayerStrategy:
    betrayed = False
    selfless = find_most_equal_pareto(nfg)
    selfish = greatest_potential_util(nfg, player_type)

    def cooperate() -> str:
        strat = row_or_col_strat(selfless, player_type)
        print(f"{player_type}: cooperated and played {strat}")
        return strat

    def defect() -> str:
        print(f"{player_type}: defected and played {selfish}")
        return selfish

    def analyze_and_move(prev_move: Moves | None) -> str:
        nonlocal betrayed

        if prev_move != selfless and prev_move is not None:
            betrayed = True

        if betrayed:
            return defect()
        else:
            return cooperate()

    return analyze_and_move


def cooperator(nfg: NormalFormGame, player_type: PlayerType) -> PlayerStrategy:
    selfless_moves = find_most_equal_pareto(nfg)

    def cooperate() -> str:
        row, col = selfless_moves
        strat = row if player_type is PlayerType.ROW else col
        print(f"{player_type}: cooperated and played {strat}")
        return strat

    def analyze_and_move(_: Moves | None) -> str:
        return cooperate()

    return analyze_and_move


def defector(nfg: NormalFormGame, player_type: PlayerType) -> PlayerStrategy:
    selfish = greatest_potential_util(nfg, player_type)

    def defect() -> str:
        print(f"{player_type}: defected and played {selfish}")
        return selfish

    def analyze_and_move(_: Moves | None) -> str:
        return defect()

    return analyze_and_move


def jester(nfg: NormalFormGame, player_type: PlayerType) -> PlayerStrategy:
    selfish = greatest_potential_util(nfg, player_type)
    selfless = find_most_equal_pareto(nfg)

    def defect() -> str:
        print(f"{player_type}: defected and played {selfish}")
        return selfish

    def cooperate() -> str:
        strat = row_or_col_strat(selfless, player_type)
        print(f"{player_type}: cooperated and played {strat}")
        return strat

    def analyze_and_move(_: Moves | None) -> str:
        jest = random.choice([True, False])
        if jest:
            return defect()
        else:
            return cooperate()

    return analyze_and_move


def tit_for_2_tat(nfg: NormalFormGame, player_type: PlayerType) -> PlayerStrategy:
    betrayed = 0
    selfless = find_most_equal_pareto(nfg)
    selfish = greatest_potential_util(nfg, player_type)

    def cooperate() -> str:
        strat = row_or_col_strat(selfless, player_type)
        print(f"{player_type}: cooperated and played {strat}")
        return strat

    def defect() -> str:
        print(f"{player_type}: defected and played {selfish}")
        return selfish

    def analyze_and_move(prev_move: Moves | None) -> str:
        nonlocal betrayed

        if prev_move != selfless and prev_move is not None:
            betrayed += 1

        if betrayed >= 2:
            return defect()
        else:
            return cooperate()

    return analyze_and_move


def tit_for_tat(nfg: NormalFormGame, player_type: PlayerType) -> PlayerStrategy:
    selfless = find_most_equal_pareto(nfg)
    selfish = greatest_potential_util(nfg, player_type)

    def cooperate() -> str:
        strat = row_or_col_strat(selfless, player_type)
        print(f"{player_type}: cooperated and played {strat}")
        return strat

    def defect() -> str:
        print(f"{player_type}: defected and played {selfish}")
        return selfish

    def analyze_and_move(prev_move: Moves | None) -> str:
        if prev_move != selfless and prev_move is not None:
            return defect()
        else:
            return cooperate()

    return analyze_and_move

main()

