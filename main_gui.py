"""
Math Adventure - Full pygame game implementing OOP concepts for UAS PBO.
Requirements: Python 3.8+, pygame
Run: python math_adventure.py
"""

import pygame
import random
import json
import os
from pygame import mixer
pygame.init()

# ----------------------------
# Config
# ----------------------------
WIDTH, HEIGHT = 800, 600
FPS = 60
ASSET_DIR = "assets"
LEADERBOARD_FILE = "leaderboard.json"
SAVE_FILE = "savegame.json"

# Utility to load sound safely
def load_sound(name):
    path = os.path.join(ASSET_DIR, name)
    if os.path.exists(path):
        return mixer.Sound(path)
    return None

# ----------------------------
# Colors & fonts
# ----------------------------
WHITE = (255,255,255)
BLACK = (0,0,0)
RED = (200,50,50)
GREEN = (50,200,50)
YELLOW = (240,230,140)

FONT = pygame.font.SysFont("dejavusans", 20)
BIGFONT = pygame.font.SysFont("dejavusans", 36)

# ----------------------------
# Sounds (optional)
# ----------------------------
mixer.init()
bg_music = os.path.join(ASSET_DIR, "bg_music.mp3")
if os.path.exists(bg_music):
    mixer.music.load(bg_music)
    mixer.music.set_volume(0.5)
    mixer.music.play(-1)

SND_CORRECT = load_sound("correct.wav")
SND_WRONG = load_sound("wrong.wav")
SND_HIT = load_sound("hit.wav")
SND_LEVELUP = load_sound("levelup.wav")

# ----------------------------
# Helper functions
# ----------------------------
def draw_text(surface, text, pos, font=FONT, color=WHITE):
    img = font.render(text, True, color)
    surface.blit(img, pos)

def save_leaderboard(data):
    try:
        with open(LEADERBOARD_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print("Failed to save leaderboard:", e)

def load_leaderboard():
    if os.path.exists(LEADERBOARD_FILE):
        try:
            with open(LEADERBOARD_FILE, "r") as f:
                return json.load(f)
        except:
            return []
    return []

# ----------------------------
# OOP: Entity base class (encapsulation)
# ----------------------------
class Entity:
    def __init__(self, name, hp):
        self.__name = name
        self.__hp = hp
        self.__max_hp = hp

    def get_name(self):
        return self.__name

    def set_name(self, name):
        self.__name = name

    def get_hp(self):
        return self.__hp

    def get_max_hp(self):
        return self.__max_hp

    def is_alive(self):
        return self.__hp > 0

    def take_damage(self, dmg):
        self.__hp = max(0, self.__hp - dmg)

    def heal(self, amount):
        self.__hp = min(self.__max_hp, self.__hp + amount)

# ----------------------------
# Player class
# ----------------------------
class Player(Entity):
    def __init__(self, name):
        super().__init__(name, 100)
        self.__exp = 0
        self.__level = 1
        self.__attack = 20
        self.__potions = 3

    # getters (encapsulation)
    def get_level(self): return self.__level
    def get_exp(self): return self.__exp
    def get_attack(self): return self.__attack
    def get_potions(self): return self.__potions

    def use_potion(self):
        if self.__potions > 0:
            self.__potions -= 1
            self.heal(40)
            return True
        return False

    def gain_exp(self, amount):
        self.__exp += amount
        # simple level up: every 100 exp
        if self.__exp >= 100:
            self.__exp -= 100
            self.__level += 1
            self.__attack += 5
            # increase max hp
            # hacky: directly set protected attribute via heal to adjust max (not ideal but simple)
            cur_hp = self.get_hp()
            # new max hp increase
            new_max = self.get_max_hp() + 10
            # set via private hack: (we don't expose setter intentionally)
            # For clarity in report: this is controlled encapsulation via class methods
            self._Entity__max_hp = new_max
            self.heal(9999)
            if SND_LEVELUP:
                SND_LEVELUP.play()

    def attack_enemy(self, enemy):
        # attack depends on level and randomness
        base = self.__attack + (self.__level - 1) * 3
        dmg = random.randint(int(base*0.8), int(base*1.2))
        enemy.take_damage(dmg)
        return dmg

# ----------------------------
# Enemy parent class
# ----------------------------
class Enemy(Entity):
    def __init__(self, name, hp, difficulty=1):
        super().__init__(name, hp)
        self.__difficulty = difficulty

    def get_difficulty(self): return self.__difficulty

    def generate_question(self):
        # polymorphism: overridden in subclasses
        return ("", 0)

    def on_defeat(self):
        # default reward
        return 30  # exp

# ----------------------------
# Specific enemies (inheritance + polymorphism)
# ----------------------------
class Goblin(Enemy):
    def __init__(self):
        super().__init__("Goblin", 30, difficulty=1)

    def generate_question(self):
        a = random.randint(1,12)
        b = random.randint(1,12)
        text = f"{a} + {b} = ?"
        return (text, a + b)

    def on_defeat(self):
        return 30

class Orc(Enemy):
    def __init__(self):
        super().__init__("Orc", 50, difficulty=2)

    def generate_question(self):
        a = random.randint(2,12)
        b = random.randint(2,12)
        text = f"{a} x {b} = ?"
        return (text, a * b)

    def on_defeat(self):
        return 60

class Dragon(Enemy):
    def __init__(self):
        super().__init__("Dragon", 90, difficulty=3)

    def generate_question(self):
        a = random.randint(5,20)
        b = random.randint(2,12)
        c = random.randint(1,10)
        text = f"{a} x {b} - {c} = ?"
        return (text, a*b - c)

    def on_defeat(self):
        return 120

class Boss(Enemy):
    def __init__(self):
        super().__init__("Ancient Boss", 180, difficulty=4)

    def generate_question(self):
        a = random.randint(10,30)
        b = random.randint(2,15)
        c = random.randint(1,15)
        # mixed operators
        text = f"({a} + {b}) x {c} = ?"
        return (text, (a+b)*c)

    def on_defeat(self):
        return 300

# ----------------------------
# Game class (controller)
# ----------------------------
class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Math Adventure")
        self.clock = pygame.time.Clock()
        self.running = True

        self.player = Player("")
        self.current_enemy = None
        self.state = "name_input"  # name_input, menu, playing, question, victory, gameover
        self.message = ""
        self.input_text = ""
        self.question = ""
        self.answer = None
        self.feedback = ""
        self.exp_gained = 0

        # progression
        self.stage = 1
        self.enemies_defeated = 0

        # load leaderboard
        self.leaderboard = load_leaderboard()

    def spawn_enemy_for_stage(self):
        # choose enemy based on stage
        if self.stage < 3:
            self.current_enemy = Goblin()
        elif self.stage < 5:
            self.current_enemy = Orc()
        elif self.stage < 7:
            self.current_enemy = Dragon()
        else:
            self.current_enemy = Boss()
        self.question, self.answer = self.current_enemy.generate_question()

    def handle_answer(self, user_input):
        try:
            val = int(user_input.strip())
        except:
            val = None
        if val is None:
            self.feedback = "Masukkan angka!"
            if SND_WRONG: SND_WRONG.play()
            self.player.take_damage(10)
        elif val == self.answer:
            self.feedback = "Jawaban benar!"
            if SND_CORRECT: SND_CORRECT.play()
            dmg = self.player.attack_enemy(self.current_enemy)
            self.message = f"Anda menyerang dan memberi {dmg} damage!"
        else:
            self.feedback = "Salah!"
            if SND_WRONG: SND_WRONG.play()
            # enemy counterattack
            self.player.take_damage(15)

        # check enemy death
        if not self.current_enemy.is_alive():
            exp = self.current_enemy.on_defeat()
            self.player.gain_exp(exp)
            self.enemies_defeated += 1
            self.exp_gained = exp
            self.message = f"Musuh dikalahkan! +{exp} EXP"
            self.stage += 1
            if SND_HIT: SND_HIT.play()
            self.state = "victory"
        else:
            # get new question
            self.question, self.answer = self.current_enemy.generate_question()

        # check player death
        if not self.player.is_alive():
            self.state = "gameover"

    def save_score(self, name, score):
        self.leaderboard.append({"name": name, "score": score})
        # sort desc
        self.leaderboard = sorted(self.leaderboard, key=lambda x: x["score"], reverse=True)[:10]
        save_leaderboard(self.leaderboard)

    def draw_hud(self):
        # player hp bar
        p_hp = self.player.get_hp()
        p_max = self.player.get_max_hp()
        hp_ratio = p_hp / p_max
        pygame.draw.rect(self.screen, RED, (20,20,300,20))
        pygame.draw.rect(self.screen, GREEN, (20,20,int(300*hp_ratio),20))
        draw_text(self.screen, f"HP: {p_hp}/{p_max}", (330,18))
        draw_text(self.screen, f"Level: {self.player.get_level()}  EXP: {self.player.get_exp()}/100", (20,50))
        draw_text(self.screen, f"Potions: {self.player.get_potions()}", (300,50))
        draw_text(self.screen, f"Stage: {self.stage}  Enemies defeated: {self.enemies_defeated}", (20,80))

    def main_loop(self):
        while self.running:
            self.clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

                if event.type == pygame.KEYDOWN:
                    if self.state == "name_input":
                        if event.key == pygame.K_BACKSPACE:
                            self.input_text = self.input_text[:-1]
                        elif event.key == pygame.K_RETURN:
                            if self.input_text.strip():
                                self.player.set_name(self.input_text.strip())
                                self.state = "menu"
                                self.input_text = ""
                        else:
                            if len(self.input_text) < 20 and event.unicode.isalnum() or event.unicode == " ":
                                self.input_text += event.unicode
                    elif self.state == "menu":
                        if event.key == pygame.K_RETURN:
                            self.state = "playing"
                            self.spawn_enemy_for_stage()
                        elif event.key == pygame.K_l:
                            self.state = "leaderboard"
                    elif self.state == "playing":
                        if event.key == pygame.K_p:
                            used = self.player.use_potion()
                            self.feedback = "Potion digunakan" if used else "Tidak ada potion!"
                        elif event.key == pygame.K_RETURN:
                            # open question prompt
                            self.state = "question"
                            self.input_text = ""
                        elif event.key == pygame.K_s:
                            # save score quick (as demo)
                            score = self.player.get_level()*100 + self.enemies_defeated*50
                            self.save_score(self.player.get_name(), score)
                    elif self.state == "question":
                        if event.key == pygame.K_BACKSPACE:
                            self.input_text = self.input_text[:-1]
                        elif event.key == pygame.K_RETURN:
                            self.handle_answer(self.input_text)
                            self.input_text = ""
                        else:
                            if event.unicode.isdigit() or (event.unicode == "-" and len(self.input_text)==0):
                                self.input_text += event.unicode
                    elif self.state in ("victory", "gameover"):
                        if event.key == pygame.K_RETURN:
                            if self.state == "victory":
                                # spawn next enemy and continue
                                self.spawn_enemy_for_stage()
                                self.state = "playing"
                            else:
                                # save score
                                score = self.player.get_level()*100 + self.enemies_defeated*50
                                self.save_score(self.player.get_name(), score)
                                self.running = False
                    elif self.state == "leaderboard":
                        if event.key == pygame.K_ESCAPE:
                            self.state = "menu"

            # draw
            self.screen.fill((30,30,60))
            if self.state == "name_input":
                draw_text(self.screen, "MATH ADVENTURE", (300,120), BIGFONT)
                draw_text(self.screen, "Masukkan nama Anda:", (300,200))
                # input box
                pygame.draw.rect(self.screen, WHITE, (250,250,300,40), 2)
                draw_text(self.screen, self.input_text, (255,254))
                draw_text(self.screen, "Tekan Enter untuk konfirmasi", (300,320))
            elif self.state == "menu":
                draw_text(self.screen, "MATH ADVENTURE", (300,120), BIGFONT)
                draw_text(self.screen, "Tekan Enter untuk mulai", (300,200))
                draw_text(self.screen, "Tekan L untuk melihat leaderboards", (300,240))
                draw_text(self.screen, "Saat bermain: P = potion, Enter = jawab soal, S = simpan score demo", (120,280))
            elif self.state == "playing":
                self.draw_hud()
                if self.current_enemy:
                    draw_text(self.screen, f"Musuh: {self.current_enemy.get_name()}  HP: {self.current_enemy.get_hp()}", (20,140))
                    draw_text(self.screen, f"Soal (tekan Enter untuk jawab): {self.question}", (20,180))
                    draw_text(self.screen, f"Feedback: {self.feedback}", (20,220))
            elif self.state == "question":
                self.draw_hud()
                draw_text(self.screen, f"Musuh: {self.current_enemy.get_name()}  HP: {self.current_enemy.get_hp()}", (20,140))
                draw_text(self.screen, f"Jawab: {self.question}", (20,180))
                # input box
                pygame.draw.rect(self.screen, WHITE, (20,220,200,30), 2)
                draw_text(self.screen, self.input_text, (25,224))
            elif self.state == "victory":
                draw_text(self.screen, "Musuh Dikalahkan!", (300,200), BIGFONT, YELLOW)
                draw_text(self.screen, self.message, (300,260))
                draw_text(self.screen, "Tekan Enter untuk melanjutkan", (300,320))
            elif self.state == "gameover":
                draw_text(self.screen, "GAME OVER", (320,200), BIGFONT, RED)
                draw_text(self.screen, f"Enemies defeated: {self.enemies_defeated}", (320,260))
                draw_text(self.screen, "Tekan Enter untuk keluar dan menyimpan score", (260,320))
            elif self.state == "leaderboard":
                draw_text(self.screen, "LEADERBOARD", (320,60), BIGFONT)
                y = 140
                for i, row in enumerate(self.leaderboard):
                    draw_text(self.screen, f"{i+1}. {row['name']} - {row['score']}", (260,y))
                    y += 30
                draw_text(self.screen, "Tekan ESC untuk kembali", (300, y+20))

            pygame.display.flip()

        pygame.quit()


# ----------------------------
# Run the game
# ----------------------------
if __name__ == "__main__":
    game = Game()
    game.main_loop()
