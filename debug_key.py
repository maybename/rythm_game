import pygame

pygame.init()
screen = pygame.display.set_mode((320, 120))
print("pygame.K_a:", pygame.K_a)
print("pygame.key.key_code('a'):", pygame.key.key_code('a'))

clock = pygame.time.Clock()
running = True
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False
    pressed = pygame.key.get_pressed()
    try:
        ka = pressed[pygame.K_a]
        kc = pressed[pygame.key.key_code('a')]
    except Exception as ex:
        ka = f"err:{ex}"
        kc = f"err:{ex}"
    print(f"len={len(pressed)} K_a={ka} key_code_a={kc}")
    clock.tick(10)

pygame.quit()
