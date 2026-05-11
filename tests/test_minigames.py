from unittest.mock import patch

from eva import LifeStage
from minigames import play_reaction_game, play_trivia, play_rps


# --- Trivia ---

def test_trivia_correct_answer_wins():
    questions = [{"question": "Q?", "options": ["A", "B", "C"], "correct": "B"}]
    with patch("builtins.input", return_value="2"):
        assert play_trivia(questions) is True


def test_trivia_wrong_answer_loses():
    questions = [{"question": "Q?", "options": ["A", "B", "C"], "correct": "B"}]
    with patch("builtins.input", return_value="1"):
        assert play_trivia(questions) is False


def test_trivia_invalid_input_loses():
    questions = [{"question": "Q?", "options": ["A", "B", "C"], "correct": "B"}]
    with patch("builtins.input", return_value="99"):
        assert play_trivia(questions) is False


def test_trivia_empty_list_returns_false():
    assert play_trivia([]) is False


# --- Rock-Paper-Scissors ---

def test_rps_player_wins():
    # player picks rock 3x, Eva always picks scissors
    with patch("random.choices", side_effect=[["scissors"]] * 3):
        with patch("builtins.input", side_effect=["rock", "rock", "rock"]):
            assert play_rps("rock") is True


def test_rps_eva_wins():
    # player picks rock 3x, Eva always picks paper
    with patch("random.choices", side_effect=[["paper"]] * 3):
        with patch("builtins.input", side_effect=["rock", "rock", "rock"]):
            assert play_rps("rock") is False


def test_rps_invalid_input_counts_as_loss():
    # player types garbage all 3 rounds, Eva wins
    with patch("random.choices", side_effect=[["rock"]] * 3):
        with patch("builtins.input", side_effect=["banana", "banana", "banana"]):
            assert play_rps("rock") is False


# --- Reaction game ---

def test_reaction_game_win_when_fast():
    with patch("random.uniform", return_value=1.0):
        with patch("time.sleep"):
            with patch("time.time", side_effect=[0.0, 1.0]):  # 1s reaction
                with patch("builtins.input", return_value=""):
                    assert play_reaction_game(LifeStage.TEEN) is True


def test_reaction_game_loss_when_slow():
    with patch("random.uniform", return_value=1.0):
        with patch("time.sleep"):
            with patch("time.time", side_effect=[0.0, 5.0]):  # 5s = too slow
                with patch("builtins.input", return_value=""):
                    assert play_reaction_game(LifeStage.TEEN) is False


def test_reaction_game_baby_has_looser_threshold():
    # Baby threshold is 3.0s; 2.5s should be a win for Baby but tight for Teen
    with patch("random.uniform", return_value=1.0):
        with patch("time.sleep"):
            with patch("time.time", side_effect=[0.0, 2.5]):
                with patch("builtins.input", return_value=""):
                    assert play_reaction_game(LifeStage.BABY) is True


def test_trivia_zero_input_loses():
    # "0" would resolve to options[-1] = "C" (correct!) without the fix
    questions = [{"question": "Q?", "options": ["A", "B", "C"], "correct": "C"}]
    with patch("builtins.input", return_value="0"):
        assert play_trivia(questions) is False


def test_rps_tied_series_eva_wins():
    # R1: player wins (rock vs scissors), R2: Eva wins (rock vs paper), R3: tie (rock vs rock) → 1-1 → Eva wins
    with patch("random.choices", side_effect=[["scissors"], ["paper"], ["rock"]]):
        with patch("builtins.input", side_effect=["rock", "rock", "rock"]):
            assert play_rps("scissors") is False


def test_reaction_game_adult_threshold():
    # ADULT has same threshold as TEEN (2.0s); fast response wins
    with patch("random.uniform", return_value=1.0):
        with patch("time.sleep"):
            with patch("time.time", side_effect=[0.0, 1.5]):
                with patch("builtins.input", return_value=""):
                    assert play_reaction_game(LifeStage.ADULT) is True


def test_rps_invalid_input_eva_wins_without_choices():
    # all invalid moves — Eva accumulates wins purely from invalid input, no random.choices needed
    with patch("builtins.input", side_effect=["banana", "banana", "banana"]):
        assert play_rps("rock") is False
