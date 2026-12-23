    % ================================================================
    %  MEMBER 1 — Board Representation & Game State
    % ================================================================

    % -------------------------------
    % Board size
    % -------------------------------
    board_size(11).

    % -------------------------------
    % Create empty board
    % -------------------------------
    empty_row(N, Row) :-
        length(Row, N),
        maplist(=('e'), Row).

    empty_board(Board) :-
        board_size(N),
        length(Board, N),
        maplist(empty_row(N), Board).

    % -------------------------------
    % Get cell
    % -------------------------------
    get_cell(Board, Row, Col, Value) :-
        nth1(Row, Board, R),
        nth1(Col, R, Value).

    % -------------------------------
    % Set cell
    % -------------------------------
    set_cell(Board, Row, Col, Value, NewBoard) :-
        nth1(Row, Board, OldRow),
        replace_in_list(OldRow, Col, Value, NewRow),
        replace_in_list(Board, Row, NewRow, NewBoard).

    % -------------------------------
    % Replace helper
    % -------------------------------
    replace_in_list([_|T], 1, X, [X|T]).
    replace_in_list([H|T], I, X, [H|R]) :-
        I > 1,
        I1 is I - 1,
        replace_in_list(T, I1, X, R).

    % -------------------------------
    % Initial Setup
    % -------------------------------
    initial_board(Board) :-
        empty_board(B0),

        % King
        set_cell(B0, 6, 6, k, B1),

        % Defenders around king
        set_cell(B1, 6, 5, d, B2),
        set_cell(B2, 6, 7, d, B3),
        set_cell(B3, 5, 6, d, B4),
        set_cell(B4, 7, 6, d, B5),

        set_cell(B5, 6, 4, d, B6),
        set_cell(B6, 6, 8, d, B7),
        set_cell(B7, 4, 6, d, B8),
        set_cell(B8, 8, 6, d, B9),

        set_cell(B9, 5, 5, d, B10),
        set_cell(B10, 5, 7, d, B11),
        set_cell(B11, 7, 5, d, B12),
        set_cell(B12, 7, 7, d, B13),

        % Attackers
        place_attackers(B13, Board).

    % -------------------------------
    % Attackers placement
    % -------------------------------
    place_attackers(Board, FinalBoard) :-

        % Top row
        set_cell(Board, 1, 4, a, B1),
        set_cell(B1, 1, 5, a, B2),
        set_cell(B2, 1, 6, a, B3),
        set_cell(B3, 1, 7, a, B4),
        set_cell(B4, 1, 8, a, B5),

        % Bottom row
        set_cell(B5, 11, 4, a, B6),
        set_cell(B6, 11, 5, a, B7),
        set_cell(B7, 11, 6, a, B8),
        set_cell(B8, 11, 7, a, B9),
        set_cell(B9, 11, 8, a, B10),

        % Left column
        set_cell(B10, 4, 1, a, B11),
        set_cell(B11, 5, 1, a, B12),
        set_cell(B12, 6, 1, a, B13),
        set_cell(B13, 7, 1, a, B14),
        set_cell(B14, 8, 1, a, B15),

        % Right column
        set_cell(B15, 4, 11, a, B16),
        set_cell(B16, 5, 11, a, B17),
        set_cell(B17, 6, 11, a, B18),
        set_cell(B18, 7, 11, a, B19),
        set_cell(B19, 8, 11, a, FinalBoard).

    % -------------------------------
    % Print Board WITH LABELS
    % -------------------------------
    print_board(Board) :-
        write('    1  2  3  4  5  6  7  8  9 10 11'), nl,
        print_rows(Board, 1).

    print_rows([], _).
    print_rows([Row|Rest], Index) :-
        write(Index), write(' | '),
        print_cells(Row),
        nl,
        I2 is Index + 1,
        print_rows(Rest, I2).

    print_cells([]).
    print_cells([Cell|Rest]) :-
        write(Cell), write(' | '),
        print_cells(Rest).

    % -------------------------------
    % Move piece (basic update)
    % -------------------------------
    move(Board, R1, C1, R2, C2, NewBoard) :-
        get_cell(Board, R1, C1, Piece),
        Piece \= e,

        % remove from old position
        set_cell(Board, R1, C1, e, TempBoard),

        % place in new position
        set_cell(TempBoard, R2, C2, Piece, NewBoard).

    % -------------------------------
    % Helper for teammates (IMPORTANT)
    % -------------------------------
    is_empty(Board, R, C) :-
        get_cell(Board, R, C, e).


    % ================================================================
    %  MEMBER 2 — Move Validation & Game Controller
    % ================================================================

    % ---------------------------------------------------------------
    %  SPECIAL SQUARES
    % ---------------------------------------------------------------

    throne(6, 6).

    corner(1,  1).
    corner(1,  11).
    corner(11, 1).
    corner(11, 11).


    % ---------------------------------------------------------------
    %  PIECE OWNERSHIP
    % ---------------------------------------------------------------
    %  a = attacker piece
    %  d = defender soldier
    %  k = king (defender side)

    belongs_to(a, attackers).
    belongs_to(d, defenders).
    belongs_to(k, defenders).

    opponent(attackers, defenders).
    opponent(defenders, attackers).


    % ---------------------------------------------------------------
    %  BOUNDARY CHECK
    % ---------------------------------------------------------------

    in_bounds(R, C) :-
        board_size(N),
        R >= 1, R =< N,
        C >= 1, C =< N.


    % ---------------------------------------------------------------
    %  PATH CLEARANCE
    %  Checks every cell between source and destination is empty.
    %  Source cell itself is NOT checked (piece is still there).
    %  Destination cell is NOT checked here (done separately).
    % ---------------------------------------------------------------

    % Horizontal: step from C1 toward C2, stopping just before C2
    clear_h(_, _, C, C) :- !.
    clear_h(Board, R, C1, C2) :-
        C1 < C2, !,
        is_empty(Board, R, C1),
        Cn is C1 + 1,
        clear_h(Board, R, Cn, C2).
    clear_h(Board, R, C1, C2) :-
        C1 > C2,
        is_empty(Board, R, C1),
        Cn is C1 - 1,
        clear_h(Board, R, Cn, C2).

    % Vertical: step from R1 toward R2, stopping just before R2
    clear_v(_, R, R, _) :- !.
    clear_v(Board, R1, R2, C) :-
        R1 < R2, !,
        is_empty(Board, R1, C),
        Rn is R1 + 1,
        clear_v(Board, Rn, R2, C).
    clear_v(Board, R1, R2, C) :-
        R1 > R2,
        is_empty(Board, R1, C),
        Rn is R1 - 1,
        clear_v(Board, Rn, R2, C).


    % ---------------------------------------------------------------
    %  VALID MOVE
    %  A move (R1,C1) -> (R2,C2) is legal when:
    %    1. Both squares are within board bounds
    %    2. A piece belonging to Player is at source
    %    3. Destination is empty
    %    4. Movement is purely horizontal OR purely vertical (rook-style)
    %    5. No pieces block the path
    %  NOTE: No restriction on which squares pieces may land on
    %        (throne/corner restriction is NOT required by assignment)
    % ---------------------------------------------------------------

    valid_move(Board, Player, R1, C1, R2, C2) :-
        in_bounds(R1, C1),
        in_bounds(R2, C2),
        \+ (R1 =:= R2, C1 =:= C2),          % must actually move
        get_cell(Board, R1, C1, Piece),
        Piece \= e,
        belongs_to(Piece, Player),
        is_empty(Board, R2, C2),             % destination must be empty
        (   R1 =:= R2                        % horizontal move
        ->  ( C1 < C2 -> Cs is C1 + 1 ; Cs is C1 - 1 ),
            clear_h(Board, R1, Cs, C2)
        ;   C1 =:= C2                        % vertical move
        ->  ( R1 < R2 -> Rs is R1 + 1 ; Rs is R1 - 1 ),
            clear_v(Board, Rs, R2, C1)
        ;   fail                             % diagonal: illegal
        ).


    % ---------------------------------------------------------------
    %  GENERATE ALL VALID MOVES FOR A PLAYER
    %  Returns a list of move(R1,C1,R2,C2) terms.
    % ---------------------------------------------------------------

    all_valid_moves(Board, Player, Moves) :-
        board_size(N),
        findall(move(R1, C1, R2, C2), (
            between(1, N, R1), between(1, N, C1),
            get_cell(Board, R1, C1, Piece),
            Piece \= e,
            belongs_to(Piece, Player),
            between(1, N, R2), between(1, N, C2),
            valid_move(Board, Player, R1, C1, R2, C2)
        ), Moves).


    % ---------------------------------------------------------------
    %  CUSTODIAL CAPTURE LOGIC
    %
    %  After a piece moves to (MR, MC), the four directions are
    %  checked for enemy pieces sandwiched between the moved piece
    %  and an "anvil" on the far side.
    %
    %  ANVIL squares:
    %    - The throne (6,6) — always hostile, even if empty
    %    - Any corner square — always hostile
    %    - A friendly non-king piece
    %      (King is UNARMED — cannot assist in capturing opponents)
    %
    %  SELF-CAPTURE (per assignment):
    %    "Pieces may not stop inside a sandwich."
    %    If the moved piece itself lands in a sandwiched position,
    %    it is also removed after the opponent's captures are resolved.
    %    Exception: the king has its own capture rule.
    % ---------------------------------------------------------------

    % Anvil: a square that helps sandwich an enemy piece
    is_anvil(_Board, R, C, _Mover) :- throne(R, C), !.
    is_anvil(_Board, R, C, _Mover) :- corner(R, C), !.
    is_anvil(Board, R, C, Mover) :-
        in_bounds(R, C),
        get_cell(Board, R, C, P),
        P \= e,
        P \= k,                              % king is unarmed, cannot be anvil
        belongs_to(P, Mover).

    % Check one direction (DR,DC) for a capturable enemy
    capture_dir(Board, MR, MC, Mover, Opp, DR, DC, NewBoard) :-
        NR is MR + DR, NC is MC + DC,
        in_bounds(NR, NC),
        get_cell(Board, NR, NC, Victim),
        Victim \= e,
        belongs_to(Victim, Opp),
        Victim \= k,                         % king not captured by sandwich
        FR is NR + DR, FC is NC + DC,
        is_anvil(Board, FR, FC, Mover),      % far side must be an anvil
        !,
        set_cell(Board, NR, NC, e, NewBoard).
    capture_dir(Board, _, _, _, _, _, _, Board).

    % Resolve captures in all four directions from the moved piece
    resolve_captures(Board, MR, MC, Mover, Opp, NewBoard) :-
        capture_dir(Board, MR, MC, Mover, Opp,  0,  1, B1),   % right
        capture_dir(B1,   MR, MC, Mover, Opp,  0, -1, B2),   % left
        capture_dir(B2,   MR, MC, Mover, Opp,  1,  0, B3),   % down
        capture_dir(B3,   MR, MC, Mover, Opp, -1,  0, NewBoard). % up

    % Hostile square from the MOVER's piece perspective
    % (used to detect if the mover's own piece landed in a sandwich)
    hostile_to_mover(_Board, R, C, _Mover) :- throne(R, C), !.
    hostile_to_mover(_Board, R, C, _Mover) :- corner(R, C), !.
    hostile_to_mover(Board, R, C, Mover) :-
        in_bounds(R, C),
        get_cell(Board, R, C, P),
        P \= e,
        P \= k,                              % king is unarmed
        opponent(Mover, Opp),
        belongs_to(P, Opp).

    % Self-capture: if the moved piece stopped in a sandwiched position, remove it
    check_self_capture(Board, MR, MC, Mover, FinalBoard) :-
        get_cell(Board, MR, MC, Piece),
        Piece \= e,
        Piece \= k,                          % king has its own capture rules
        (
            % Horizontal sandwich
            (   NL is MC - 1, NR is MC + 1,
                in_bounds(MR, NL), in_bounds(MR, NR),
                hostile_to_mover(Board, MR, NL, Mover),
                hostile_to_mover(Board, MR, NR, Mover) )
        ;
            % Vertical sandwich
            (   NU is MR - 1, ND is MR + 1,
                in_bounds(NU, MC), in_bounds(ND, MC),
                hostile_to_mover(Board, NU, MC, Mover),
                hostile_to_mover(Board, ND, MC, Mover) )
        ),
        !,
        set_cell(Board, MR, MC, e, FinalBoard).
    check_self_capture(Board, _, _, _, Board) :- !.    % no self-capture

    % Full move execution: validate -> move piece -> resolve captures -> self-capture check
    apply_move(Board, Player, R1, C1, R2, C2, FinalBoard) :-
        valid_move(Board, Player, R1, C1, R2, C2),
        move(Board, R1, C1, R2, C2, B1),
        opponent(Player, Opp),
        resolve_captures(B1, R2, C2, Player, Opp, B2),
        check_self_capture(B2, R2, C2, Player, FinalBoard).


    % ---------------------------------------------------------------
    %  KING LOCATION HELPER
    % ---------------------------------------------------------------

    find_king(Board, KR, KC) :-
        board_size(N),
        between(1, N, KR),
        between(1, N, KC),
        get_cell(Board, KR, KC, k), !.


    % ---------------------------------------------------------------
    %  WIN CONDITIONS
    % ---------------------------------------------------------------

    % DEFENDERS WIN: King reaches any corner square
    king_escaped(Board) :-
        find_king(Board, R, C),
        corner(R, C).

    % ATTACKERS WIN: King is surrounded on all accessible sides.
    %   - Normal position : needs 4 attackers/hostile squares
    %   - Against 1 wall  : wall counts, needs 3 on remaining sides
    %   - Against a corner: wall counts twice, needs 2 on remaining sides

    king_captured(Board) :-
        find_king(Board, KR, KC),
        king_side_blocked(Board, KR, KC,  0,  1),   % right
        king_side_blocked(Board, KR, KC,  0, -1),   % left
        king_side_blocked(Board, KR, KC,  1,  0),   % down
        king_side_blocked(Board, KR, KC, -1,  0).   % up

    % A side is "blocked" if it is off the board (wall) …
    king_side_blocked(_Board, KR, KC, DR, DC) :-
        NR is KR + DR, NC is KC + DC,
        \+ in_bounds(NR, NC), !.
    % … or occupied by an attacker, the throne, or a corner
    king_side_blocked(Board, KR, KC, DR, DC) :-
        NR is KR + DR, NC is KC + DC,
        ( throne(NR, NC) -> true
        ; corner(NR, NC) -> true
        ; get_cell(Board, NR, NC, P), P \= e, belongs_to(P, attackers)
        ).

    % Unified game-over check — returns the winning side
    game_over(Board, Winner) :-
        ( king_escaped(Board)
        ->  Winner = defenders
        ; king_captured(Board)
        ->  Winner = attackers
        ; all_valid_moves(Board, defenders, [])
        ->  Winner = attackers               % defender has no moves → attacker wins
        ; all_valid_moves(Board, attackers, [])
        ->  Winner = defenders               % attacker has no moves → defender wins
        ).


    % ---------------------------------------------------------------
    %  DIFFICULTY LEVELS
    %  Depth used by Member 3's alpha-beta search.
    % ---------------------------------------------------------------

    difficulty_depth(easy,   1).
    difficulty_depth(medium, 3).
    difficulty_depth(hard,   5).


    % ---------------------------------------------------------------
    %  GAME CONTROLLER
    % ---------------------------------------------------------------

    % Entry point
    play :-
        nl,
        write('========================================'), nl,
        write('       HNEFATAFL  —  Viking Chess        '), nl,
        write('========================================'), nl,
        write('Choose your side:'), nl,
        write('  1) Attackers  (move first)'), nl,
        write('  2) Defenders'), nl,
        write('Enter 1 or 2: '),
        read(SideChoice),
        ( SideChoice =:= 1
        ->  HumanSide = attackers
        ;   HumanSide = defenders
        ),
        nl,
        write('Choose difficulty:  easy.  |  medium.  |  hard.'), nl,
        read(Diff),
        ( difficulty_depth(Diff, _)
        ->  initial_board(Board),
            nl, print_board(Board), nl,
            write('Enter moves as:  move(Row1, Col1, Row2, Col2).'), nl,
            write('(End each term with a full stop and press Enter.)'), nl,
            game_loop(Board, attackers, HumanSide, Diff)
        ;   write('Unrecognised difficulty. Please try again.'), nl,
            play
        ).

    % Main loop — alternates turns until game over
    game_loop(Board, Player, HumanSide, Diff) :-
        ( game_over(Board, Winner)
        ->  nl,
            write('========================================'), nl,
            format('  *** GAME OVER — ~w wins! ***~n', [Winner]),
            write('========================================'), nl
        ;   ( Player = HumanSide
            ->  human_turn(Board, Player, Diff, NewBoard)
            ;   computer_turn(Board, Player, Diff, NewBoard)
            ),
            opponent(Player, Next),
            game_loop(NewBoard, Next, HumanSide, Diff)
        ).

    % Human turn: read and validate input, then apply move
    human_turn(Board, Player, Diff, NewBoard) :-
        nl,
        format('--- YOUR TURN (~w) ---~n', [Player]),
        write('Enter move: move(R1, C1, R2, C2).'), nl,
        read(move(R1, C1, R2, C2)),
        ( apply_move(Board, Player, R1, C1, R2, C2, NewBoard)
        ->  nl, print_board(NewBoard)
        ;   write('Invalid move — please try again.'), nl,
            human_turn(Board, Player, Diff, NewBoard)
        ).

    % Computer turn: calls Member 3's best_move/4
    % Falls back to first legal move if M3 is not yet loaded
    computer_turn(Board, Player, Diff, NewBoard) :-
        nl,
        write('--- COMPUTER IS THINKING... ---'), nl,
        difficulty_depth(Diff, Depth),
        ( catch(
            best_move(Board, Player, Depth, move(R1, C1, R2, C2)),
            _,
            fail
        )
        ->  true
        ;   % Fallback: pick first available legal move
            all_valid_moves(Board, Player, [move(R1, C1, R2, C2) | _])
        ),
        format('Computer plays: (~w,~w) -> (~w,~w)~n', [R1, C1, R2, C2]),
        apply_move(Board, Player, R1, C1, R2, C2, NewBoard),
        nl, print_board(NewBoard).



    % ================================================================
    %  MEMBER 3 — AI (Alpha-Beta Pruning & Utility Function)
    % ================================================================

    % ---------------------------------------------------------------
    %  UTILITY FUNCTION
    %
    %  Evaluates the board from the DEFENDERS' perspective.
    %  A high positive score is good for defenders, high negative
    %  is good for attackers.
    %
    %  Components:
    %   1. King distance to nearest corner   (defenders want low distance)
    %   2. Attackers alive                   (defenders want fewer)
    %   3. Defenders alive                   (defenders want more)
    %   4. King mobility                     (defenders want more options)
    %   5. King adjacency to a corner        (huge bonus if 1 step away)
    %   6. King surrounded penalty           (danger signal)
    % ---------------------------------------------------------------

    manhattan_distance(R1, C1, R2, C2, Dist) :-
        Dist is abs(R1 - R2) + abs(C1 - C2).

    king_min_corner_distance(KingRow, KingCol, Min_Dist) :-
        findall(Distance, (
            corner(CornerRow, CornerCol),
            manhattan_distance(KingRow, KingCol, CornerRow, CornerCol, Distance)
        ), Distances),
        min_list(Distances, Min_Dist).

    % to count pieces of a given type
    count_pieces(Board, PieceType, Count) :-
        findall(1, (
            between(1, 11, Row), between(1, 11, Col),
            get_cell(Board, Row, Col, PieceType)
        ), Pieces),
        length(Pieces, Count).

    % How many squares can the king legally move to right now
    king_mobility(Board, KingRow, KingCol, Mob) :-
        findall(1, (
            between(1, 11, R), between(1, 11, C),
            valid_move(Board, defenders, KingRow, KingCol, R, C)
        ), Moves),
        length(Moves, Mob).

    % How many of the king's 4 orthogonal neighbors are hostile
    king_threat_level(Board, KingRow, KingCol, Threat) :-
        findall(1,(
            member((DeltaRow, DeltaCol), [(0,1), (0,-1), (1,0), (-1,0)]),
            NeighbourR is KingRow + DeltaRow, NeighbourC is KingCol + DeltaCol,
            (   \+ in_bounds(NeighbourR, NeighbourC)          % wall counts as hostile
            ;   throne(NeighbourR, NeighbourC)
            ;   corner(NeighbourR, NeighbourC)
            ;   (in_bounds(NeighbourR, NeighbourC),
                get_cell(Board, NeighbourR, NeighbourC, P),
                P \= e,
                belongs_to(P, attackers))
            )
        ), Threats),
        length(Threats, Threat).

    % Main evaluation — returns Score from defenders' perspective
    evaluate_board(Board, Score) :-
        % Terminal positions
        ( king_escaped(Board)  -> Score = 100000, ! ; true ),
        ( king_captured(Board) -> Score = -100000, ! ; true ),

        find_king(Board, KingR, KingC),

        % Measure how close the king is to escaping, Closer = better
        king_min_corner_distance(KingR, KingC, Dist),
        CornerPenalty is -Dist * 80, 

        % piece advantage, more defenders and fewer attackers is better
        count_pieces(Board, a, Attackers),
        count_pieces(Board, d, Defenders),
        PieceScore is (12 - Attackers) * 150      % each attacker removed = +150
                + Defenders * 80,              % each defender alive  = +80

        % King mobility: more options = better
        king_mobility(Board, KingR, KingC, Mob),
        MobScore is Mob * 30,

        % near-escape bonus (1 step from corner)
        ( Dist =:= 1
        -> NearEscapeBonus = 3000
    ;  NearEscapeBonus = 0
    ),


        % Threat penalty: being surrounded is bad
        king_threat_level(Board, KingR, KingC, Threat),
        ThreatPenalty is Threat * 150,

        AttackPressure is Threat * 120,

        % Main evaluation score
        Score is CornerPenalty 
        + PieceScore 
        + MobScore 
        + NearEscapeBonus 
        - ThreatPenalty
        + AttackPressure.

    % ---------------------------------------------------------------
    %  MOVE ORDERING
    %
    %  Sorting moves before the alpha-beta search 
    %  improves pruning efficiency
    %  Defenders: prefer moves that bring the king toward a corner
    %  Attackers: prefer moves that threaten the king
    %  All:       captures improve the heuristic
    % ---------------------------------------------------------------

    score_move(Board, Player, move(R1,C1,R2,C2), Score) :-
        apply_move(Board, Player, R1, C1, R2, C2, NewBoard),
        evaluate_board(NewBoard, Raw_Score),
        random_between(-2, -2, Noise),
        (Player = defenders -> Score is Raw_Score + Noise ; Score is -Raw_Score + Noise).

    order_moves(Board, Player, LegalMoves, OrderedMoves) :-
        maplist({Board, Player}/[Move, Score-Move]>>(
            ( catch(score_move(Board, Player, Move, Score), _, Score = 0) )
        ), LegalMoves, ScoredMoves),
        msort(ScoredMoves, SortedByScore),
        reverse(SortedByScore, BestFirstMoves),
        pairs_values(BestFirstMoves, OrderedMoves).

    %-----------------------------------------------------------------------------------
    % Try every possible move, assume both players played perfectly, and pick the best outcome.
    % simulates the game tree up to a certain depth, using alpha-beta pruning to skip 
    % unprofitable branches from a defenders' perspective (maximizing player).
    % Returns the best move found.
    %-----------------------------------------------------------------------------------

    % Base case: depth 0 or game over  evaluate board
    alpha_beta(Board, _Player, 0, _Alpha, _Beta, none, Score) :-
        !,
        evaluate_board(Board, Score).

    % if game is already over, return evaluation without looking for moves
    alpha_beta(Board, _Player, _Depth, _Alpha, _Beta, none, Score):-
        game_over(Board, _Winner),
        !,
        evaluate_board(Board, Score).

    %no moves available, evaluate as-is
    alpha_beta(Board, _Player, _Depth, _Alpha, _Beta, none, Score) :-
       evaluate_board(Board, Score).


    % defenders - maximizing player
    alpha_beta(Board, defenders, Depth, Alpha, Beta, BestMove, BestScore) :-
        !,
        all_valid_moves(Board, defenders, RawMoves),
        RawMoves \= [],
        ( order_moves(Board, defenders, RawMoves, Moves)
        -> true
        ;  Moves = RawMoves
        ),
        D1 is Depth - 1, % go one level deeper for the opponent
        max_score_loop(Board, Moves, D1, Alpha, Beta, none, -1000000, BestMove, BestScore). % assumes attacker responds optimally

    % attackers - minimizing player
    alpha_beta(Board, attackers, Depth, Alpha, Beta, BestMove, BestScore) :-
        !,
        all_valid_moves(Board, attackers, RawMoves),
        RawMoves \= [],
        ( order_moves(Board, attackers, RawMoves, Moves)
        -> true
        ;  Moves = RawMoves
        ),
        D1 is Depth - 1, 
        min_score_loop(Board, Moves, D1, Alpha, Beta, none, 1000000, BestMove, BestScore). % Assume defenders respond optimally

    max_score_loop(_Board, [], _Depth, _Alpha, _Beta, BestMove, BestScore, BestMove, BestScore):- !.

    max_score_loop(Board, [Move|Moves], Depth, Alpha, Beta,
                CurrBestMove, CurrBestScore,
                BestMove, BestScore) :-

        Move = move(R1,C1,R2,C2),

        ( catch(apply_move(Board, defenders, R1,C1,R2,C2, NewBoard), _, fail)
        -> opponent(defenders, NextPlayer),
        alpha_beta(NewBoard, NextPlayer, Depth, Alpha, Beta, _, ChildScore)
        ;  ChildScore = CurrBestScore
        ),

        ( ChildScore > CurrBestScore
        -> NewBestMove = Move, NewBestScore = ChildScore
        ;  NewBestMove = CurrBestMove, NewBestScore = CurrBestScore
        ),

        NewAlpha is max(Alpha, NewBestScore),

        ( NewAlpha >= Beta
        -> BestMove = NewBestMove, BestScore = NewBestScore
        ;  max_score_loop(Board, Moves, Depth, NewAlpha, Beta,
                        NewBestMove, NewBestScore,
                        BestMove, BestScore)
        ).

    min_score_loop(_Board, [], _Depth, _Alpha, _Beta,
                BestMove, BestScore,
                BestMove, BestScore) :- !.

    min_score_loop(Board, [Move|Rest], Depth, Alpha, Beta,
                CurrBestMove, CurrBestScore,
                BestMove, BestScore) :-

        Move = move(R1,C1,R2,C2),

        ( catch(apply_move(Board, attackers, R1,C1,R2,C2, NewBoard), _, fail)
        -> opponent(attackers, NextPlayer),
        alpha_beta(NewBoard, NextPlayer, Depth, Alpha, Beta, _, ChildScore)
        ;  ChildScore = CurrBestScore
        ),

        ( ChildScore < CurrBestScore
        -> NewBestMove = Move,
        NewBestScore = ChildScore
        ;  NewBestMove = CurrBestMove,
        NewBestScore = CurrBestScore
        ),

        NewBeta is min(Beta, NewBestScore),

        ( Alpha >= NewBeta
        -> BestMove = NewBestMove,
        BestScore = NewBestScore
        ;  min_score_loop(Board, Rest, Depth,
                        Alpha, NewBeta,
                        NewBestMove, NewBestScore,
                        BestMove, BestScore)
        ).

    %---------------------------------------------------------
    best_move(Board, Player, _Depth, move(R1,C1,R2,C2)) :-
        all_valid_moves(Board, Player, Moves),
        member(move(R1,C1,R2,C2), Moves),
        apply_move(Board, Player, R1,C1,R2,C2, NewBoard),
        game_over(NewBoard, Player),   % winning move found
        !.
    best_move(Board, Player, Depth, BestMove) :-
        alpha_beta(Board, Player, Depth, -1000000, 1000000, BestMove, _Score),
        BestMove \= none,
        !.

    % Last resort: pick any legal move (should never be needed)
    best_move(Board, Player, _Depth, BestMove) :-
        all_valid_moves(Board, Player, [BestMove|_]).

