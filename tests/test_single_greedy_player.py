import contextlib
import io
import random
import unittest

from modes.common import PlayerState, Witch, WitchState
from modes.classic.loop import ClassicGame
from modes.classic.player import SingleGreedyPlayer


def make_player(values, partners):
    state = PlayerState((len(values) - 1) // 2)
    state.val = list(values)
    state.par = list(partners)
    for position in state.active_positions():
        if state.status_at(position) != "U":
            state.unused.remove(state.val[position])
    return SingleGreedyPlayer(state)


def reveal_first(player, value):
    first = player.choose_first(player.state.active_positions())
    player.observe_first(first, value)
    player.state.complete()
    candidates = tuple(p for p in player.state.active_positions() if p != first)
    second = player.choose_second(first, value, candidates)
    return first, second


class RandomWitch(Witch):
    def __init__(self, state, seed):
        super().__init__(state)
        self.rng = random.Random(seed)

    def choose_swap(self, position, candidates):
        self.state.swap(position, self.rng.choice(candidates))


class SingleGreedyPlayerTests(unittest.TestCase):
    def test_unknown_exploration(self):
        player = SingleGreedyPlayer(PlayerState(3))
        self.assertEqual(reveal_first(player, 1), (1, 2))
        self.assertEqual(player.case, "caseCxN")
        player.observe_second(1, 2, 2)
        self.assertEqual(player.case, "caseN")
        self.assertEqual(player.choose_first(player.state.active_positions()), 3)

    def test_dxdx(self):
        player = make_player([0, 1, 1], [0, 1, 2])
        self.assertEqual(reveal_first(player, 1), (1, 2))
        player.observe_second(1, 2, 1)
        self.assertEqual((player.case, player.positions), ("caseN", ()))

    def test_dxpxy_reveals_x(self):
        player = make_player([0, 1, 1, 2, 2], [0, 1, 3, 2, 4])
        self.assertEqual(reveal_first(player, 1), (2, 1))
        self.assertEqual(player.case, "caseCxDx")

    def test_dxpxy_reveals_y_with_d(self):
        player = make_player([0, 1, 1, 2, 2], [0, 1, 3, 2, 4])
        self.assertEqual(reveal_first(player, 2), (2, 4))
        self.assertEqual(player.case, "caseCxDx")

    def test_dxpxy_reveals_y_with_p(self):
        player = make_player([0, 1, 1, 2, 2, 3, 3], [0, 1, 3, 2, 5, 4, 6])
        self.assertEqual(reveal_first(player, 2), (2, 4))
        self.assertEqual(player.case, "caseCxPxy")

    def test_dxpxy_reveals_y_without_copy(self):
        player = make_player([0, 1, 1, 2, 0, 0, 0], [0, 1, 3, 2, 0, 0, 0])
        self.assertEqual(reveal_first(player, 2), (2, 4))
        self.assertEqual(player.case, "caseCxN")

    def test_pxypxz_both_reveals(self):
        for value, second in ((1, 3), (2, 5)):
            with self.subTest(value=value):
                player = make_player(
                    [0, 1, 2, 1, 3, 2, 3], [0, 2, 1, 4, 3, 6, 5])
                self.assertEqual(reveal_first(player, value), (1, second))
                self.assertEqual(player.case, "caseCxPxy")

    def test_pxypxy_success(self):
        player = make_player([0, 1, 2, 1, 2], [0, 2, 1, 4, 3])
        self.assertEqual(reveal_first(player, 1), (1, 3))
        player.observe_second(1, 3, 1)
        self.assertEqual((player.case, player.positions), ("caseDxDx", (2, 4)))
        player.remove(1, 3)
        self.assertEqual(reveal_first(player, 2), (2, 4))

    def test_pxypxy_failure_then_derived_case(self):
        for value, second, remaining in ((1, 4, (3, 2)), (2, 2, (3, 4))):
            with self.subTest(value=value):
                player = make_player([0, 1, 2, 1, 2], [0, 2, 1, 4, 3])
                self.assertEqual(reveal_first(player, 1), (1, 3))
                player.observe_second(1, 3, 2)
                self.assertEqual(
                    (player.case, player.positions), ("casePxyDxDy", (1, 3, 2, 4)))
                self.assertEqual(reveal_first(player, value), (1, second))
                player.observe_second(1, second, value)
                self.assertEqual((player.case, player.positions), ("caseDxDx", remaining))
                self.assertIsInstance(player.positions, tuple)

    def test_completed_equal_pair(self):
        player = SingleGreedyPlayer(PlayerState(1))
        player.state.complete()
        self.assertEqual(reveal_first(player, 1), (1, 2))

    def test_no_candidates(self):
        player = SingleGreedyPlayer(PlayerState(1))
        with self.assertRaises(ValueError):
            player.choose_first(())
        with self.assertRaises(ValueError):
            player.choose_second(1, 1, (1,))

    def test_random_legal_games(self):
        for size in (1, 2, 3, 4, 8):
            for seed in range(40):
                with self.subTest(size=size, seed=seed):
                    values = list(range(1, size + 1)) * 2
                    random.Random(seed).shuffle(values)
                    witch = RandomWitch(WitchState(size, [0] + values), seed)
                    player = SingleGreedyPlayer(PlayerState(size))
                    for turn in range(100):
                        candidates = witch.state.active_positions()
                        first = player.choose_first(candidates)
                        self.assertIn(first, candidates)
                        first_value = witch.show_first(first, witch.state.equiv_positions(first))
                        witch.state.complete()
                        player.observe_first(first, first_value)
                        player.state.complete()
                        candidates = tuple(p for p in candidates if p != first)
                        second = player.choose_second(first, first_value, candidates)
                        self.assertIn(second, candidates)
                        second_value = witch.show_second(first, second, witch.state.equiv_positions(second))
                        witch.state.complete()
                        player.observe_second(first, second, second_value)
                        player.state.complete()
                        self.assertEqual(player.state.par[1:], witch.state.par[1:])
                        if first_value == second_value:
                            break
                    else:
                        self.fail("No match within 100 turns")

    def test_classic_game_integration(self):
        player = SingleGreedyPlayer(PlayerState(4))
        witch = RandomWitch(WitchState(4, [0, 1, 1, 2, 2, 3, 3, 4, 4]), 7)
        game = ClassicGame(4, player, witch)
        with contextlib.redirect_stdout(io.StringIO()):
            for _ in range(100):
                game.play_turn()
                if game.finished():
                    break
            else:
                self.fail("ClassicGame did not finish")
        self.assertEqual(game.active, 3)


if __name__ == "__main__":
    unittest.main()
