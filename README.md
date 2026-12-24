# Hnefatafl: Viking Chess
 
Human vs. computer Hnefatafl on an 11×11 board. The game logic and AI are written in Prolog, the interface in Python with Pygame, and PySwip connects the two.
 
![Gameplay demo](assets/viking_chess_demo.gif)
 
## How it works
 
- The board is a list of lists, with Prolog rules for legal moves, captures and win conditions.
- The computer picks moves with alpha-beta pruning and a utility function that weighs the king's distance to a corner, piece counts, king mobility and threats to the king.
- You can play either side, on Easy, Medium or Hard.
 
## Project structure
 
```
.
├── assets/       
│   ├── attacker.png
│   ├── defender.png
│   ├── king.png
│   └── viking_chess_demo.gif
├── gui.py      
├── hnefatafl.pl    
├── requirements.txt
└── README.md
```
 
## How to run
 
Install [SWI-Prolog](https://www.swi-prolog.org/Download.html) first (pip does not install it), then from the project folder:
 
```bash
pip install -r requirements.txt
python gui.py
```
 
Click a piece, then click its destination. `Esc` pauses, `R` returns to the menu, `Q` quits.
 
## Team
 
- **Game logic and AI:** Laila Shawky, Basmala El-Batran, Malak Salem
- **GUI:** Jumanah Rushdi
 
## Credits
 
Chess piece sprites by [dsphynx](https://dsphynx.itch.io/chess-pieces-16x16).
 
---
Made for our Artificial Intelligence course (CS361), Faculty of Computing and AI, Cairo University.
 
