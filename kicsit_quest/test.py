import pygame
import os

# 1. Initialize Pygame and set a fixed 800x600 window
pygame.init()
screen = pygame.display.set_mode((800, 600))
pygame.display.set_caption("Fixed Window - Scaled Image")

# 2. Load the image
image_path = os.path.join("assets", "rabbit.png")

try:
    original_image = pygame.image.load(image_path).convert_alpha()
except FileNotFoundError:
    print(f"ERROR: Could not find {image_path}")
    pygame.quit()
    exit()

# 3. Resize the image to fit the window
# Let's scale it down to 400x400 so it comfortably fits on the screen
new_width = 400
new_height = 400

# Use pygame.transform.scale() (nearest-neighbor) to keep pixel art sharp
scaled_image = pygame.transform.scale(original_image, (new_width, new_height))

# 4. Main Game Loop
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Fill background
    screen.fill((30, 30, 30))

    # Center the scaled image on the 800x600 screen
    # 800/2 - 400/2 = 200 (x position)
    # 600/2 - 400/2 = 100 (y position)
    x_pos = (800 - new_width) // 2
    y_pos = (600 - new_height) // 2

    # Draw the scaled image
    screen.blit(scaled_image, (x_pos, y_pos))

    pygame.display.flip()

pygame.quit()