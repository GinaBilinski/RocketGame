import pygame, random, sys, math

# -- Setup --
pygame.init()
WIDTH, HEIGHT = 900, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("RocketGame")
clock = pygame.time.Clock()

# --- Background ---
background = pygame.image.load("assets/background.png").convert()
background = pygame.transform.scale(background, (WIDTH, HEIGHT))
bg_x = 0

# --- Rocket ---
rocket_img = pygame.image.load("assets/rocket.png").convert_alpha()
rocket_img = pygame.transform.scale(rocket_img, (100, 60))
rocket_y = HEIGHT // 2
rocket_speed = 6
rocket_angle = 0     
target_angle = 0      

# --- Comet ---
base_comet_img = pygame.image.load("assets/comet.png").convert_alpha()

# --- Explosion ---
explosion_img = pygame.image.load("assets/explosion.png").convert_alpha()
explosion_img = pygame.transform.scale(explosion_img, (150, 150))

# --- Ufo ---
ufo_img = pygame.image.load("assets/ufo.png").convert_alpha()
ufo_img = pygame.transform.scale(ufo_img, (150, 80))
ufo_rect = ufo_img.get_rect(center=(WIDTH - 150, HEIGHT // 2))
ufo_health = 100   

# --- Planets + Sun ---
planets_data = [
    {"name": "Mercury", "file": "mercury.png", "moons": 0, "size": 0.4, "display_moons": 0},
    {"name": "Venus", "file": "venus.png", "moons": 0, "size": 0.6, "display_moons": 0},
    {"name": "Earth", "file": "earth.png", "moons": 1, "size": 0.7, "display_moons": 1},
    {"name": "Mars", "file": "mars.png", "moons": 2, "size": 0.6, "display_moons": 2},
    {"name": "Jupiter", "file": "jupiter.png", "moons": 95, "size": 1.2, "display_moons": 5},
    {"name": "Saturn", "file": "saturn.png", "moons": 274, "size": 1.5, "display_moons": 6},
    {"name": "Uranus", "file": "uranus.png", "moons": 27, "size": 1.0, "display_moons": 4},
    {"name": "Neptune", "file": "neptune.png", "moons": 14, "size": 0.9, "display_moons": 3},
    {"name": "Sun", "file": "sun.png", "moons": 0, "size": 2.0, "display_moons": 0},
]
for p in planets_data:
    p["img"] = pygame.image.load(f"assets/{p['file']}").convert_alpha()

# --- Moons ---
moon_imgs = [
    pygame.image.load("assets/moon1.png").convert_alpha(),
    pygame.image.load("assets/moon2.png").convert_alpha(),
]

# --- Game State ---
running = True
START_LEVEL = 4
level = START_LEVEL
frame_count = 0 
PLANET_APPEAR_FRAME = 450 
planet_spawned = False
warp_ready = False # true when level is complete
warp_effect = False # true while warp animation 
warp_effect_timer = 0
rocket_reenter = False # true when rocket reenter after warp 
rocket_x = 100
rocket_visible = True
exploding = False
explosion_timer = 0
explosion_pos = (0, 0) # Position where explosion occurs
comet_pause_timer = 0
planets = []
moons = []
comets = []
bullets = []
explosions = []
ufo_bullets = []
ufo_spawned = False
stars = [
    [random.randint(0, WIDTH), random.randint(0, HEIGHT), random.uniform(0.5, 2.0)]
    for _ in range(40)
]

# --- Functions ---
def spawn_planet(data):
    size_factor = data["size"]
    base_size = 220
    img = pygame.transform.scale(data["img"], (int(base_size * size_factor), int(base_size * size_factor)))
    rect = img.get_rect(center=(WIDTH + 250, random.randint(120, HEIGHT - 120)))
    speed = random.uniform(1.0, 1.6)
    return [img, rect, speed]

def spawn_moons(planet_rect, moon_count):
    generated_moons = []
    used_y_positions = []
    for _ in range(moon_count):
        moon_img = random.choice(moon_imgs)
        size = random.randint(25, 70)
        moon_img = pygame.transform.scale(moon_img, (size, size))
        while True:
            y_pos = random.randint(80, HEIGHT - 80)
            if all(abs(y_pos - y) > 50 for y in used_y_positions):
                used_y_positions.append(y_pos)
                break
        offset_x = random.randint(120, 400)
        speed = random.uniform(1.2, 3.5)
        moon_rect = moon_img.get_rect(center=(planet_rect.centerx + offset_x, y_pos))
        generated_moons.append([moon_img, moon_rect, speed])
    return generated_moons

def spawn_comet():
    size = random.randint(40, 80)
    speed = random.uniform(4, 9)
    comet_img = pygame.transform.scale(base_comet_img, (size, size))
    rect = comet_img.get_rect(center=(WIDTH + 50, random.randint(50, HEIGHT - 50)))
    return {"img": comet_img, "rect": rect, "speed": speed}


# --- Hauptloop ---
while running:
    clock.tick(60)
    # Bossfight bleibt aktiv, sobald erreicht
    if level >= len(planets_data):
        boss_fight = True
    else:
        boss_fight = False
    frame_count += 1

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    # --- Warp-Effekt ---
    if warp_effect:
        elapsed = pygame.time.get_ticks() - warp_effect_timer
        warp_duration = 1800
        progress = elapsed / warp_duration

        # Geschwindigkeit: erst stark, dann langsamer
        warp_speed = 20 - 10 * abs(progress - 0.5) * 2
        bg_x -= warp_speed
        if bg_x <= -WIDTH:
            bg_x = 0

        # Hintergrund zeichnen
        screen.blit(background, (bg_x, 0))
        screen.blit(background, (bg_x + WIDTH, 0))

        # Sterne: schneller & heller
        for s in stars:
            s[0] -= s[2] * (6 + 5 * (1 - abs(progress - 0.5) * 2))
            if s[0] < 0:
                s[0] = WIDTH
                s[1] = random.randint(0, HEIGHT)
            pygame.draw.circle(screen, (255, 255, random.randint(180, 255)), (int(s[0]), int(s[1])), 2)

        # Rakete fliegt nach rechts raus
        rocket_x += 12
        screen.blit(rocket_img, (rocket_x, rocket_y))

        # Dezentes Aufhellen (max 70)
        overlay = pygame.Surface((WIDTH, HEIGHT))
        alpha = 40 + int(30 * math.sin(progress * math.pi))  # sanftes Leuchten
        overlay.set_alpha(alpha)
        overlay.fill((255, 255, 255))
        screen.blit(overlay, (0, 0))

        # Nach Warp-Ende: Levelwechsel und Rakete von links wieder rein
        if elapsed > warp_duration:
            warp_effect = False
            warp_ready = False
            planets.clear()
            moons.clear()
            comets.clear()
            frame_count = 0
            planet_spawned = False
            level += 1

            # Wenn das Boss-Level startet
            if level >= len(planets_data):
                boss_fight = True
                planets.clear()
                moons.clear()
                comets.clear()
                exploding = False
                rocket_visible = True
                rocket_x = 100
                rocket_y = HEIGHT // 2
                ufo_spawned = True
                ufo_rect.centerx = WIDTH + 200 
                ufo_health = 100

            rocket_x = -120  
            rocket_reenter = True 
            comet_pause_timer = pygame.time.get_ticks()

        pygame.display.flip()
        continue

    # --- Rakete fliegt nach Levelwechsel wieder rein ---
    if rocket_reenter:
        bg_x -= 1
        if bg_x <= -WIDTH:
            bg_x = 0

        screen.blit(background, (bg_x, 0))
        screen.blit(background, (bg_x + WIDTH, 0))

        # Sterne normal scrollen
        for s in stars:
            s[0] -= s[2]
            if s[0] < 0:
                s[0] = WIDTH
                s[1] = random.randint(0, HEIGHT)
            pygame.draw.circle(screen, (255, 255, random.randint(150, 255)), (int(s[0]), int(s[1])), 2)

        rocket_x += 8  
        screen.blit(rocket_img, (rocket_x, rocket_y))

        if rocket_x >= 100:
            rocket_x = 100
            rocket_reenter = False

        pygame.display.flip()
        continue

    # --- Steuerung ---
    keys = pygame.key.get_pressed()

    # Sanfte Rückführung des Winkels 
    smoothing = 0.15 
    rocket_angle += (target_angle - rocket_angle) * smoothing

    # Hoch/Runter mit Neigung
    if keys[pygame.K_UP] and rocket_y > 0:
        rocket_y -= rocket_speed
        target_angle = 15  
    elif keys[pygame.K_DOWN] and rocket_y < HEIGHT - 60:
        rocket_y += rocket_speed
        target_angle = -15   
    else:
        target_angle = 0   

    # Vorwärts/Rückwärts
    if keys[pygame.K_RIGHT] and rocket_x < WIDTH - 120:  
        rocket_x += rocket_speed
    if keys[pygame.K_LEFT] and rocket_x > 0:  
        rocket_x -= rocket_speed

    # Schießen mit Leertaste
    if keys[pygame.K_SPACE]:
        if 'last_shot' not in locals() or pygame.time.get_ticks() - last_shot > 200:
            bullet_rect = pygame.Rect(rocket_x + 90, rocket_y + 25, 10, 4)
            bullets.append(bullet_rect)
            last_shot = pygame.time.get_ticks()

    # --- Hintergrund normal scrollen ---
    bg_x -= 1
    if bg_x <= -WIDTH:
        bg_x = 0

    # --- Sterne normal bewegen ---
    for s in stars:
        s[0] -= s[2]
        if s[0] < 0:
            s[0] = WIDTH
            s[1] = random.randint(0, HEIGHT)

    # --- Kometen ---
    time_since_pause = pygame.time.get_ticks() - comet_pause_timer

    if not boss_fight:
        if not rocket_reenter and time_since_pause > 1000:
            spawn_rate = max(60 - level * 10, 15)  
            if random.randint(1, spawn_rate) == 1:
                comet = spawn_comet()
                comet["speed"] += level * random.uniform(0.5, 1.2)
                if len(comets) < 3 + level // 2:
                    comets.append(comet)
    else:
        comets.clear()

    for c in comets:
        c["rect"].x -= c["speed"]
    comets = [c for c in comets if c["rect"].x > -100]

    # --- Kugeln bewegen ---
    for b in bullets:
        b.x += 12  
    bullets = [b for b in bullets if b.x < WIDTH + 50]  

    # --- Planet erscheint ---
    if not boss_fight and not planet_spawned and frame_count == PLANET_APPEAR_FRAME:
        current_planet = planets_data[level]
        planet = spawn_planet(current_planet)
        planets.append(planet)
        moons = spawn_moons(planet[1], current_planet["display_moons"])
        planet_spawned = True
        warp_ready = False
        
        # --- Bossfight-UFO spawnen, wenn Level == len(planets_data) ---
        if boss_fight and not ufo_spawned:
            ufo_rect.centerx = WIDTH + 100  
            ufo_spawned = True

    # --- Bewegung Planet & Monde ---
    for p in planets:
        p[1].x -= p[2]
    for m in moons:
        m[1].x -= m[2]

    # --- Level abgeschlossen ---
    if planet_spawned and not warp_effect:
        planet_rect = planets[0][1]
        all_moons_out = all(m[1].right < 0 for m in moons) if moons else True
        if planet_rect.right < 0 and all_moons_out:
            warp_ready = True

    if warp_ready and not warp_effect:
        warp_effect = True
        warp_effect_timer = pygame.time.get_ticks()

    # --- Kollision prüfen ---
    rocket_rect = pygame.Rect(rocket_x, rocket_y, 100, 60)

    destroyed_comets = []  

    # Rakete vs Komet (nur in normalen Leveln)
    if not exploding and not boss_fight:
        for c in comets:
            if c["rect"].right > rocket_x + 20 and rocket_rect.colliderect(c["rect"]):
                exploding = True
                explosion_timer = pygame.time.get_ticks()
                explosion_pos = rocket_rect.center
                rocket_visible = False
                break

    # Explosion wirklich nur anzeigen, wenn eine läuft
    if exploding:
        if pygame.time.get_ticks() - explosion_timer > 1000:
            print("💥 Game Over")
            pygame.quit()
            sys.exit()

    # --- Kugeln vs Kometen ---
    for b in bullets[:]:  
        for c in comets[:]:
            if b.colliderect(c["rect"]):
                small_explosion = pygame.transform.scale(explosion_img, (75, 75))
                rect = small_explosion.get_rect(center=c["rect"].center)
                explosions.append({
                    "img": small_explosion,
                    "rect": rect,
                    "time": pygame.time.get_ticks()
                })

                # Komet und Kugel entfernen
                destroyed_comets.append(c)
                if b in bullets:
                    bullets.remove(b)
                break

    # Entferne zerstörte Kometen
    for d in destroyed_comets:
        if d in comets:
            comets.remove(d)

    if boss_fight:
        # --- UFO Bewegung ---
        if 'ufo_target' not in locals():
            ufo_target = pygame.Vector2(WIDTH - 250, HEIGHT // 2)
            ufo_float_pos = pygame.Vector2(ufo_rect.center)
            ufo_speed = 2.0
            ufo_last_target_time = pygame.time.get_ticks()

        if pygame.time.get_ticks() - ufo_last_target_time > random.randint(2500, 4500):
            ufo_target = pygame.Vector2(
                random.randint(WIDTH - 380, WIDTH - 100), 
                random.randint(20, HEIGHT - 50)
            )
            ufo_last_target_time = pygame.time.get_ticks()

        # Richtung & Bewegung
        direction = ufo_target - ufo_float_pos
        distance = direction.length()

        if distance > 1:
            direction = direction.normalize()
            speed = ufo_speed * min(1.0, distance / 250)
            ufo_float_pos += direction * speed

        # sanftes Schweben
        t = pygame.time.get_ticks() * 0.003
        ufo_float_pos.x += math.sin(t) * 3
        ufo_float_pos.y += math.cos(t * 1.4) * 2

        # Position übernehmen
        ufo_rect.center = (round(ufo_float_pos.x), round(ufo_float_pos.y))

        # Begrenzung nur oben/unten
        ufo_rect.centery = max(50, min(HEIGHT - 50, ufo_rect.centery))

        # --- UFO Treffer durch Raketen-Schüsse ---
        for b in bullets[:]:
            if b.colliderect(ufo_rect):
                bullets.remove(b)
                ufo_health -= 5
                explosions.append({
                    "img": pygame.transform.scale(explosion_img, (60, 60)),
                    "rect": explosion_img.get_rect(center=ufo_rect.center),
                    "time": pygame.time.get_ticks()
                })

        # --- UFO Schüsse ---
        if 'last_ufo_shot' not in locals() or pygame.time.get_ticks() - last_ufo_shot > 1200:
            ufo_bullet = pygame.Rect(ufo_rect.left - 10, ufo_rect.centery, 16, 4)
            ufo_bullets.append(ufo_bullet)
            last_ufo_shot = pygame.time.get_ticks()

        # bewegt + überprüft Kollision jeder UFO-Kugel
        for ub in ufo_bullets[:]:
            ub.x -= 10
            if ub.x < 0:
                ufo_bullets.remove(ub)
            elif ub.colliderect(rocket_rect):
                exploding = True
                explosion_pos = rocket_rect.center
                explosion_timer = pygame.time.get_ticks()
                rocket_visible = False
                ufo_bullets.remove(ub)

        # --- Sieg prüfen ---
        if ufo_health <= 0:
            print("You defeated the UFO Boss!")
            running = False

    # --- Zeichnen ---
    screen.blit(background, (bg_x, 0))
    screen.blit(background, (bg_x + WIDTH, 0))

    # --- Sterne ---
    for s in stars:
        pygame.draw.circle(screen, (255, 255, random.randint(150, 255)), (int(s[0]), int(s[1])), 2)

    # --- Monde + Planeten ---
    for m in moons:
        screen.blit(m[0], m[1])
    for p in planets:
        screen.blit(p[0], p[1])
    for c in comets:
        screen.blit(c["img"], c["rect"])

    # --- UFO (Bossfight) ---
    if boss_fight and ufo_spawned:
        screen.blit(ufo_img, ufo_rect)

        # --- UFO-Schüsse ---
        for ub in ufo_bullets[:]:
            pygame.draw.rect(screen, (0, 255, 80), ub)  # grüne Laserlinie

        # --- Lebensbalken ---
        bar_width = 500
        bar_height = 20
        x = 200
        y = HEIGHT - 30
        pygame.draw.rect(screen, (80, 80, 80), (x, y, bar_width, bar_height))  
        health_width = max(0, int(bar_width * (ufo_health / 100)))
        pygame.draw.rect(screen, (0, 255, 0), (x, y, health_width, bar_height)) 
        pygame.draw.rect(screen, (255, 255, 255), (x, y, bar_width, bar_height), 2)


    # --- Rakete ---
    if rocket_visible:
        rotated_rocket = pygame.transform.rotate(rocket_img, rocket_angle)
        new_rect = rotated_rocket.get_rect(center=(rocket_x + 50, rocket_y + 30))
        screen.blit(rotated_rocket, new_rect)

    # --- Explosionen ---
    for e in explosions[:]:
        screen.blit(e["img"], e["rect"])
        if pygame.time.get_ticks() - e["time"] > 200:
            explosions.remove(e)
    if exploding:
        rect = explosion_img.get_rect(center=explosion_pos)
        screen.blit(explosion_img, rect)

    # --- Kugeln (Rakete) ---
    for b in bullets:
        pygame.draw.rect(screen, (255, 200, 50), b)

    # --- HUD ---
    font = pygame.font.SysFont(None, 36)
    if level < len(planets_data):
        level_name = planets_data[level]['name']
    else:
        level_name = "UFO BOSS"
    txt = font.render(f"Level {level+1}: {level_name}", True, (255, 255, 255))
    screen.blit(txt, (20, 20))

    pygame.display.flip()