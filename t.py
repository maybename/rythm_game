import pygame
print(pygame.color.THECOLORS)
pygame.init()
screen = pygame.display.set_mode((400, 300))
clock = pygame.time.Clock()

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    keys = pygame.key.get_pressed()

    if keys[pygame.key.key_code('k')]:
        print("Holding LEFT")
    if keys[pygame.K_SPACE]:
        print("Holding SPACE")

    clock.tick(60)

pygame.quit()