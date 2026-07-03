"""Shared enum-like choices used across apps."""

TIME_CONTROL_CHOICES = [
    ("BULLET", "Bullet"),
    ("BLITZ", "Blitz"),
    ("RAPID", "Rapid"),
    ("CLASSICAL", "Classical"),
    ("ALL", "All"),
]

RATING_BRACKET_CHOICES = [
    (1200, "1200"),
    (1600, "1600"),
    (2000, "2000"),
    (2500, "2500+"),
    (0, "All"),
]

GAME_PHASE_CHOICES = [
    ("OPENING", "Opening"),
    ("MIDDLEGAME", "Middlegame"),
    ("ENDGAME", "Endgame"),
    ("ALL", "All"),
]

PIECE_TYPE_CHOICES = [
    ("P", "Pawn"),
    ("N", "Knight"),
    ("B", "Bishop"),
    ("R", "Rook"),
    ("Q", "Queen"),
    ("K", "King"),
    ("ALL", "All"),
]

# Explorer sync: which speeds map to each stored time control.
TIME_CONTROLS = {
    "BLITZ": ["blitz"],
    "RAPID": ["rapid"],
    "CLASSICAL": ["classical"],
}

# Stored bracket → Lichess explorer rating buckets requested.
RATING_BRACKETS = {
    1200: [1000, 1200],
    1600: [1400, 1600],
    2000: [1800, 2000],
    2500: [2200, 2500],
}
