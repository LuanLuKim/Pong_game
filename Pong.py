import math
import random
import sys
import time
from typing import Tuple

import pygame

# ==========================================
# CẤU HÌNH CƠ BẢN
# ==========================================
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 540
FPS = 60

# Màu sắc (RGB)
COLOR_BG = (15, 23, 42)        # Dark Blue Slate
COLOR_WHITE = (248, 250, 252)   # Off-white
COLOR_PADDLE_PLAYER = (59, 130, 246)  # Blue
COLOR_PADDLE_BOT = (239, 68, 68)     # Red
COLOR_BALL = (250, 204, 21)     # Yellow

# Thiết lập mức độ khó BOT
DIFFICULTY_PRESETS = {
    "EASY": {
        "BOT_SPEED": 3.0,
        "REACTION_TIME": 1,  # 400 ms
        "ERROR": 30.0,
        "DEAD_ZONE": 20.0,
        "TACTICS": False,
    },
    "NORMAL": {
        "BOT_SPEED": 5.0,
        "REACTION_TIME": 0.7,  # 300 ms
        "ERROR": 25.0,
        "DEAD_ZONE": 15.0,
        "TACTICS": True,
    },
    "HARD": {
        "BOT_SPEED": 7.0,
        "REACTION_TIME": 0.50,  # 100 ms
        "ERROR": 20.0,
        "DEAD_ZONE": 10.0,
        "TACTICS": True,
    },
    "INSANE": {
        "BOT_SPEED": 9.0,
        "REACTION_TIME": 0.3,   # 10 ms
        "ERROR": 10.0,
        "DEAD_ZONE": 5,
        "TACTICS": True,
    },
}

# Chọn độ khó mặc định ở đây: "EASY", "NORMAL", "HARD", "INSANE"
BOT_LEVEL = "NORMAL"


class Paddle:
    """Lớp quản lý vợt bóng (Paddle)."""

    def __init__(self, x: float, y: float, width: int = 15, height: int = 100, is_BOT: bool = False):
        self.width = width
        self.height = height
        self.rect = pygame.Rect(x, y, self.width, self.height)
        self.is_BOT = is_BOT
        self.speed = 8.0  # Tốc độ di chuyển người chơi

    @property
    def center_y(self) -> float:
        return self.rect.centery

    def move(self, dy: float) -> None:
        """Di chuyển vợt và giữ không đi ra ngoài màn hình."""
        self.rect.y += int(dy)
        self.clamp()

    def clamp(self) -> None:
        """Giữ vợt trong giới hạn màn hình."""
        if self.rect.top < 0:
            self.rect.top = 0
        if self.rect.bottom > SCREEN_HEIGHT:
            self.rect.bottom = SCREEN_HEIGHT

    def draw(self, surface: pygame.Surface) -> None:
        color = COLOR_PADDLE_BOT if self.is_BOT else COLOR_PADDLE_PLAYER
        pygame.draw.rect(surface, color, self.rect, border_radius=4)


class Ball:
    """Lớp quản lý quả bóng và vật lý va chạm."""

    def __init__(self, size: int = 14):
        self.size = size
        self.rect = pygame.Rect(0, 0, self.size, self.size)
        self.vx = 0.0
        self.vy = 0.0
        self.speed = 7.0
        self.max_speed = 16.0
        self.reset(to_right=True)

    def reset(self, to_right: bool = True) -> None:
        """Đặt bóng về giữa màn hình với góc phát ngẫu nhiên."""
        self.rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.speed = 7.0
        angle = random.uniform(-math.pi / 4, math.pi / 4)  # -45 đến +45 độ
        direction = 1 if to_right else -1

        self.vx = direction * self.speed * math.cos(angle)
        self.vy = self.speed * math.sin(angle)

    def update(self) -> None:
        """Cập nhật vị trí bóng và kiểm tra nảy tường trên/dưới."""
        self.rect.x += int(self.vx)
        self.rect.y += int(self.vy)

        # Nảy tường trên / dưới
        if self.rect.top <= 0:
            self.rect.top = 0
            self.vy = abs(self.vy)
        elif self.rect.bottom >= SCREEN_HEIGHT:
            self.rect.bottom = SCREEN_HEIGHT
            self.vy = -abs(self.vy)

    def handle_paddle_collision(self, paddle: Paddle) -> bool:
        """
        Xử lý va chạm với vợt.
        Góc bật phụ thuộc vào điểm va chạm trên vợt.
        """
        if not self.rect.colliderect(paddle.rect):
            return False

        # Tăng tốc độ bóng nhẹ sau mỗi lần đỡ
        self.speed = min(self.speed * 1.05, self.max_speed)

        # Tính toán điểm chạm tương đối (-1: ở mép trên, 0: ở giữa, 1: ở mép dưới)
        relative_intersect_y = (self.rect.centery - paddle.center_y) / (paddle.height / 2.0)
        relative_intersect_y = max(-1.0, min(1.0, relative_intersect_y))

        # Góc nảy tối đa: 60 độ (pi / 3)
        max_bounce_angle = math.pi / 3
        bounce_angle = relative_intersect_y * max_bounce_angle

        # Đổi hướng bóng ra khỏi vợt
        if paddle.rect.centerx < SCREEN_WIDTH // 2:  # BOT (Bên trái)
            self.vx = self.speed * math.cos(bounce_angle)
            self.rect.left = paddle.rect.right  # Tránh dính bóng vào vợt
        else:  # Người chơi (Bên phải)
            self.vx = -self.speed * math.cos(bounce_angle)
            self.rect.right = paddle.rect.left  # Tránh dính bóng vào vợt

        self.vy = self.speed * math.sin(bounce_angle)
        return True

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.ellipse(surface, COLOR_BALL, self.rect)


class ComputerBOT:
    """
    BOT thông minh:
    - Phản ứng theo chu kỳ (Reaction time).
    - Mô phỏng nảy tường để dự đoán Y.
    - Tạo sBOT số cố định theo chu kỳ dự đoán (không rung).
    - Có Dead zone khi ở gần mục tiêu.
    - Có chiến thuật nhắm vào góc xa vị trí người chơi.
    """

    def __init__(self, paddle: Paddle, difficulty_config: dict):
        self.paddle = paddle
        self.speed = difficulty_config["BOT_SPEED"]
        self.reaction_time = difficulty_config["REACTION_TIME"]
        self.max_error = difficulty_config["ERROR"]
        self.dead_zone = difficulty_config["DEAD_ZONE"]
        self.use_tactics = difficulty_config["TACTICS"]

        self.target_y = SCREEN_HEIGHT / 2.0
        self.current_error = 0.0
        self.last_update_time = 0.0

    def predict_impact_y(self, ball: Ball, target_x: float) -> float:
        """
        Mô phỏng đường đi của bóng bao gồm các lần nảy tường
        để tính điểm bóng chạm cột X của BOT.
        """
        # Nếu bóng đang bay sang hướng ngược lại (hướng về phía Player)
        if ball.vx >= 0:
            return SCREEN_HEIGHT / 2.0  # Quay về vị trí giữa phòng thủ

        sim_x = float(ball.rect.centerx)
        sim_y = float(ball.rect.centery)
        sim_vx = ball.vx
        sim_vy = ball.vy

        time_to_reach = (target_x - sim_x) / sim_vx
        future_y = sim_y + sim_vy * time_to_reach

        # Tính toán nảy tường trên/dưới bằng phép chiếu đối xứng (Modulo Reflection)
        ball_radius = ball.size / 2.0
        min_y = ball_radius
        max_y = SCREEN_HEIGHT - ball_radius
        usable_height = max_y - min_y

        if usable_height <= 0:
            return SCREEN_HEIGHT / 2.0

        shifted_y = future_y - min_y
        cycle = 2 * usable_height
        mod_y = shifted_y % cycle
        if mod_y < 0:
            mod_y += cycle

        if mod_y > usable_height:
            final_y = 2 * usable_height - mod_y
        else:
            final_y = mod_y

        return final_y + min_y

    def update(self, ball: Ball, player_paddle: Paddle, current_time: float) -> None:
        """Cập nhật mục tiêu và di chuyển BOT."""

        # 1. Cập nhật dự đoán mục tiêu dựa trên Reaction Time
        if current_time - self.last_update_time >= self.reaction_time:
            self.last_update_time = current_time

            # Dự đoán vị trí bóng sẽ đến
            predicted_y = self.predict_impact_y(ball, self.paddle.rect.centerx)

            # Tạo sBOT số mới duy nhất 1 lần cho chu kỳ này (không giật rung)
            if self.max_error > 0:
                self.current_error = random.uniform(-self.max_error, self.max_error)
            else:
                self.current_error = 0.0

            # Chiến thuật chọn điểm đánh gây khó cho người chơi
            tactical_offset = 0.0
            if self.use_tactics and ball.vx < 0:
                # Nếu người chơi đang đứng ở nửa trên, BOT cố đánh bóng xuống nửa dưới
                if player_paddle.center_y < SCREEN_HEIGHT / 2:
                    tactical_offset = -self.paddle.height * 0.35
                else:  # Ngược lại, đánh bóng lên nửa trên
                    tactical_offset = self.paddle.height * 0.35

            self.target_y = predicted_y + self.current_error + tactical_offset

        # 2. Điều khiển di chuyển dựa trên Dead Zone
        diff = self.target_y - self.paddle.center_y

        # Nếu độ lệch nằm ngoài Dead Zone mới di chuyển
        if abs(diff) > self.dead_zone:
            if diff > 0:
                move_step = min(self.speed, diff)
                self.paddle.move(move_step)
            else:
                move_step = min(self.speed, abs(diff))
                self.paddle.move(-move_step)


class Game:
    """Lớp điều khiển chính của trò chơi Pong."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(f"Pong Singleplayer - BOT [{BOT_LEVEL}]")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("monospace", 36, bold=True)
        self.small_font = pygame.font.SysFont("sans-serif", 18)

        # Khởi tạo thực thể
        self.BOT_paddle = Paddle(x=25, y=SCREEN_HEIGHT // 2 - 50, is_BOT=True)
        self.player_paddle = Paddle(x=SCREEN_WIDTH - 40, y=SCREEN_HEIGHT // 2 - 50, is_BOT=False)
        self.ball = Ball()

        config = DIFFICULTY_PRESETS.get(BOT_LEVEL, DIFFICULTY_PRESETS["NORMAL"])
        self.BOT = ComputerBOT(self.BOT_paddle, config)

        self.score_BOT = 0
        self.score_player = 0
        
        self.pause = False  # Biến tạm dừng game

    def handle_input(self) -> bool:
        """Xử lý sự kiện bàn phím và thoát game."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.KEYDOWN:
                
                if event.key == pygame.K_1:
                    self.set_difficulty("EASY")
                elif event.key == pygame.K_2:
                    self.set_difficulty("NORMAL")
                elif event.key == pygame.K_3:
                    self.set_difficulty("HARD")
                elif event.key == pygame.K_4:
                    self.set_difficulty("INSANE")
                    
                if event.key == pygame.K_SPACE:
                    self.pause = not self.pause  # Chuyển trạng thái tạm dừng

        keys = pygame.key.get_pressed()
        # Người chơi di chuyển trực tiếp (không quán tính/ma sát theo yêu cầu)
        if keys[pygame.K_UP]:
            self.player_paddle.move(-self.player_paddle.speed)
        if keys[pygame.K_DOWN]:
            self.player_paddle.move(self.player_paddle.speed)

        return True
    
    def set_difficulty(self, level: str) -> None:
        global BOT_LEVEL
        BOT_LEVEL = level
        config = DIFFICULTY_PRESETS.get(BOT_LEVEL, DIFFICULTY_PRESETS[level])
        self.BOT = ComputerBOT(self.BOT_paddle, config)
        
        self.ball.reset(to_right=True)
        self.score_BOT = 0
        self.score_player = 0

    def update(self) -> None:
        """Cập nhật trạng thái bóng, điểm số và BOT."""
        current_time = time.time()

        # Cập nhật bóng & BOT
        self.ball.update()
        self.BOT.update(self.ball, self.player_paddle, current_time)

        # Kiểm tra va chạm với vợt
        self.ball.handle_paddle_collision(self.BOT_paddle)
        self.ball.handle_paddle_collision(self.player_paddle)

        # Kiểm tra ghi điểm
        if self.ball.rect.left <= 0:
            # Player ghi điểm
            self.score_player += 1
            self.ball.reset(to_right=False)
        elif self.ball.rect.right >= SCREEN_WIDTH:
            # BOT ghi điểm
            self.score_BOT += 1
            self.ball.reset(to_right=True)

    def draw(self) -> None:
        """Vẽ toàn bộ thành phần lên màn hình."""
        self.screen.fill(COLOR_BG)

        # Vẽ đường nét đứt ở giữa sân
        for y in range(0, SCREEN_HEIGHT, 20):
            if y % 40 == 0:
                pygame.draw.rect(
                    self.screen,
                    (51, 65, 85),
                    (SCREEN_WIDTH // 2 - 2, y, 4, 20),
                )

        # Vẽ Vợt & Bóng
        self.BOT_paddle.draw(self.screen)
        self.player_paddle.draw(self.screen)
        self.ball.draw(self.screen)

        # Vẽ điểm số
        score_surface = self.font.render(
            f"{self.score_BOT}   {self.score_player}", True, COLOR_WHITE
        )
        score_rect = score_surface.get_rect(center=(SCREEN_WIDTH // 2, 40))
        self.screen.blit(score_surface, score_rect)

        # Hiển thị độ khó BOT ở góc
        diff_text = self.small_font.render(f"BOT Level: {BOT_LEVEL}", True, (148, 163, 184))
        self.screen.blit(diff_text, (20, SCREEN_HEIGHT - 30))

        pygame.display.flip()

    def run(self) -> None:
        """Vòng lặp chính của trò chơi (60 FPS)."""
        running = True
        while running:
            running = self.handle_input()
            if not self.pause:
                self.update()
            self.draw()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


if __name__ == "__mBOTn__":
    game = Game()
    game.run()
