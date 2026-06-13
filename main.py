import pygame
import sys
import csv
import os
import random  # Added for random bubble positioning and movement

# Initialize Pygame
pygame.init()

# Initialize the mixer and load the new funny cartoon background music
pygame.mixer.init()
try:
    pygame.mixer.music.load("cartoon_underwater.mp3")  # Updated to the new funny track
    pygame.mixer.music.play(-1)  # Keeps looping forever
    pygame.mixer.music.set_volume(0.4) 
except pygame.error as e:
    print(f"Warning: Could not load background music! Error: {e}")

# =========================================================================
# NEW: LOAD  TOUCH SOUND EFFECT (SFX)
win_sound = None
try:
    # Looks for a sound file named touch.mp3 or touch.mp3 in your folder
    win_sound = pygame.mixer.Sound("touch.mp3")  # Updated to the new sound effect
    win_sound.set_volume(0.6)  # Set crisp sound volume
except pygame.error as e:
    print(f"Warning: Could not load touch.mp3 sound effect! Error: {e}")
# =========================================================================

# Screen dimensions
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Snake Adventure Quest: Levels 1-10")

# =========================================================================
# PERFECT INITIAL SPAWN POSITION FOR THE WIDE CORRIDORS
# =========================================================================
player_width = 100
player_height = 100
player_x = 30   
player_y = 120  
player_speed = 3 

# =========================================================================
# LOAD SPRITE FRAMES FOR THE ACTION ANIMATION LOOP
# =========================================================================
animation_frames = []
try:
    for i in range(4):
        img_file = f"sprite_{i}.png"
        loaded_img = pygame.image.load(img_file).convert_alpha()
        scaled_img = pygame.transform.scale(loaded_img, (player_width, player_height))
        animation_frames.append(scaled_img)
except pygame.error as e:
    print(f"Warning: Could not load animation sprites! Error: {e}")
    animation_frames = []

# =========================================================================
# LOAD SINGLE BACKGROUND IMAGE FOR ALL LEVELS
# =========================================================================
shared_background = None
bg_file = "background_1.png"

if os.path.exists(bg_file):
    try:
        loaded_bg = pygame.image.load(bg_file).convert()
        # Scale image to perfectly match the full window resolution
        shared_background = pygame.transform.scale(loaded_bg, (SCREEN_WIDTH, SCREEN_HEIGHT))
    except pygame.error as e:
        print(f"Warning: Could not load {bg_file}! Error: {e}")
else:
    print(f"Warning: {bg_file} not found. Using fallback colors instead.")
# =========================================================================

# =========================================================================
# NEW: UNDERWATER BUBBLE PARTICLE SYSTEM
# =========================================================================
class Bubble:
    def __init__(self):
        self.reset(start_at_bottom=False)

    def reset(self, start_at_bottom=True):
        self.radius = random.randint(2, 7)  # Random bubble size
        self.x = random.randint(0, SCREEN_WIDTH)
        # Distribute initially across screen, but new ones spawn at the bottom
        self.y = random.randint(SCREEN_HEIGHT, SCREEN_HEIGHT + 100) if start_at_bottom else random.randint(0, SCREEN_HEIGHT)
        self.speed_y = random.uniform(0.8, 2.5)  # Rising speed
        self.sway_speed = random.uniform(0.02, 0.05)  # How fast it sways left/right
        self.sway_amount = random.uniform(0.5, 1.5)  # How far it sways
        self.angle = random.uniform(0, 360)

    def update(self):
        self.y -= self.speed_y  # Rise up
        self.angle += self.sway_speed
        # Apply sine wave movement for a natural swaying effect
        import math
        self.x += math.sin(self.angle) * self.sway_amount

        # Reset bubble to bottom if it goes off the top of the screen
        if self.y + self.radius < 0:
            self.reset(start_at_bottom=True)

    def draw(self, surface):
        # Create a tiny surface to support a semi-transparent bubble ring
        bubble_surface = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        # Draw bubble outline (white with 160 alpha transparency)
        pygame.draw.circle(bubble_surface, (255, 255, 255, 160), (self.radius, self.radius), self.radius, 1)
        # Draw subtle inner shine dot
        if self.radius > 4:
            pygame.draw.circle(bubble_surface, (255, 255, 255, 200), (self.radius - 2, self.radius - 2), 1)
        
        surface.blit(bubble_surface, (int(self.x - self.radius), int(self.y - self.radius)))

# Generate a collection of 40 active bubble particles
bubbles_list = [Bubble() for _ in range(40)]
# =========================================================================

# Colors
WALL_BROWN = (139, 69, 19)
WALL_LINE = (101, 50, 14)
PORTAL_GOLD = (255, 215, 0)
PORTAL_GLOW = (255, 165, 0)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# Fallback flat color profiles if asset image is missing
level_colors = {
    i: (173, 216, 230) for i in range(1, 11)
}

# Clock
clock = pygame.time.Clock()
FPS = 60

# Game variables
current_level = 1
max_level = 10
game_over = False
snake_dir = "RIGHT" 

# Tail tracking 
snake_history = []
max_tail_length = 25  

# Goal
goal_rect = pygame.Rect(700, 500, 50, 50)
portal_animation_timer = 0


# =========================================================================
# DYNAMIC MAP SCALER: SHIFT CORRIDORS & SHORTEN WALLS
# =========================================================================
level_walls = {}

for lvl in range(1, max_level + 1):
    level_walls[lvl] = []
    filename = f"level{lvl}.csv"
    
    if os.path.exists(filename):
        with open(filename, mode='r') as file:
            reader = csv.reader(file)
            for row in reader:
                if not row or row[0].startswith('#'):  
                    continue
                try:
                    orig_x = int(row[0].strip())
                    orig_y = int(row[1].strip())
                    orig_w = int(row[2].strip())
                    orig_h = int(row[3].strip())
                    
                    # 1. Spreads vertical barriers horizontally to make wide walking corridors
                    if orig_x == 100:
                        orig_x = 160
                    elif orig_x == 200:
                        orig_x = 260
                    elif orig_x == 300:
                        orig_x = 380
                    elif orig_x == 500:
                        orig_x = 550
                    elif orig_x == 550:
                        orig_x = 590

                    # 2. SHORTEN LONG WALL BARRIERS: Cuts their lengths so there are huge walkthrough gaps!
                    if orig_h >= 400:
                        orig_h -= 120  # Dynamically trims long wall heights
                    
                    # Shift walls starting from y=0 downwards to make room for your text header
                    if orig_y == 0 and orig_h > 100:
                        orig_y = 110
                        orig_h -= 40

                    # Slim down the block thickness slightly
                    if orig_w == 50:
                        orig_w = 35
                    if orig_h == 50:
                        orig_h = 35

                    level_walls[lvl].append(pygame.Rect(orig_x, orig_y, orig_w, orig_h))
                except (ValueError, IndexError):
                    print(f"Warning: Malformed row in {filename}: {row}")
    else:
        print(f"Warning: {filename} not found. Level {lvl} will have no walls.")
# =========================================================================


def reset_player_position():
    global player_x, player_y, snake_history, snake_dir
    player_x = 30   
    player_y = 120  
    snake_dir = "RIGHT"  
    snake_history = [] 


# =========================================================================
# DRAW BACKGROUND AND OVERLAY ANIMATED BUBBLES
# =========================================================================
def draw_background():
    if shared_background is not None:
        # Paint the loaded underwater theme onto the screen
        screen.blit(shared_background, (0, 0))
    else:
        # Backup safety color fill if asset is missing
        fallback_color = level_colors[current_level]
        screen.fill(fallback_color)

    # Update positions and animate bubbles on top of the background layer
    for bubble in bubbles_list:
        bubble.update()
        bubble.draw(screen)
# =========================================================================

def draw_wall(wall_rect):
    pygame.draw.rect(screen, WALL_BROWN, wall_rect)
    pygame.draw.rect(screen, WALL_LINE, wall_rect, 3)

    if wall_rect.height > wall_rect.width:
        for y in range(wall_rect.top + 40, wall_rect.bottom, 40):
            pygame.draw.line(screen, WALL_LINE, (wall_rect.left, y), (wall_rect.right, y), 2)
    else:
        for x in range(wall_rect.left + 40, wall_rect.right, 40):
            pygame.draw.line(screen, WALL_LINE, (x, wall_rect.top), (x, wall_rect.bottom), 2)

def draw_animated_character(x, y, timer):
    if len(animation_frames) == 4:
        frame_index = (timer // 15) % 4
        current_sprite = animation_frames[frame_index]
        screen.blit(current_sprite, (x, y))
    else:
        pygame.draw.rect(screen, (255, 0, 0), (x, y, player_width, player_height))

def draw_portal(rect, timer):
    pulse = (timer // 5) % 10
    pygame.draw.ellipse(screen, PORTAL_GLOW, (rect.x - pulse // 2, rect.y - pulse // 2, rect.width + pulse, rect.height + pulse), 3)
    pygame.draw.ellipse(screen, PORTAL_GOLD, rect)
    pygame.draw.ellipse(screen, WHITE, (rect.x + 10, rect.y + 10, rect.width - 20, rect.height - 20))


# Main Game Loop
while not game_over:
    portal_animation_timer += 1

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            game_over = True

    keys = pygame.key.get_pressed()

    snake_history.append((player_x, player_y))
    if len(snake_history) > max_tail_length:
        snake_history.pop(0)

    if keys[pygame.K_LEFT] or keys[pygame.K_a]:
        snake_dir = "LEFT"
    elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
        snake_dir = "RIGHT"
    elif keys[pygame.K_UP] or keys[pygame.K_w]:
        snake_dir = "UP"
    elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
        snake_dir = "DOWN"

    old_x = player_x
    old_y = player_y

    if snake_dir == "LEFT":
        player_x -= player_speed
    elif snake_dir == "RIGHT":
        player_x += player_speed
    elif snake_dir == "UP":
        player_y -= player_speed
    elif snake_dir == "DOWN":
        player_y += player_speed

    if player_x < 0 or player_x + player_width > SCREEN_WIDTH:
        player_x = old_x
    if player_y < 0 or player_y + player_height > SCREEN_HEIGHT:
        player_y = old_y

    # Check wall collisions
    player_rect = pygame.Rect(player_x, player_y, player_width, player_height)
    current_walls = level_walls[current_level]
    for wall in current_walls:
        if player_rect.colliderect(wall):
            player_x = old_x  
            player_y = old_y

    player_rect = pygame.Rect(player_x, player_y, player_width, player_height)

    # Goal collision
    if player_rect.colliderect(goal_rect):
        # =========================================================================
        # PLAY SOUND WHEN TOUCHING THE GOLD PORTAL
        # =========================================================================
        if win_sound is not None:
            win_sound.play()
        # =========================================================================
            
        if current_level < max_level:
            current_level += 1
            reset_player_position()
        else:
            print("YOU WIN! Adventure Completed!")
            game_over = True

    # Drawing
    draw_background()

    for wall in current_walls:
        draw_wall(wall)

    draw_portal(goal_rect, portal_animation_timer)
    draw_animated_character(player_x, player_y, portal_animation_timer)

    # UI SECTION
    font = pygame.font.SysFont("Impact", 28)
    level_text = font.render(f"STAGE: {current_level} / 10", True, BLACK)
    screen.blit(level_text, (20, 15))

    pygame.display.flip()
    clock.tick(FPS)

# Stop the music smoothly when closing the game
pygame.mixer.music.stop()
pygame.quit()
sys.exit()