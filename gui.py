import pygame
import sys
import os
from pyswip import Prolog, Atom

# ══════════════════════════════════════════════════════════════
#  CONSTANTS
# ══════════════════════════════════════════════════════════════

CELL    = 64          # pixel size of one board square
ROWS    = 11
COLS    = 11
PANEL_W = 280         # width of the right-side info panel
WIN_W   = COLS * CELL + PANEL_W
WIN_H   = ROWS * CELL
FPS     = 30

THRONE_RC  = (6, 6)
CORNERS_RC = {(1,1),(1,11),(11,1),(11,11)}

# Number of frames to show "COMPUTER IS THINKING..." before blocking on Prolog.
# This gives pygame time to render that message before the call freezes the loop.
AI_DELAY_TICKS = 2

# Colours (RGB or RGBA) used throughout the UI
C_BG         = ( 12,   9,   6)
C_LIGHT      = ( 92,  68,  40)
C_DARK       = ( 38,  26,  14)
C_THRONE     = (130,  95,  30)
C_CORNER     = ( 22,  14,   8)
C_GRID       = ( 55,  38,  20)
C_HIGHLIGHT  = (200, 170,  50)
C_ATTACKER   = (160,  38,  30)
C_DEFENDER   = (180, 150,  80)
C_KING       = (220, 185,  45)
C_PANEL_BG   = ( 16,  11,   7)
C_PANEL_LINE = ( 55,  40,  22)
C_TEXT_GOLD  = (210, 178, 105)
C_TEXT_DIM   = (110,  88,  55)
C_TEXT_RED   = (180,  60,  50)
C_TEXT_IVORY = (195, 170, 115)
C_OVERLAY    = (  8,   5,   3, 210)  # semi-transparent dark overlay for screens


# ══════════════════════════════════════════════════════════════
#  FONT LOADER
# ══════════════════════════════════════════════════════════════

def load_fonts():
    return {
        "title":    pygame.font.SysFont("timesnewroman", 24, bold=True),
        "subtitle": pygame.font.SysFont("georgia", 16, italic=True),
        "label":    pygame.font.SysFont("georgia", 20, bold=True),
        "body":     pygame.font.SysFont("georgia", 20),
        "small":    pygame.font.SysFont("couriernew", 16),
        "king":     pygame.font.SysFont("timesnewroman", 14, bold=True),
    }

# ══════════════════════════════════════════════════════════════
#  ASSET LOADER
# ══════════════════════════════════════════════════════════════

def load_pieces():
    # Tries to load PNG images for each piece from the assets/ folder.
    # If an image is missing, stores None — the draw code falls back to circles.
    size = (CELL - 10, CELL - 10)
    pieces = {}
    for key, fname in [('a','attacker.png'),('d','defender.png'),('k','king.png')]:
        path = os.path.join("assets", fname)
        if os.path.exists(path):
            img = pygame.image.load(path).convert_alpha()  # convert_alpha keeps transparency
            pieces[key] = pygame.transform.scale(img, size)
        else:
            pieces[key] = None
    return pieces


# ══════════════════════════════════════════════════════════════
#  PROLOG BRIDGE
# ══════════════════════════════════════════════════════════════

class PrologBridge:
    # All methods build a query string, run it, and return plain Python values.

    def __init__(self, pl_file="hnefatafl.pl"):
        self.prolog = Prolog()
        self.prolog.consult(pl_file)   # load the .pl file into Prolog

    @staticmethod
    def _atom(v):
        # Converts a Prolog Atom object (or anything) to a plain Python string
        return str(v) if isinstance(v, Atom) else str(v)

    @staticmethod
    def _board_to_pl(board):
        # Converts the Python 2D list board into a Prolog list-of-lists string
        # e.g. [['e','a',...], ...] → [[e,a,...],...]
        rows = ['[' + ','.join(r) + ']' for r in board]
        return '[' + ','.join(rows) + ']'

    @staticmethod
    def _pl_to_board(pl_board):
        # Converts a Prolog query result back into a Python 2D list
        return [[PrologBridge._atom(c) for c in row] for row in pl_board]

    def get_initial_board(self):
        try:
            sols = list(self.prolog.query("initial_board(Board)", maxresult=1))
            if sols:
                return self._pl_to_board(sols[0]['Board'])
        except Exception as e:
            print(f"[get_initial_board] {e}")
        raise RuntimeError("Prolog: initial_board failed.")

    def apply_move(self, board, player, r1, c1, r2, c2):
        # Asks Prolog to apply a move and return the new board state
        q = (f"apply_move({self._board_to_pl(board)}, {player}, "
             f"{r1}, {c1}, {r2}, {c2}, NewBoard)")
        try:
            sols = list(self.prolog.query(q, maxresult=1))
            if sols:
                return self._pl_to_board(sols[0]['NewBoard']), True
        except Exception as e:
            print(f"[apply_move] {e}")
        return board, False

    def get_best_move(self, board, player, depth):
        # Calls the alpha-beta AI in Prolog. Returns (r1,c1,r2,c2) or None.
        # None means Prolog failed or crashed — caller uses get_fallback_move instead.
        board_pl = self._board_to_pl(board)
        q = f"best_move({board_pl}, {player}, {depth}, move(R1,C1,R2,C2))"
        try:
            sols = list(self.prolog.query(q, maxresult=1))
            if sols:
                return (int(sols[0]['R1']), int(sols[0]['C1']),
                        int(sols[0]['R2']), int(sols[0]['C2']))
        except Exception as e:
            print(f"[best_move] {e} — will use fallback")
        return None

    def get_fallback_move(self, board, player):
        # Returns the very first legal move available — used when best_move fails
        board_pl = self._board_to_pl(board)
        q = f"all_valid_moves({board_pl}, {player}, [move(R1,C1,R2,C2)|_])"
        try:
            sols = list(self.prolog.query(q, maxresult=1))
            if sols:
                r1, c1 = int(sols[0]['R1']), int(sols[0]['C1'])
                r2, c2 = int(sols[0]['R2']), int(sols[0]['C2'])
                print(f"[fallback] ({r1},{c1})->({r2},{c2})")
                return (r1, c1, r2, c2)
        except Exception as e:
            print(f"[fallback_move] {e}")
        print("[fallback_move] no legal moves found")
        return None

    def is_valid_move(self, board, player, r1, c1, r2, c2):
        # Returns True if the move is legal according to Prolog rules
        q = (f"valid_move({self._board_to_pl(board)}, "
             f"{player}, {r1}, {c1}, {r2}, {c2})")
        try:
            sols = list(self.prolog.query(q, maxresult=1))
            return len(sols) > 0
        except Exception as e:
            print(f"[valid_move] {e}")
            return False

    def check_game_over(self, board):
        # Returns 'attackers', 'defenders', or None if the game is still ongoing
        q = f"game_over({self._board_to_pl(board)}, Winner)"
        try:
            sols = list(self.prolog.query(q, maxresult=1))
            if sols:
                return str(sols[0]['Winner'])
        except Exception:
            pass
        return None

# ══════════════════════════════════════════════════════════════
#  COORDINATE HELPERS
# ══════════════════════════════════════════════════════════════

def rc_to_px(row, col):
    # Converts board row/col (1-indexed) to pixel top-left corner
    return (col - 1) * CELL, (row - 1) * CELL

def px_to_rc(x, y):
    # Converts a mouse pixel position to board row/col, or None if outside board
    if x < 0 or y < 0 or x >= COLS * CELL or y >= ROWS * CELL:
        return None
    return y // CELL + 1, x // CELL + 1

# ══════════════════════════════════════════════════════════════
#  DRAW — BOARD
# ══════════════════════════════════════════════════════════════

def draw_board(surface):
    # Draws each cell with its correct colour, then adds corner markers
    for r in range(1, ROWS + 1):
        for c in range(1, COLS + 1):
            x, y = rc_to_px(r, c)
            rect = pygame.Rect(x, y, CELL, CELL)
            if (r, c) in CORNERS_RC:      col = C_CORNER
            elif (r, c) == THRONE_RC:     col = C_THRONE
            elif (r + c) % 2 == 0:        col = C_LIGHT
            else:                         col = C_DARK
            pygame.draw.rect(surface, col, rect)
            pygame.draw.rect(surface, C_GRID, rect, 1)   # grid border
    for (r, c) in CORNERS_RC:
        x, y = rc_to_px(r, c)
        pygame.draw.rect(surface, C_GRID, pygame.Rect(x+2, y+2, CELL-4, CELL-4), 2)

# ══════════════════════════════════════════════════════════════
#  DRAW — PIECES
# ══════════════════════════════════════════════════════════════

def draw_pieces(surface, board, pieces_imgs, fonts, selected_rc=None):
    # Loops every cell; skips empty ('e') cells.
    # If a PNG image exists for the piece it is drawn, otherwise a coloured circle.
    # The selected piece gets a gold highlight border.
    for r in range(1, ROWS + 1):
        for c in range(1, COLS + 1):
            cell = board[r-1][c-1]
            if cell == 'e':
                continue
            x, y = rc_to_px(r, c)
            cx, cy = x + CELL//2, y + CELL//2
            if (r, c) == selected_rc:
                pygame.draw.rect(surface, C_HIGHLIGHT,
                                 pygame.Rect(x+2, y+2, CELL-4, CELL-4), 3)
            img = pieces_imgs.get(cell)
            if img:
                off = (CELL - img.get_width()) // 2
                surface.blit(img, (x + off, y + off))  # centre image in cell
            else:
                col = C_ATTACKER if cell=='a' else C_DEFENDER if cell=='d' else C_KING
                pygame.draw.circle(surface, col, (cx, cy), CELL//2 - 5)
                pygame.draw.circle(surface, C_GRID, (cx, cy), CELL//2 - 5, 2)
                if cell == 'k':
                    sym = fonts["king"].render("K", True, C_BG)
                    surface.blit(sym, (cx - sym.get_width()//2, cy - sym.get_height()//2))


# ══════════════════════════════════════════════════════════════
#  DRAW — SIDE PANEL
# ══════════════════════════════════════════════════════════════

def draw_panel(surface, fonts, current_player, human_side, difficulty, msg=""):
    ox = COLS * CELL                          # left edge of panel
    PAD  = 18                                 # left padding for text
    ICON = ox + PAD + 6                       # centre-x of dot/square icons
    TXT  = ox + PAD + 22                      # left edge of text next to icon
 
    # ── background ───────────────────────────────────────────
    pygame.draw.rect(surface, C_PANEL_BG, pygame.Rect(ox, 0, PANEL_W, WIN_H))
    pygame.draw.line(surface, C_PANEL_LINE, (ox, 0), (ox, WIN_H), 2)
 
    def txt(text, fk, y, colour=C_TEXT_GOLD, centre=False):
        s = fonts[fk].render(text, True, colour)
        bx = ox + (PANEL_W - s.get_width()) // 2 if centre else ox + PAD
        surface.blit(s, (bx, y))
 
    def div(y):
        pygame.draw.line(surface, C_PANEL_LINE,
                         (ox + 12, y), (ox + PANEL_W - 12, y), 1)
 
    # ── TITLE  (y=14) ────────────────────────────────────────
    txt("HNEFATAFL",    "title", 14, C_TEXT_GOLD, centre=True)
    txt("VIKING CHESS", "small", 44, C_TEXT_DIM,  centre=True)
    div(68)
 
    # ── CURRENT TURN  (y=76) ─────────────────────────────────
    txt("CURRENT TURN", "small", 76, C_TEXT_DIM, centre=True)
    tcol = C_TEXT_RED if current_player == 'attackers' else C_TEXT_IVORY
    txt(current_player.upper(), "label", 96, tcol, centre=True)
    who = "(YOU)" if current_player == human_side else "(AI)"
    txt(who, "small", 128, C_TEXT_DIM, centre=True)
    div(152)
 
    # ── PLAYER INFO  (y=162) ─────────────────────────────────
    txt(f"YOU : {human_side.upper()}",      "body", 162)
    txt(f"DIFFICULTY : {difficulty.upper()}", "body", 190)
    div(220)
 
    # ── LEGEND  (y=230) ──────────────────────────────────────
    txt("LEGEND", "small", 230, C_TEXT_DIM, centre=True)
 
    legend_rows = [
        (C_ATTACKER, "ATTACKER"),
        (C_DEFENDER, "DEFENDER"),
        (C_KING,     "KING"),
    ]
    for i, (colour, label) in enumerate(legend_rows):
        row_y = 254 + i * 28          # 28 px between rows
        dot_cy = row_y + 9            # vertical centre of dot
        pygame.draw.circle(surface, colour, (ICON, dot_cy), 8)
        lbl = fonts["body"].render(label, True, C_TEXT_IVORY)
        surface.blit(lbl, (TXT, row_y))
    div(342)
 
    # ── SPECIAL SQUARES  (y=352) ─────────────────────────────
    txt("SPECIAL SQUARES", "small", 352, C_TEXT_DIM, centre=True)
 
    SQ_W = 16
    SQ_X = ICON - SQ_W // 2          # left edge of square, centred on ICON
    SQ_TX = SQ_X + SQ_W + 8          # text starts here
 
    # Throne row
    sq_y = 378
    pygame.draw.rect(surface, C_THRONE, pygame.Rect(SQ_X, sq_y, SQ_W, SQ_W))
    lbl = fonts["body"].render("THRONE (6,6)", True, C_TEXT_IVORY)
    surface.blit(lbl, (SQ_TX, sq_y))
 
    # Corners row
    sq_y = 408
    pygame.draw.rect(surface, C_CORNER, pygame.Rect(SQ_X, sq_y, SQ_W, SQ_W))
    pygame.draw.rect(surface, C_GRID,   pygame.Rect(SQ_X, sq_y, SQ_W, SQ_W), 1)
    lbl = fonts["body"].render("CORNERS", True, C_TEXT_IVORY)
    surface.blit(lbl, (SQ_TX, sq_y))
    div(436)
 
    # ── CONTROLS  (y=446) ────────────────────────────────────
    txt("CONTROLS", "small", 446, C_TEXT_DIM, centre=True)
    controls = [
        ("ESC", "Pause"),
        ("R",   "Restart"),
        ("Q",   "Quit"),
    ]
    KEY_X  = ox + PAD
    DESC_X = ox + PAD + 46
    for i, (key, desc) in enumerate(controls):
        row_y = 468 + i * 26
        k = fonts["body"].render(key,  True, C_TEXT_GOLD)
        d = fonts["body"].render(desc, True, C_TEXT_IVORY)
        surface.blit(k, (KEY_X,  row_y))
        surface.blit(d, (DESC_X, row_y))
    div(550)
 
    # ── STATUS MESSAGE  (y=560) ──────────────────────────────
    if msg:
        words = msg.upper().split()
        line, lines_out = [], []
        for w in words:
            line.append(w)
            if fonts["small"].size(' '.join(line))[0] > PANEL_W - 32:
                line.pop()
                if line:
                    lines_out.append(' '.join(line))
                line = [w]
        lines_out.append(' '.join(line))
        for i, ln in enumerate(lines_out[:4]):
            txt(ln, "small", 560 + i * 20, (200, 170, 60))
 

# ══════════════════════════════════════════════════════════════
#  DRAW — OVERLAYS
# ══════════════════════════════════════════════════════════════

def draw_win_screen(surface, fonts, winner):
    # Semi-transparent dark overlay + winner text drawn on top
    ov = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
    ov.fill(C_OVERLAY)
    surface.blit(ov, (0, 0))
    col = C_TEXT_RED if winner == 'attackers' else C_TEXT_IVORY
    bx  = WIN_W // 2
    for text, y in [(winner.upper(), WIN_H//2 - 70), ("WINS !", WIN_H//2 - 30)]:
        s = fonts["title"].render(text, True, col)
        surface.blit(s, (bx - s.get_width()//2, y))
    l3 = fonts["body"].render("R = NEW GAME       Q = QUIT", True, C_TEXT_DIM)
    surface.blit(l3, (bx - l3.get_width()//2, WIN_H//2 + 40))

def draw_pause_screen(surface, fonts, pause_buttons):
    # Same overlay approach; buttons highlight when hovered
    ov = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
    ov.fill(C_OVERLAY)
    surface.blit(ov, (0, 0))
    title = fonts["title"].render("PAUSED", True, C_TEXT_GOLD)
    surface.blit(title, (WIN_W//2 - title.get_width()//2, WIN_H//2 - 130))
    mx, my = pygame.mouse.get_pos()
    for btn in pause_buttons:
        r   = btn['rect']
        hov = r.collidepoint(mx, my)
        pygame.draw.rect(surface, C_LIGHT if hov else C_DARK, r, border_radius=2)
        pygame.draw.rect(surface, C_TEXT_GOLD if hov else C_PANEL_LINE, r, 2, border_radius=2)
        lbl = fonts["label"].render(btn['label'], True, C_BG if hov else C_TEXT_GOLD)
        surface.blit(lbl, (r.centerx - lbl.get_width()//2, r.centery - lbl.get_height()//2))


# ══════════════════════════════════════════════════════════════
#  MENU
# ══════════════════════════════════════════════════════════════

def run_menu(surface, clock, fonts):
    sides      = ['attackers', 'defenders']
    diffs      = ['easy', 'medium', 'hard']
    side_idx   = 0
    diff_idx   = 1
    BW, BH     = 200, 44
    START_RECT = pygame.Rect(WIN_W//2 - BW//2, WIN_H - 180, BW, BH)
    depth_labels = {'easy':'EASY', 'medium':'MEDIUM', 'hard':'HARD'}

    while True:
        # Draw dark grid background
        surface.fill(C_BG)
        for i in range(0, WIN_W, 32):
            pygame.draw.line(surface, (20,14,8), (i,0), (i,WIN_H))
        for j in range(0, WIN_H, 32):
            pygame.draw.line(surface, (20,14,8), (0,j), (WIN_W,j))

        cx = WIN_W // 2
        mx, my = pygame.mouse.get_pos()

        t1 = fonts["title"].render("HNEFATAFL", True, C_TEXT_GOLD)
        t2 = fonts["subtitle"].render("THE  VIKING  CHESS", True, C_TEXT_DIM)
        surface.blit(t1, (cx - t1.get_width()//2, 55))
        surface.blit(t2, (cx - t2.get_width()//2, 90))
        pygame.draw.line(surface, C_PANEL_LINE, (cx-200,112), (cx+200,112), 1)

        # Side selection buttons (ATTACKERS / DEFENDERS)
        sl = fonts["body"].render("YOUR SIDE", True, C_TEXT_DIM)
        surface.blit(sl, (cx - sl.get_width()//2, 140))
        side_rects = []
        for i, s in enumerate(sides):
            rect = pygame.Rect(cx - 190 + i * 210, 170, 160, 40)
            side_rects.append(rect)
            sel = (i == side_idx)
            pygame.draw.rect(surface, C_LIGHT if sel else C_DARK, rect, border_radius=2)
            pygame.draw.rect(surface, C_TEXT_GOLD if sel else C_PANEL_LINE, rect, 2, border_radius=2)
            lbl = fonts["label"].render(s.upper(), True, C_BG if sel else C_TEXT_DIM)
            surface.blit(lbl, (rect.centerx - lbl.get_width()//2, rect.centery - lbl.get_height()//2))

        # Difficulty selection buttons (EASY / MEDIUM / HARD)
        dl = fonts["body"].render("DIFFICULTY", True, C_TEXT_DIM)
        surface.blit(dl, (cx - dl.get_width()//2, 240))
        diff_rects = []
        for i, d in enumerate(diffs):
            rect = pygame.Rect(cx - 285 + i * 198, 270, 175, 40)
            diff_rects.append(rect)
            sel = (i == diff_idx)
            pygame.draw.rect(surface, C_LIGHT if sel else C_DARK, rect, border_radius=2)
            pygame.draw.rect(surface, C_TEXT_GOLD if sel else C_PANEL_LINE, rect, 2, border_radius=2)
            lbl = fonts["label"].render(depth_labels[d], True, C_BG if sel else C_TEXT_DIM)
            surface.blit(lbl, (rect.centerx - lbl.get_width()//2, rect.centery - lbl.get_height()//2))

        note = fonts["small"].render("ATTACKERS  ALWAYS  MOVE  FIRST", True, C_TEXT_DIM)
        surface.blit(note, (cx - note.get_width()//2, 320))

        # Start button — changes colour on hover
        hov = START_RECT.collidepoint(mx, my)
        pygame.draw.rect(surface, C_THRONE if hov else C_DARK, START_RECT, border_radius=3)
        pygame.draw.rect(surface, C_TEXT_GOLD, START_RECT, 2, border_radius=3)
        sl2 = fonts["label"].render("START  GAME", True, C_BG if hov else C_TEXT_GOLD)
        surface.blit(sl2, (START_RECT.centerx - sl2.get_width()//2, START_RECT.centery - sl2.get_height()//2))

        hint = fonts["small"].render("ARROW KEYS  OR  CLICK  TO  SELECT", True, C_TEXT_DIM)
        surface.blit(hint, (cx - hint.get_width()//2, WIN_H - 52))

        pygame.display.flip()
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:  side_idx = (side_idx - 1) % len(sides)
                if event.key == pygame.K_RIGHT: side_idx = (side_idx + 1) % len(sides)
                if event.key == pygame.K_UP:    diff_idx = (diff_idx - 1) % len(diffs)
                if event.key == pygame.K_DOWN:  diff_idx = (diff_idx + 1) % len(diffs)
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return sides[side_idx], diffs[diff_idx]
                if event.key == pygame.K_q:
                    pygame.quit(); sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                for i, r in enumerate(side_rects):
                    if r.collidepoint(mx, my): side_idx = i
                for i, r in enumerate(diff_rects):
                    if r.collidepoint(mx, my): diff_idx = i
                if START_RECT.collidepoint(mx, my):
                    return sides[side_idx], diffs[diff_idx]


# ══════════════════════════════════════════════════════════════
#  MAIN GAME LOOP
# ══════════════════════════════════════════════════════════════

def run_game(surface, clock, fonts, pieces_imgs, human_side, difficulty):
    depth_map = {'easy': 1, 'medium': 3, 'hard': 5}
    depth     = depth_map[difficulty]
    bridge    = PrologBridge("hnefatafl.pl")
    board     = bridge.get_initial_board()

    current_player   = 'attackers'
    selected         = None
    winner           = None
    status_msg       = ""
    paused           = False
    ai_pending_ticks = 0   # countdown before the blocking Prolog call runs

    def opp(p):
        return 'defenders' if p == 'attackers' else 'attackers'

    def do_ai_move():
        # Asks Prolog for the best move, falls back to first legal move if needed,
        # applies the move, and updates board / current_player / winner / status_msg
        nonlocal board, current_player, winner, status_msg
        result = bridge.get_best_move(board, current_player, depth)
        if result is None:
            result = bridge.get_fallback_move(board, current_player)
        if result is None:
            status_msg     = "AI has no legal moves"
            current_player = opp(current_player)
            return
        r1, c1, r2, c2 = result
        new_board, ok = bridge.apply_move(board, current_player, r1, c1, r2, c2)
        if ok:
            board      = new_board
            winner     = bridge.check_game_over(board)
            status_msg = f"AI: ({r1},{c1})>({r2},{c2})"
            if not winner:
                current_player = opp(current_player)
        else:
            status_msg     = "AI move failed — skipping turn"
            current_player = opp(current_player)

    bw, bh = 220, 46
    pause_buttons = [
        {'label':'RESUME',  'action':'resume',
         'rect': pygame.Rect(WIN_W//2-bw//2, WIN_H//2-20,  bw, bh)},
        {'label':'RESTART', 'action':'restart',
         'rect': pygame.Rect(WIN_W//2-bw//2, WIN_H//2+40,  bw, bh)},
        {'label':'QUIT',    'action':'quit',
         'rect': pygame.Rect(WIN_W//2-bw//2, WIN_H//2+100, bw, bh)},
    ]

    while True:
        clock.tick(FPS)

        # ── AI TURN LOGIC ─────────────────────────────────────
        # We delay the actual Prolog call by AI_DELAY_TICKS frames so the
        # "COMPUTER IS THINKING..." message has time to appear on screen first.
        is_ai_turn = (current_player != human_side and winner is None and not paused)
        if is_ai_turn:
            if ai_pending_ticks == 0:
                ai_pending_ticks = AI_DELAY_TICKS   # start the countdown
                status_msg = "COMPUTER IS THINKING..."
            elif ai_pending_ticks == 1:
                ai_pending_ticks = 0
                do_ai_move()                         # blocking call happens here
            else:
                ai_pending_ticks -= 1
        else:
            ai_pending_ticks = 0

        # ── EVENTS ────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE and ai_pending_ticks == 0:
                    paused = not paused
                if event.key == pygame.K_r and not paused and ai_pending_ticks == 0:
                    return   # return to menu
                if event.key == pygame.K_q:
                    pygame.quit(); sys.exit()

            if event.type == pygame.MOUSEBUTTONDOWN and paused and ai_pending_ticks == 0:
                mx, my = pygame.mouse.get_pos()
                for btn in pause_buttons:
                    if btn['rect'].collidepoint(mx, my):
                        if btn['action'] == 'resume':  paused = False
                        elif btn['action'] == 'restart': return
                        elif btn['action'] == 'quit':  pygame.quit(); sys.exit()

            # Human click on the board
            if (event.type == pygame.MOUSEBUTTONDOWN and not paused
                    and ai_pending_ticks == 0 and winner is None
                    and current_player == human_side):
                mx, my  = pygame.mouse.get_pos()
                clicked = px_to_rc(mx, my)
                if clicked is None:
                    pass
                elif selected is None:
                    # First click: try to select one of the player's own pieces
                    r, c = clicked
                    cell = board[r-1][c-1]
                    owns = ((human_side == 'attackers' and cell == 'a') or
                            (human_side == 'defenders' and cell in ('d','k')))
                    if owns:
                        selected   = clicked
                        status_msg = f"Selected ({r},{c})"
                    else:
                        status_msg = "Not your piece"
                else:
                    # Second click: move, re-select, or deselect
                    if clicked == selected:
                        selected = None; status_msg = ""
                    elif bridge.is_valid_move(board, human_side,
                                              selected[0], selected[1],
                                              clicked[0], clicked[1]):
                        r1, c1 = selected; r2, c2 = clicked
                        new_board, ok = bridge.apply_move(board, human_side, r1, c1, r2, c2)
                        if ok:
                            board  = new_board
                            selected = None
                            winner = bridge.check_game_over(board)
                            if not winner:
                                current_player = opp(current_player)
                            status_msg = f"Moved ({r1},{c1})>({r2},{c2})"
                        else:
                            status_msg = "Invalid move"; selected = None
                    else:
                        r, c = clicked
                        cell = board[r-1][c-1]
                        owns = ((human_side == 'attackers' and cell == 'a') or
                                (human_side == 'defenders' and cell in ('d','k')))
                        if owns:
                            selected = clicked; status_msg = f"Selected ({r},{c})"
                        else:
                            selected = None; status_msg = "Invalid destination"

        # ── DRAW ──────────────────────────────────────────────
        # Redraws the entire screen every frame (standard pygame pattern)
        surface.fill(C_BG)
        draw_board(surface)
        draw_pieces(surface, board, pieces_imgs, fonts, selected)
        draw_panel(surface, fonts, current_player, human_side, difficulty, status_msg)
        if winner: draw_win_screen(surface, fonts, winner)
        if paused: draw_pause_screen(surface, fonts, pause_buttons)
        pygame.display.flip()   # push everything to the screen


# ══════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════

def main():
    pygame.init()   # initialise all pygame modules (display, fonts, events, etc.)
    surface = pygame.display.set_mode((WIN_W, WIN_H), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption("Hnefatafl — Viking Chess")
    clock       = pygame.time.Clock()   # used to cap the frame rate to FPS
    fonts       = load_fonts()
    pieces_imgs = load_pieces()
    while True:
        human_side, difficulty = run_menu(surface, clock, fonts)
        run_game(surface, clock, fonts, pieces_imgs, human_side, difficulty)

if __name__ == "__main__":
    main()