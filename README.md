# Pong Singleplayer - AI

A single-player classic Pong game built with Python and Pygame, featuring an predictive and simple BOT opponent with multiple difficulty levels.

## 🎮 Features
* **Single-player Gameplay**: Play against a customizable BOT.
* **Dynamic BOT Opponent**: Using predictive physics (modulo reflection) to calculate the ball's trajectory, simulating human reaction times, and utilizing tactical targeting.
* **Adjustable Difficulty**: Switch between 4 difficulty levels on the fly during gameplay:
  * `1`: **EASY** - Slower with high error margins.
  * `2`: **NORMAL** - Balanced with tactics enabled.
  * `3`: **HARD** - Fast with quick reaction times.
  * `4`: **INSANE** - Near-instant reaction and extreme precision.
    (Still trying to balance the BOT for a more enjoyable game)
* **Pause Functionality**: Easily pause and resume the game at any time.

## 🛠️ Requirements
* Python 3.x
* Pygame

## 🚀 Installation & Setup
1. Clone or download this repository.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the game:
   ```bash
   python main.py
   ```
*(Note: Save the provided game code as `main.py` in the same directory)*

## ⌨️ Controls
* **Move Up**: `UP Arrow`
* **Move Down**: `DOWN Arrow`
* **Change Difficulty**: `1`, `2`, `3`, `4`
* **Pause / Resume**: `SPACE`
